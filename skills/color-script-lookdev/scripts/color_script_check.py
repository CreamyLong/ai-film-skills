#!/usr/bin/env python3
"""Validate full-film color script progression and risk-first stripboard scheduling."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


VALID_TEMPS = {"cool", "neutral", "warm", "mixed_contrast"}
VALID_LUMA = {"low", "mid", "high"}
VALID_CONTRAST = {"low", "medium", "high"}
VALID_RISKS = {"poc_gate", "high", "medium", "low"}
RISK_ORDER = {"poc_gate": 0, "high": 1, "medium": 2, "low": 3}


def audit_color_script(payload: dict[str, Any]) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    scenes = payload.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        return {
            "status": "block",
            "project_id": payload.get("project_id", ""),
            "total_scenes": 0,
            "stripboard_order": [],
            "findings": [{"severity": "block", "code": "EMPTY_SCENES", "message": "scenes must be a non-empty list"}],
        }

    seen_ids: set[str] = set()
    luma_set: set[str] = set()
    temp_set: set[str] = set()
    contrast_set: set[str] = set()
    poc_count = 0
    high_count = 0
    prev_scene: dict[str, Any] | None = None
    stripboard_items: list[dict[str, Any]] = []

    for idx, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            findings.append({"severity": "block", "code": "INVALID_SCENE", "index": idx, "message": "scene must be an object"})
            continue

        sid = str(scene.get("scene_id", "")).strip() or f"SC{idx + 1:02d}"
        if sid in seen_ids:
            findings.append({"severity": "block", "code": "DUPLICATE_SCENE_ID", "scene_id": sid, "message": f"duplicate scene_id {sid}"})
        seen_ids.add(sid)

        palette = scene.get("dominant_palette")
        if not isinstance(palette, list) or not palette:
            findings.append({"severity": "block", "code": "MISSING_PALETTE", "scene_id": sid, "message": "dominant_palette must be a non-empty list"})

        temp = str(scene.get("temp_kelvin_band", "")).strip().lower()
        luma = str(scene.get("key_luminance", "")).strip().lower()
        contrast = str(scene.get("contrast", "")).strip().lower()
        risk = str(scene.get("risk_tier", "medium")).strip().lower()
        light_motive = str(scene.get("light_motivation", "")).strip()

        if temp not in VALID_TEMPS:
            findings.append({"severity": "block", "code": "INVALID_TEMP", "scene_id": sid, "message": f"invalid temp_kelvin_band: {temp}"})
        else:
            temp_set.add(temp)
        if luma not in VALID_LUMA:
            findings.append({"severity": "block", "code": "INVALID_LUMA", "scene_id": sid, "message": f"invalid key_luminance: {luma}"})
        else:
            luma_set.add(luma)
        if contrast not in VALID_CONTRAST:
            findings.append({"severity": "block", "code": "INVALID_CONTRAST", "scene_id": sid, "message": f"invalid contrast: {contrast}"})
        else:
            contrast_set.add(contrast)
        if risk not in VALID_RISKS:
            findings.append({"severity": "block", "code": "INVALID_RISK_TIER", "scene_id": sid, "message": f"invalid risk_tier: {risk}"})
        if not light_motive:
            findings.append({"severity": "block", "code": "MISSING_LIGHT_MOTIVATION", "scene_id": sid, "message": "light_motivation is required for every scene"})

        if risk == "poc_gate":
            poc_count += 1
            if not str(scene.get("poc_hypothesis", "")).strip():
                findings.append({
                    "severity": "warning",
                    "code": "MISSING_POC_HYPOTHESIS",
                    "scene_id": sid,
                    "message": "poc_gate scene should declare a concrete poc_hypothesis to test before bulk generation",
                })
        elif risk == "high":
            high_count += 1

        if scene.get("continuous_with_prev") and prev_scene is not None:
            prev_temp = str(prev_scene.get("temp_kelvin_band", "")).strip().lower()
            prev_luma = str(prev_scene.get("key_luminance", "")).strip().lower()
            if (prev_temp == "cool" and temp == "warm") or (prev_temp == "warm" and temp == "cool"):
                if not str(scene.get("light_change_event", "")).strip():
                    findings.append({
                        "severity": "warning",
                        "code": "UNMOTIVATED_CONTINUOUS_TEMP_JUMP",
                        "scene_id": sid,
                        "message": f"continuous scene flips temperature {prev_temp}->{temp} without explicit light_change_event",
                    })
            if (prev_luma == "low" and luma == "high") or (prev_luma == "high" and luma == "low"):
                if not str(scene.get("light_change_event", "")).strip():
                    findings.append({
                        "severity": "warning",
                        "code": "UNMOTIVATED_CONTINUOUS_LUMA_JUMP",
                        "scene_id": sid,
                        "message": f"continuous scene jumps luminance {prev_luma}->{luma} without explicit light_change_event",
                    })

        stripboard_items.append({
            "scene_id": sid,
            "risk_tier": risk,
            "act": str(scene.get("act", "")),
            "asset_group": scene.get("asset_group", []),
            "poc_hypothesis": str(scene.get("poc_hypothesis", "")),
            "script_order": idx + 1,
        })
        prev_scene = scene

    if len(scenes) >= 4 and len(luma_set) <= 1 and len(temp_set) <= 1 and len(contrast_set) <= 1:
        findings.append({
            "severity": "warning",
            "code": "FLAT_VISUAL_ARC",
            "message": "4+ scenes share identical temperature, luminance, and contrast; verify whether flat look is intentional",
        })

    if (len(scenes) >= 4 or high_count >= 1) and poc_count == 0:
        findings.append({
            "severity": "warning",
            "code": "NO_POC_GATE_SCHEDULED",
            "message": "no scene is marked poc_gate; schedule the hardest 1-3 Hero Shots first before bulk generation",
        })

    stripboard_order = sorted(
        stripboard_items,
        key=lambda item: (RISK_ORDER.get(item["risk_tier"], 9), tuple(sorted(map(str, item["asset_group"]))), item["script_order"]),
    )
    has_block = any(item["severity"] == "block" for item in findings)
    has_warn = any(item["severity"] == "warning" for item in findings)
    return {
        "status": "block" if has_block else ("review" if has_warn else "pass"),
        "project_id": payload.get("project_id", ""),
        "total_scenes": len(scenes),
        "poc_gate_count": poc_count,
        "visual_range": {
            "temperatures": sorted(temp_set),
            "luminance_keys": sorted(luma_set),
            "contrasts": sorted(contrast_set),
        },
        "stripboard_order": stripboard_order,
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit color_script.json and output a risk-first production stripboard.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    report = audit_color_script(payload)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(text, end="")
    return 2 if report["status"] == "block" else 0


if __name__ == "__main__":
    sys.exit(main())
