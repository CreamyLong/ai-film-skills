#!/usr/bin/env python3
"""Audit cross-shot color continuity (luminance, black floor, contrast, WB RGB shift) against a scene hero frame."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any


def compute_stats_from_image(image_path: Path) -> dict[str, float]:
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("Pillow is required to measure image pixels directly; pass precomputed stats or install Pillow") from exc

    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        # Downsample for fast, deterministic statistical measurement
        rgb.thumbnail((256, 256))
        pixels = list(rgb.getdata())

    if not pixels:
        raise ValueError(f"empty image: {image_path}")

    n = len(pixels)
    r_vals = [p[0] for p in pixels]
    g_vals = [p[1] for p in pixels]
    b_vals = [p[2] for p in pixels]
    luma = sorted(0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2] for p in pixels)

    mean_r = sum(r_vals) / n
    mean_g = sum(g_vals) / n
    mean_b = sum(b_vals) / n
    mean_luma = sum(luma) / n
    p05 = luma[max(0, int(0.05 * (n - 1)))]
    p95 = luma[min(n - 1, int(0.95 * (n - 1)))]
    return {
        "mean_r": round(mean_r, 2),
        "mean_g": round(mean_g, 2),
        "mean_b": round(mean_b, 2),
        "mean_luma": round(mean_luma, 2),
        "black_p05": round(p05, 2),
        "highlight_p95": round(p95, 2),
        "contrast_span": round(p95 - p05, 2),
    }


def _resolve_stats(entry: dict[str, Any], base_dir: Path | None) -> dict[str, float]:
    if isinstance(entry.get("stats"), dict):
        s = entry["stats"]
        r = float(s["mean_r"])
        g = float(s["mean_g"])
        b = float(s["mean_b"])
        luma = float(s.get("mean_luma", 0.2126 * r + 0.7152 * g + 0.0722 * b))
        p05 = float(s.get("black_p05", max(0.0, luma - 40.0)))
        p95 = float(s.get("highlight_p95", min(255.0, luma + 40.0)))
        return {
            "mean_r": round(r, 2),
            "mean_g": round(g, 2),
            "mean_b": round(b, 2),
            "mean_luma": round(luma, 2),
            "black_p05": round(p05, 2),
            "highlight_p95": round(p95, 2),
            "contrast_span": round(p95 - p05, 2),
        }
    frame = entry.get("frame")
    if not frame:
        raise ValueError("each entry requires either 'stats' or 'frame'")
    p = Path(str(frame))
    if not p.is_absolute() and base_dir is not None:
        p = base_dir / p
    return compute_stats_from_image(p)


def audit_color_continuity(manifest: dict[str, Any], base_dir: Path | None = None) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    scenes = manifest.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        return {
            "status": "block",
            "project_id": manifest.get("project_id", ""),
            "scenes": [],
            "findings": [{"severity": "block", "code": "EMPTY_SCENES", "message": "manifest requires non-empty scenes list"}],
        }

    scene_reports: list[dict[str, Any]] = []
    for s_idx, scene in enumerate(scenes):
        scene_id = str(scene.get("scene_id", f"SC{s_idx + 1:02d}"))
        hero = scene.get("hero_ref")
        shots = scene.get("shots", [])
        if not isinstance(hero, dict):
            findings.append({"severity": "block", "scene_id": scene_id, "code": "MISSING_HERO_REF", "message": "scene requires hero_ref"})
            continue
        try:
            hero_stats = _resolve_stats(hero, base_dir)
        except (ValueError, KeyError, OSError, RuntimeError) as exc:
            findings.append({"severity": "block", "scene_id": scene_id, "code": "HERO_READ_ERROR", "message": str(exc)})
            continue

        shot_results: list[dict[str, Any]] = []
        for idx, shot in enumerate(shots):
            shot_id = str(shot.get("shot_id", f"{scene_id}_S{idx + 1:02d}"))
            intentional = bool(shot.get("intentional_light_shift", False))
            try:
                st = _resolve_stats(shot, base_dir)
            except (ValueError, KeyError, OSError, RuntimeError) as exc:
                findings.append({"severity": "block", "scene_id": scene_id, "shot_id": shot_id, "code": "SHOT_READ_ERROR", "message": str(exc)})
                continue

            d_luma = round(st["mean_luma"] - hero_stats["mean_luma"], 2)
            d_black = round(st["black_p05"] - hero_stats["black_p05"], 2)
            d_r = st["mean_r"] - hero_stats["mean_r"]
            d_g = st["mean_g"] - hero_stats["mean_g"]
            d_b = st["mean_b"] - hero_stats["mean_b"]
            wb_shift = round(max(abs(d_r - d_g), abs(d_b - d_g)), 2)

            # Suggested multiplicative CDL-style correction toward hero reference
            gain_r = round(hero_stats["mean_r"] / max(1.0, st["mean_r"]), 3)
            gain_g = round(hero_stats["mean_g"] / max(1.0, st["mean_g"]), 3)
            gain_b = round(hero_stats["mean_b"] / max(1.0, st["mean_b"]), 3)
            lift_delta = round((hero_stats["black_p05"] - st["black_p05"]) / 255.0, 4)

            shot_severity = "pass"
            if not intentional:
                if abs(d_luma) > 45.0:
                    shot_severity = "block"
                    findings.append({
                        "severity": "block", "scene_id": scene_id, "shot_id": shot_id,
                        "code": "SEVERE_LUMA_JUMP",
                        "message": f"luma drift {d_luma:+.1f} vs hero exceeds 45; check exposure or light mismatch",
                    })
                elif abs(d_luma) > 28.0:
                    shot_severity = "review"
                    findings.append({
                        "severity": "warning", "scene_id": scene_id, "shot_id": shot_id,
                        "code": "LUMA_DRIFT",
                        "message": f"luma drift {d_luma:+.1f} vs hero; apply exposure match",
                    })

                if abs(d_black) > 30.0:
                    shot_severity = "block"
                    findings.append({
                        "severity": "block", "scene_id": scene_id, "shot_id": shot_id,
                        "code": "SEVERE_BLACK_FLOOR_JUMP",
                        "message": f"black floor P05 drift {d_black:+.1f} exceeds 30; shadows will pop on cut",
                    })
                elif abs(d_black) > 18.0:
                    if shot_severity == "pass":
                        shot_severity = "review"
                    findings.append({
                        "severity": "warning", "scene_id": scene_id, "shot_id": shot_id,
                        "code": "BLACK_FLOOR_DRIFT",
                        "message": f"black floor P05 drift {d_black:+.1f}; align lift/shadows",
                    })

                if wb_shift > 24.0:
                    shot_severity = "block"
                    findings.append({
                        "severity": "block", "scene_id": scene_id, "shot_id": shot_id,
                        "code": "SEVERE_WB_CAST",
                        "message": f"white-balance RGB shift {wb_shift:.1f} exceeds 24; visible color cast jump",
                    })
                elif wb_shift > 14.0:
                    if shot_severity == "pass":
                        shot_severity = "review"
                    findings.append({
                        "severity": "warning", "scene_id": scene_id, "shot_id": shot_id,
                        "code": "WB_DRIFT",
                        "message": f"white-balance RGB shift {wb_shift:.1f}; match tint/temperature",
                    })

            shot_results.append({
                "shot_id": shot_id,
                "status": shot_severity,
                "intentional_light_shift": intentional,
                "stats": st,
                "deltas": {
                    "luma": d_luma,
                    "black_p05": d_black,
                    "wb_rgb_shift": wb_shift,
                },
                "suggested_grade": {
                    "gain_rgb": [gain_r, gain_g, gain_b],
                    "lift_offset": lift_delta,
                },
            })

        scene_reports.append({
            "scene_id": scene_id,
            "hero_stats": hero_stats,
            "shots": shot_results,
        })

    has_block = any(item["severity"] == "block" for item in findings)
    has_warn = any(item["severity"] == "warning" for item in findings)
    return {
        "status": "block" if has_block else ("review" if has_warn else "pass"),
        "project_id": manifest.get("project_id", ""),
        "scenes": scene_reports,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit cross-shot color continuity against scene hero frames.")
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)

    manifest_path = args.manifest.resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    report = audit_color_continuity(manifest, base_dir=manifest_path.parent)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(text, end="")
    return 2 if report["status"] == "block" else 0


if __name__ == "__main__":
    sys.exit(main())
