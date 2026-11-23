#!/usr/bin/env python3
"""Validate a film spotting sheet for bounds, vocal-range clashes, silence breathing, and motif continuity."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


VALID_KINDS = {"music", "silence", "subjective_sfx", "sound_bridge", "ambience_shift"}


def intervals_overlap(a_start: float, a_end: float, b_start: float, b_end: float) -> float:
    return max(0.0, min(a_end, b_end) - max(a_start, b_start))


def merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if not intervals:
        return []
    ordered = sorted(intervals)
    merged = [ordered[0]]
    for start, end in ordered[1:]:
        prev_s, prev_e = merged[-1]
        if start <= prev_e:
            merged[-1] = (prev_s, max(prev_e, end))
        else:
            merged.append((start, end))
    return merged


def audit_spotting_sheet(sheet: dict[str, Any]) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    duration = sheet.get("duration_sec")
    if not isinstance(duration, (int, float)) or duration <= 0:
        findings.append({"severity": "block", "code": "INVALID_DURATION", "message": "duration_sec must be > 0"})
        duration = 0.0

    cues = sheet.get("cues")
    if not isinstance(cues, list) or not cues:
        findings.append({"severity": "block", "code": "EMPTY_CUES", "message": "cues must be a non-empty list"})
        return {
            "status": "block",
            "project_id": sheet.get("project_id", ""),
            "duration_sec": duration,
            "total_cues": 0,
            "music_coverage_ratio": 0.0,
            "silence_cues": 0,
            "findings": findings,
        }

    dialogue_windows: list[tuple[float, float, str]] = []
    for idx, dw in enumerate(sheet.get("dialogue_windows", [])):
        if not isinstance(dw, dict):
            continue
        ds = dw.get("start_sec")
        de = dw.get("end_sec")
        if isinstance(ds, (int, float)) and isinstance(de, (int, float)) and 0 <= ds < de:
            dialogue_windows.append((float(ds), float(de), str(dw.get("id", f"D{idx + 1:02d}"))))

    seen_ids: set[str] = set()
    music_intervals: list[tuple[float, float]] = []
    music_cues: list[tuple[str, float, float]] = []
    silence_count = 0
    motif_counts: dict[str, int] = {}

    for idx, cue in enumerate(cues):
        if not isinstance(cue, dict):
            findings.append({"severity": "block", "code": "INVALID_CUE", "index": idx, "message": "cue must be an object"})
            continue
        cid = str(cue.get("cue_id", "")).strip() or f"Q{idx + 1:02d}"
        if cid in seen_ids:
            findings.append({"severity": "block", "code": "DUPLICATE_CUE_ID", "cue_id": cid, "message": f"duplicate cue_id: {cid}"})
        seen_ids.add(cid)

        kind = str(cue.get("kind", "")).strip().lower()
        if kind not in VALID_KINDS:
            findings.append({"severity": "block", "code": "INVALID_KIND", "cue_id": cid, "message": f"unsupported cue kind: {kind}"})

        start = cue.get("start_sec")
        end = cue.get("end_sec")
        if not isinstance(start, (int, float)) or not isinstance(end, (int, float)) or start < 0 or end <= start:
            findings.append({"severity": "block", "code": "INVALID_CUE_RANGE", "cue_id": cid, "message": "require 0 <= start_sec < end_sec"})
            continue
        if duration > 0 and end > duration + 1e-6:
            findings.append({"severity": "block", "code": "CUE_EXCEEDS_DURATION", "cue_id": cid, "message": f"cue end {end}s exceeds project duration {duration}s"})

        energy = cue.get("energy_level")
        if energy is not None and (not isinstance(energy, int) or not 1 <= energy <= 5):
            findings.append({"severity": "warning", "code": "INVALID_ENERGY_LEVEL", "cue_id": cid, "message": "energy_level should be integer 1..5"})

        if kind == "silence":
            silence_count += 1
        elif kind == "music":
            music_intervals.append((float(start), float(end)))
            music_cues.append((cid, float(start), float(end)))
            motif = str(cue.get("motif_id", "")).strip()
            if motif:
                motif_counts[motif] = motif_counts.get(motif, 0) + 1
            vocal_carve = str(cue.get("vocal_carve", "")).strip()
            clashes = [did for ds, de, did in dialogue_windows if intervals_overlap(float(start), float(end), ds, de) > 0.2]
            if clashes and not vocal_carve:
                findings.append({
                    "severity": "block",
                    "code": "MISSING_VOCAL_CARVE",
                    "cue_id": cid,
                    "message": f"music cue overlaps dialogue ({', '.join(clashes)}) without vocal_carve strategy for 200Hz-4kHz separation",
                })
            if not str(cue.get("trigger", "")).strip():
                findings.append({
                    "severity": "warning",
                    "code": "MISSING_DRAMATIC_TRIGGER",
                    "cue_id": cid,
                    "message": "music cue has no dramatic trigger explaining why music enters here",
                })

    for i in range(len(music_cues)):
        cid_a, sa, ea = music_cues[i]
        for j in range(i + 1, len(music_cues)):
            cid_b, sb, eb = music_cues[j]
            ov = intervals_overlap(sa, ea, sb, eb)
            if ov > 2.0:
                findings.append({
                    "severity": "warning",
                    "code": "LONG_MUSIC_OVERLAP",
                    "cue_id": f"{cid_a}/{cid_b}",
                    "message": f"two music cues overlap by {ov:.2f}s; confirm intentional crossfade rather than clashing harmonies",
                })

    merged_music = merge_intervals(music_intervals)
    music_total = sum(e - s for s, e in merged_music)
    coverage = round(music_total / float(duration), 3) if duration > 0 else 0.0
    if duration >= 30.0 and coverage > 0.85 and silence_count == 0:
        findings.append({
            "severity": "warning",
            "code": "WALL_TO_WALL_MUSIC",
            "message": f"music covers {coverage * 100:.1f}% of runtime with 0 strategic silence cues; risk of listener fatigue",
        })

    if len(music_cues) >= 3 and len(motif_counts) == 0:
        findings.append({
            "severity": "warning",
            "code": "NO_MOTIF_STRUCTURE",
            "message": "3+ music cues defined with no motif_id; consider binding cues to shared themes and variations",
        })

    has_block = any(item["severity"] == "block" for item in findings)
    has_warn = any(item["severity"] == "warning" for item in findings)
    return {
        "status": "block" if has_block else ("review" if has_warn else "pass"),
        "project_id": sheet.get("project_id", ""),
        "duration_sec": duration,
        "total_cues": len(cues),
        "music_cues": len(music_cues),
        "silence_cues": silence_count,
        "music_coverage_sec": round(music_total, 3),
        "music_coverage_ratio": coverage,
        "motifs": motif_counts,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit a spotting sheet JSON for sound/scoring craft gates.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)

    sheet = json.loads(args.input.read_text(encoding="utf-8"))
    report = audit_spotting_sheet(sheet)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(text, end="")
    return 2 if report["status"] == "block" else 0


if __name__ == "__main__":
    sys.exit(main())
