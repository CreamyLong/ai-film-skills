#!/usr/bin/env python3
"""Validate a film cut plan, audit pacing, and export CMX 3600 EDL, OTIO, and FCPXML."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from typing import Any


VALID_MOTIVES = {
    "emotion", "story", "action_match", "reaction",
    "sound_bridge", "parallel", "contrast", "opening", "transition",
}


def frame_duration_rational(fps: float) -> tuple[int, int]:
    if abs(fps - 23.976) < 0.01:
        return (1001, 24000)
    if abs(fps - 29.97) < 0.01:
        return (1001, 30000)
    frac = Fraction(1, int(round(fps)))
    return (frac.numerator, frac.denominator)


def format_tc(total_frames: int, fps: float) -> str:
    fps_int = max(1, int(round(fps)))
    frames = total_frames % fps_int
    total_sec = total_frames // fps_int
    secs = total_sec % 60
    total_min = total_sec // 60
    mins = total_min % 60
    hours = total_min // 60
    return f"{hours:02d}:{mins:02d}:{secs:02d}:{frames:02d}"


def sanitize_reel(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]", "", raw.upper())
    return (cleaned or "AX")[:8]


def validate_and_analyze(plan: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    fps = plan.get("fps", 24)
    if not isinstance(fps, (int, float)) or fps <= 0:
        findings.append({"severity": "block", "code": "INVALID_FPS", "message": "fps must be positive"})
        fps = 24
    clips = plan.get("clips")
    if not isinstance(clips, list) or not clips:
        findings.append({"severity": "block", "code": "EMPTY_CLIPS", "message": "clips must be a non-empty list"})
        return findings, {
            "status": "block",
            "timeline_name": plan.get("timeline_name", ""),
            "fps": fps,
            "total_clips": 0,
            "total_frames": 0,
            "total_duration_sec": 0.0,
            "findings": findings,
        }

    start_tc = int(plan.get("start_tc_frames", int(round(fps)) * 3600))
    seen_ids: set[str] = set()
    normalized: list[dict[str, Any]] = []
    rec_cursor = start_tc
    durations: list[float] = []
    jl_count = 0
    missing_motive = 0

    for idx, clip in enumerate(clips):
        if not isinstance(clip, dict):
            findings.append({"severity": "block", "code": "INVALID_CLIP", "index": idx, "message": "clip must be an object"})
            continue
        clip_id = str(clip.get("clip_id", "")).strip() or f"C{idx + 1:03d}"
        if clip_id in seen_ids:
            findings.append({"severity": "block", "code": "DUPLICATE_CLIP_ID", "clip_id": clip_id, "message": f"duplicate clip_id {clip_id}"})
        seen_ids.add(clip_id)

        source = str(clip.get("source_file", "")).strip()
        if not source:
            findings.append({"severity": "block", "code": "MISSING_SOURCE", "clip_id": clip_id, "message": "source_file is required"})

        src_in = clip.get("src_in_frame")
        src_out = clip.get("src_out_frame")
        if not isinstance(src_in, int) or not isinstance(src_out, int) or src_in < 0 or src_out <= src_in:
            findings.append({"severity": "block", "code": "INVALID_RANGE", "clip_id": clip_id, "message": "require integers 0 <= src_in_frame < src_out_frame"})
            continue

        j_frames = clip.get("audio_j_cut_frames", 0)
        l_frames = clip.get("audio_l_cut_frames", 0)
        if not isinstance(j_frames, int) or j_frames < 0 or not isinstance(l_frames, int) or l_frames < 0:
            findings.append({"severity": "block", "code": "INVALID_JL_OFFSET", "clip_id": clip_id, "message": "audio_j_cut_frames and audio_l_cut_frames must be integers >= 0"})
            j_frames, l_frames = 0, 0
        if j_frames > 0 or l_frames > 0:
            jl_count += 1
        if idx == 0 and j_frames > 0:
            findings.append({"severity": "warning", "code": "LEADING_JCUT_CLAMPED", "clip_id": clip_id, "message": "first clip audio_j_cut_frames precedes timeline start; clamped to 0"})
            j_frames = 0

        motive = str(clip.get("cut_motive", "")).strip().lower()
        if idx > 0 and not motive:
            missing_motive += 1
        elif motive and motive not in VALID_MOTIVES:
            findings.append({"severity": "warning", "code": "UNRECOGNIZED_MOTIVE", "clip_id": clip_id, "message": f"custom cut_motive: {motive}"})

        dur_frames = src_out - src_in
        dur_sec = dur_frames / float(fps)
        durations.append(dur_sec)
        normalized.append({
            "index": idx + 1,
            "clip_id": clip_id,
            "reel": sanitize_reel(str(clip.get("reel", "AX"))),
            "source_file": source,
            "src_in": src_in,
            "src_out": src_out,
            "rec_in": rec_cursor,
            "rec_out": rec_cursor + dur_frames,
            "frames": dur_frames,
            "duration_sec": round(dur_sec, 4),
            "j_frames": j_frames,
            "l_frames": l_frames,
            "cut_motive": motive,
            "notes": str(clip.get("notes", "")).strip(),
        })
        rec_cursor += dur_frames

    if missing_motive > 0:
        findings.append({
            "severity": "warning",
            "code": "MISSING_CUT_MOTIVES",
            "message": f"{missing_motive} non-opening cuts lack an explicit cut_motive",
        })

    if len(durations) >= 5:
        for i in range(len(durations) - 4):
            win = durations[i : i + 5]
            if max(win) - min(win) <= 0.35:
                findings.append({
                    "severity": "warning",
                    "code": "MONOTONOUS_RHYTHM",
                    "message": f"clips {i + 1}..{i + 5} share nearly identical lengths ({min(win):.2f}s..{max(win):.2f}s); check pacing variety",
                })
                break

    total_frames = rec_cursor - start_tc
    asl = round(sum(durations) / len(durations), 3) if durations else 0.0
    stddev = round(math.sqrt(sum((d - asl) ** 2 for d in durations) / len(durations)), 3) if durations else 0.0
    has_block = any(item["severity"] == "block" for item in findings)
    has_warn = any(item["severity"] == "warning" for item in findings)

    report = {
        "status": "block" if has_block else ("review" if has_warn else "pass"),
        "timeline_name": str(plan.get("timeline_name", "Untitled_Cut")),
        "fps": fps,
        "width": int(plan.get("width", 1920)),
        "height": int(plan.get("height", 1080)),
        "start_tc": format_tc(start_tc, float(fps)),
        "total_clips": len(normalized),
        "total_frames": total_frames,
        "total_duration_sec": round(total_frames / float(fps), 3),
        "total_timecode": format_tc(total_frames, float(fps)),
        "average_shot_length_sec": asl,
        "shot_length_stddev_sec": stddev,
        "jl_cut_clips": jl_count,
        "findings": findings,
    }
    return normalized, report


def build_edl(clips: list[dict[str, Any]], report: dict[str, Any]) -> str:
    fps = float(report["fps"])
    lines = [f"TITLE: {report['timeline_name']}", "FCM: NON-DROP FRAME", ""]
    for c in clips:
        event = f"{c['index']:03d}"
        reel = c["reel"].ljust(8)
        s_in = format_tc(c["src_in"], fps)
        s_out = format_tc(c["src_out"], fps)
        r_in = format_tc(c["rec_in"], fps)
        r_out = format_tc(c["rec_out"], fps)
        lines.append(f"{event}  {reel} V     C        {s_in} {s_out} {r_in} {r_out}")
        lines.append(f"* FROM CLIP NAME: {Path(c['source_file']).name}")
        lines.append(f"* SOURCE FILE: {c['source_file']}")
        if c["cut_motive"] or c["j_frames"] or c["l_frames"]:
            lines.append(
                f"* COMMENT: motive={c['cut_motive'] or 'unspecified'} j_cut={c['j_frames']}f l_cut={c['l_frames']}f"
            )
        if c["notes"]:
            lines.append(f"* NOTE: {c['notes']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_otio(clips: list[dict[str, Any]], report: dict[str, Any]) -> dict[str, Any]:
    fps = float(report["fps"])
    start_frames = clips[0]["rec_in"] if clips else 0
    v_children = []
    a_children = []
    for c in clips:
        meta = {
            "clip_id": c["clip_id"],
            "cut_motive": c["cut_motive"],
            "notes": c["notes"],
            "audio_j_cut_frames": c["j_frames"],
            "audio_l_cut_frames": c["l_frames"],
        }
        v_children.append({
            "OTIO_SCHEMA": "Clip.2",
            "name": c["clip_id"],
            "media_reference": {
                "OTIO_SCHEMA": "ExternalReference.1",
                "target_url": c["source_file"],
            },
            "source_range": {
                "OTIO_SCHEMA": "TimeRange.1",
                "start_time": {"OTIO_SCHEMA": "RationalTime.1", "rate": fps, "value": float(c["src_in"])},
                "duration": {"OTIO_SCHEMA": "RationalTime.1", "rate": fps, "value": float(c["frames"])},
            },
            "metadata": meta,
        })
        a_in = max(0, c["src_in"] - c["j_frames"])
        a_dur = c["frames"] + c["j_frames"] + c["l_frames"]
        a_children.append({
            "OTIO_SCHEMA": "Clip.2",
            "name": f"{c['clip_id']}_AUDIO",
            "media_reference": {
                "OTIO_SCHEMA": "ExternalReference.1",
                "target_url": c["source_file"],
            },
            "source_range": {
                "OTIO_SCHEMA": "TimeRange.1",
                "start_time": {"OTIO_SCHEMA": "RationalTime.1", "rate": fps, "value": float(a_in)},
                "duration": {"OTIO_SCHEMA": "RationalTime.1", "rate": fps, "value": float(a_dur)},
            },
            "metadata": {
                "record_start_frame": c["rec_in"] - c["j_frames"],
                "j_cut_frames": c["j_frames"],
                "l_cut_frames": c["l_frames"],
            },
        })

    return {
        "OTIO_SCHEMA": "Timeline.1",
        "name": report["timeline_name"],
        "global_start_time": {"OTIO_SCHEMA": "RationalTime.1", "rate": fps, "value": float(start_frames)},
        "metadata": {
            "width": report["width"],
            "height": report["height"],
            "average_shot_length_sec": report["average_shot_length_sec"],
        },
        "tracks": {
            "OTIO_SCHEMA": "Stack.1",
            "name": "tracks",
            "children": [
                {"OTIO_SCHEMA": "Track.1", "name": "V1", "kind": "Video", "children": v_children},
                {"OTIO_SCHEMA": "Track.1", "name": "A1_Dialogue", "kind": "Audio", "children": a_children},
            ],
        },
    }


def _rt(frames: int, num: int, den: int) -> str:
    return f"{frames * num}/{den}s"


def build_fcpxml(clips: list[dict[str, Any]], report: dict[str, Any]) -> str:
    num, den = frame_duration_rational(float(report["fps"]))
    root = ET.Element("fcpxml", version="1.10")
    resources = ET.SubElement(root, "resources")
    ET.SubElement(
        resources, "format",
        id="r1",
        name=f"FFVideoFormat{report['width']}x{report['height']}p{int(round(float(report['fps'])))}",
        frameDuration=_rt(1, num, den),
        width=str(report["width"]),
        height=str(report["height"]),
    )

    asset_map: dict[str, str] = {}
    for c in clips:
        if c["source_file"] not in asset_map:
            aid = f"r{len(asset_map) + 2}"
            asset_map[c["source_file"]] = aid
            asset_el = ET.SubElement(
                resources, "asset",
                id=aid,
                name=Path(c["source_file"]).stem,
                hasVideo="1",
                hasAudio="1",
                format="r1",
            )
            ET.SubElement(asset_el, "media-rep", kind="original-media", src=c["source_file"])

    library = ET.SubElement(root, "library")
    event = ET.SubElement(library, "event", name="AI_Film_Turnover")
    project = ET.SubElement(event, "project", name=report["timeline_name"])
    tc_start = clips[0]["rec_in"] if clips else 0
    sequence = ET.SubElement(
        project, "sequence",
        format="r1",
        duration=_rt(report["total_frames"], num, den),
        tcStart=_rt(tc_start, num, den),
        tcFormat="NDF",
    )
    spine = ET.SubElement(sequence, "spine")
    for c in clips:
        clip_el = ET.SubElement(
            spine, "asset-clip",
            name=c["clip_id"],
            ref=asset_map[c["source_file"]],
            offset=_rt(c["rec_in"], num, den),
            start=_rt(c["src_in"], num, den),
            duration=_rt(c["frames"], num, den),
            format="r1",
        )
        if c["notes"] or c["cut_motive"]:
            label = f"[{c['cut_motive']}] {c['notes']}".strip()
            ET.SubElement(
                clip_el, "marker",
                start=_rt(c["src_in"], num, den),
                duration=_rt(1, num, den),
                value=label,
            )

    ET.indent(root, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit cut pacing and export EDL/OTIO/FCPXML timelines.")
    parser.add_argument("--input", required=True, type=Path, help="Path to cut_plan.json")
    parser.add_argument("--out-dir", type=Path, help="Output directory for exported timelines")
    parser.add_argument("--formats", default="edl,otio,fcpxml", help="Comma-separated: edl,otio,fcpxml")
    args = parser.parse_args(argv)

    plan = json.loads(args.input.read_text(encoding="utf-8"))
    clips, report = validate_and_analyze(plan)
    if report["status"] == "block":
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 2

    exported: dict[str, str] = {}
    if args.out_dir:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", report["timeline_name"]).strip("_") or "timeline"
        requested = {fmt.strip().lower() for fmt in args.formats.split(",") if fmt.strip()}
        if "edl" in requested:
            p = args.out_dir / f"{stem}.edl"
            p.write_text(build_edl(clips, report), encoding="utf-8", newline="\n")
            exported["edl"] = str(p)
        if "otio" in requested:
            p = args.out_dir / f"{stem}.otio"
            p.write_text(json.dumps(build_otio(clips, report), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            exported["otio"] = str(p)
        if "fcpxml" in requested:
            p = args.out_dir / f"{stem}.fcpxml"
            p.write_text(build_fcpxml(clips, report), encoding="utf-8", newline="\n")
            exported["fcpxml"] = str(p)
        rep_path = args.out_dir / f"{stem}_pacing_report.json"
        rep_path.write_text(json.dumps({**report, "exported": exported}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        exported["report"] = str(rep_path)

    print(json.dumps({**report, "exported": exported}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
