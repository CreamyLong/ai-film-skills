#!/usr/bin/env python3
"""Audit storyboard pacing and render a 2D animatic MP4 from a manifest."""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


VALID_MOTIONS = {"static", "push_in", "pull_out", "pan_left", "pan_right"}
IMPACT_BEATS = {"heavy_line", "reveal", "turn"}
HOOK_BEATS = {"hook", "action", "reveal", "dialogue", "turn"}


def frames_for(seconds: float, fps: float) -> int:
    return max(1, int(round(seconds * fps)))


def format_tc(total_frames: int, fps: float) -> str:
    fps_int = max(1, int(round(fps)))
    frames = total_frames % fps_int
    total_sec = total_frames // fps_int
    secs = total_sec % 60
    total_min = total_sec // 60
    mins = total_min % 60
    hours = total_min // 60
    return f"{hours:02d}:{mins:02d}:{secs:02d}:{frames:02d}"


def resolve_asset(manifest_path: Path, raw_path: str) -> Path:
    candidate = Path(raw_path)
    return candidate if candidate.is_absolute() else (manifest_path.parent / candidate)


def audit_manifest(
    manifest: dict[str, Any],
    manifest_path: Path | None = None,
    check_files: bool = False,
) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    fps = manifest.get("fps", 24)
    width = manifest.get("width")
    height = manifest.get("height")

    if not isinstance(fps, (int, float)) or fps <= 0:
        findings.append({"severity": "block", "code": "INVALID_FPS", "message": "fps must be a positive number"})
        fps = 24
    if not isinstance(width, int) or width <= 0 or width % 2 != 0:
        findings.append({"severity": "block", "code": "INVALID_WIDTH", "message": "width must be a positive even integer"})
    if not isinstance(height, int) or height <= 0 or height % 2 != 0:
        findings.append({"severity": "block", "code": "INVALID_HEIGHT", "message": "height must be a positive even integer"})

    shots = manifest.get("shots")
    if not isinstance(shots, list) or not shots:
        findings.append({"severity": "block", "code": "EMPTY_SHOTS", "message": "manifest must contain a non-empty shots list"})
        return {
            "status": "block",
            "project_id": manifest.get("project_id", ""),
            "fps": fps,
            "total_shots": 0,
            "total_frames": 0,
            "total_duration_sec": 0.0,
            "total_timecode": "00:00:00:00",
            "findings": findings,
            "timeline": [],
        }

    seen_ids: set[str] = set()
    timeline: list[dict[str, Any]] = []
    cursor_frames = 0
    durations: list[float] = []
    hook_window = manifest.get("require_opening_hook_within_sec", 3.0)
    first_hook_sec: float | None = None

    for idx, shot in enumerate(shots):
        if not isinstance(shot, dict):
            findings.append({"severity": "block", "code": "INVALID_SHOT", "shot_index": idx, "message": "shot entry must be an object"})
            continue

        shot_id = str(shot.get("shot_id", "")).strip()
        if not shot_id:
            findings.append({"severity": "block", "code": "MISSING_SHOT_ID", "shot_index": idx, "message": "shot_id is required"})
            shot_id = f"SHOT_{idx + 1:02d}"
        elif shot_id in seen_ids:
            findings.append({"severity": "block", "code": "DUPLICATE_SHOT_ID", "shot_id": shot_id, "message": f"duplicate shot_id: {shot_id}"})
        seen_ids.add(shot_id)

        duration = shot.get("duration_sec")
        if not isinstance(duration, (int, float)) or duration <= 0:
            findings.append({"severity": "block", "code": "INVALID_DURATION", "shot_id": shot_id, "message": "duration_sec must be > 0"})
            continue

        dialogue_sec = shot.get("dialogue_sec", 0.0)
        if not isinstance(dialogue_sec, (int, float)) or dialogue_sec < 0:
            findings.append({"severity": "block", "code": "INVALID_DIALOGUE_SEC", "shot_id": shot_id, "message": "dialogue_sec must be >= 0"})
            dialogue_sec = 0.0

        audio_offset = shot.get("audio_offset_sec", 0.0)
        if not isinstance(audio_offset, (int, float)):
            findings.append({"severity": "block", "code": "INVALID_AUDIO_OFFSET", "shot_id": shot_id, "message": "audio_offset_sec must be numeric"})
            audio_offset = 0.0

        motion = str(shot.get("motion", "static")).strip() or "static"
        if motion not in VALID_MOTIONS:
            findings.append({"severity": "block", "code": "UNSUPPORTED_MOTION", "shot_id": shot_id, "message": f"unsupported motion: {motion}"})

        beat_type = str(shot.get("beat_type", "")).strip().lower()
        start_sec = cursor_frames / float(fps)
        if first_hook_sec is None and (beat_type in HOOK_BEATS or dialogue_sec > 0):
            first_hook_sec = start_sec

        lead_in = max(0.0, float(audio_offset))
        if dialogue_sec > 0:
            required = lead_in + float(dialogue_sec)
            tail_margin = float(duration) - required
            if tail_margin < -1e-6:
                findings.append({
                    "severity": "block",
                    "code": "DIALOGUE_OVERFLOW",
                    "shot_id": shot_id,
                    "message": f"dialogue ({required:.2f}s incl. offset) exceeds shot duration ({duration:.2f}s); trim lines or extend shot instead of speeding audio",
                })
            elif tail_margin < 0.25:
                findings.append({
                    "severity": "warning",
                    "code": "TIGHT_BREATHING_ROOM",
                    "shot_id": shot_id,
                    "message": f"only {tail_margin:.2f}s tail margin after dialogue; consider >= 0.25s for breath/reaction",
                })

        if beat_type in IMPACT_BEATS:
            next_beat = ""
            if idx + 1 < len(shots) and isinstance(shots[idx + 1], dict):
                next_beat = str(shots[idx + 1].get("beat_type", "")).strip().lower()
            tail_pad = float(duration) - (lead_in + float(dialogue_sec))
            if next_beat != "reaction" and tail_pad < 0.6:
                findings.append({
                    "severity": "warning",
                    "code": "MISSING_REACTION_SPACE",
                    "shot_id": shot_id,
                    "message": f"{beat_type} beat lacks a following reaction shot or >= 0.6s hold for audience absorption",
                })

        if check_files and manifest_path is not None:
            img = shot.get("image")
            if not img or not resolve_asset(manifest_path, str(img)).is_file():
                findings.append({"severity": "block", "code": "MISSING_IMAGE", "shot_id": shot_id, "message": f"missing image asset: {img}"})
            aud = shot.get("audio")
            if aud and not resolve_asset(manifest_path, str(aud)).is_file():
                findings.append({"severity": "block", "code": "MISSING_AUDIO", "shot_id": shot_id, "message": f"missing audio asset: {aud}"})

        shot_frames = frames_for(float(duration), float(fps))
        timeline.append({
            "shot_id": shot_id,
            "in_frame": cursor_frames,
            "out_frame": cursor_frames + shot_frames,
            "frames": shot_frames,
            "duration_sec": round(shot_frames / float(fps), 4),
            "in_tc": format_tc(cursor_frames, float(fps)),
            "out_tc": format_tc(cursor_frames + shot_frames, float(fps)),
            "beat_type": beat_type,
            "motion": motion,
        })
        cursor_frames += shot_frames
        durations.append(float(duration))

    if isinstance(hook_window, (int, float)) and hook_window > 0:
        if first_hook_sec is None or first_hook_sec > float(hook_window):
            findings.append({
                "severity": "warning",
                "code": "LATE_OPENING_HOOK",
                "message": f"no hook/action/dialogue beat begins within the first {hook_window:.1f}s (first active beat at {first_hook_sec if first_hook_sec is not None else 'none'})",
            })

    if len(durations) >= 5:
        for i in range(len(durations) - 4):
            window = durations[i : i + 5]
            if max(window) - min(window) <= 0.35:
                findings.append({
                    "severity": "warning",
                    "code": "MONOTONOUS_SHOT_LENGTHS",
                    "message": f"shots {i + 1}..{i + 5} all fall within 0.35s duration spread ({min(window):.2f}s..{max(window):.2f}s); check for metronome pacing",
                })
                break

    has_block = any(item["severity"] == "block" for item in findings)
    has_warn = any(item["severity"] == "warning" for item in findings)
    status = "block" if has_block else ("review" if has_warn else "pass")
    avg_len = round(sum(durations) / len(durations), 3) if durations else 0.0
    std_len = (
        round(math.sqrt(sum((d - avg_len) ** 2 for d in durations) / len(durations)), 3)
        if durations
        else 0.0
    )

    return {
        "status": status,
        "project_id": manifest.get("project_id", ""),
        "fps": fps,
        "width": width,
        "height": height,
        "total_shots": len(timeline),
        "total_frames": cursor_frames,
        "total_duration_sec": round(cursor_frames / float(fps), 3),
        "total_timecode": format_tc(cursor_frames, float(fps)),
        "average_shot_length_sec": avg_len,
        "shot_length_stddev_sec": std_len,
        "findings": findings,
        "timeline": timeline,
    }


def _zoompan_expr(motion: str, frames: int, width: int, height: int, fps: float) -> str:
    base = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},setsar=1,format=yuv420p"
    )
    if motion == "static" or frames <= 1:
        return f"{base},fps={fps}"
    step = 0.08 / max(1, frames - 1)
    if motion == "push_in":
        zp = f"zoompan=z='1+{step:.6f}*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={width}x{height}:fps={fps}"
    elif motion == "pull_out":
        zp = f"zoompan=z='1.08-{step:.6f}*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={width}x{height}:fps={fps}"
    elif motion == "pan_left":
        zp = f"zoompan=z='1.08':x='(iw-iw/zoom)*(1-on/{max(1, frames - 1)})':y='ih/2-(ih/zoom/2)':d={frames}:s={width}x{height}:fps={fps}"
    else:  # pan_right
        zp = f"zoompan=z='1.08':x='(iw-iw/zoom)*(on/{max(1, frames - 1)})':y='ih/2-(ih/zoom/2)':d={frames}:s={width}x{height}:fps={fps}"
    return f"{base},{zp},setsar=1,format=yuv420p"


def build_ffmpeg_command(
    manifest: dict[str, Any],
    manifest_path: Path,
    audit: dict[str, Any],
    output_path: Path,
    burn_hud: bool = False,
) -> list[str]:
    fps = float(audit["fps"])
    width = int(audit["width"])
    height = int(audit["height"])
    shots = manifest["shots"]
    cmd = ["ffmpeg", "-y"]
    filter_parts: list[str] = []
    v_labels: list[str] = []
    a_labels: list[str] = []

    input_index = 0
    for idx, (shot, entry) in enumerate(zip(shots, audit["timeline"])):
        img_path = resolve_asset(manifest_path, str(shot["image"]))
        dur = entry["duration_sec"]
        frames = entry["frames"]
        cmd.extend(["-loop", "1", "-t", f"{dur:.4f}", "-i", str(img_path)])
        v_expr = _zoompan_expr(entry["motion"], frames, width, height, fps)
        if burn_hud:
            safe_id = entry["shot_id"].replace(":", "").replace("'", "")
            v_expr += f",drawtext=text='{safe_id} | {entry['in_tc']}':x=24:y=24:fontsize=24:fontcolor=white:box=1:boxcolor=black@0.55"
        v_label = f"[v{idx}]"
        filter_parts.append(f"[{input_index}:v]{v_expr}{v_label}")
        v_labels.append(v_label)
        input_index += 1

        aud = shot.get("audio")
        if aud:
            aud_path = resolve_asset(manifest_path, str(aud))
            cmd.extend(["-i", str(aud_path)])
            start_ms = max(0, int(round((entry["in_frame"] / fps + float(shot.get("audio_offset_sec", 0.0))) * 1000)))
            a_label = f"[a{idx}]"
            filter_parts.append(
                f"[{input_index}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                f"adelay={start_ms}|{start_ms}{a_label}"
            )
            a_labels.append(a_label)
            input_index += 1

    for m_idx, track in enumerate(manifest.get("music_tracks", [])):
        aud = track.get("audio")
        if not aud:
            continue
        aud_path = resolve_asset(manifest_path, str(aud))
        cmd.extend(["-i", str(aud_path)])
        start_ms = max(0, int(round(float(track.get("start_sec", 0.0)) * 1000)))
        gain_db = float(track.get("gain_db", -20.0))
        m_label = f"[m{m_idx}]"
        filter_parts.append(
            f"[{input_index}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"volume={gain_db}dB,adelay={start_ms}|{start_ms}{m_label}"
        )
        a_labels.append(m_label)
        input_index += 1

    filter_parts.append(f"{''.join(v_labels)}concat=n={len(v_labels)}:v=1:a=0[vout]")
    total_dur = audit["total_duration_sec"]
    if a_labels:
        filter_parts.append(
            f"{''.join(a_labels)}amix=inputs={len(a_labels)}:normalize=0:duration=longest,"
            f"atrim=0:{total_dur:.4f},asetpts=PTS-STARTPTS[aout]"
        )
    else:
        filter_parts.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{total_dur:.4f}[aout]")

    cmd.extend([
        "-filter_complex", ";".join(filter_parts),
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(output_path),
    ])
    return cmd


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit and render 2D animatics from a manifest.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Validate animatic manifest and pacing")
    p_audit.add_argument("--manifest", required=True, type=Path)
    p_audit.add_argument("--check-files", action="store_true")
    p_audit.add_argument("--out", type=Path)

    p_render = sub.add_parser("render", help="Render playable MP4 animatic via FFmpeg")
    p_render.add_argument("--manifest", required=True, type=Path)
    p_render.add_argument("--output", required=True, type=Path)
    p_render.add_argument("--burn-hud", action="store_true")
    p_render.add_argument("--dry-run", action="store_true")

    args = parser.parse_args(argv)
    manifest_path: Path = args.manifest.resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if args.command == "audit":
        report = audit_manifest(manifest, manifest_path=manifest_path, check_files=args.check_files)
        text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
        print(text, end="")
        return 2 if report["status"] == "block" else 0

    report = audit_manifest(manifest, manifest_path=manifest_path, check_files=not args.dry_run)
    if report["status"] == "block":
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 2

    output_path: Path = args.output.resolve()
    tmp_output = output_path.with_suffix(".tmp.mp4")
    cmd = build_ffmpeg_command(manifest, manifest_path, report, tmp_output, burn_hud=args.burn_hud)
    if args.dry_run:
        print(json.dumps({"audit": report, "command": cmd}, ensure_ascii=False, indent=2))
        return 0

    if not shutil.which("ffmpeg"):
        print(json.dumps({"error": "ffmpeg not found on PATH", "audit": report}, ensure_ascii=False, indent=2))
        return 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        if tmp_output.exists():
            tmp_output.unlink()
        print(proc.stderr, file=sys.stderr)
        return proc.returncode
    tmp_output.replace(output_path)
    print(json.dumps({"status": "rendered", "output": str(output_path), "audit": report}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
