"""Unit tests for the five deterministic director-pipeline helper scripts."""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_module(rel_path: str, mod_name: str):
    path = ROOT / rel_path
    spec = importlib.util.spec_from_file_location(mod_name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


animatic_mod = load_module("skills/animatic-previs/scripts/build_animatic.py", "build_animatic")
nle_mod = load_module("skills/film-editing-director/scripts/export_nle_timeline.py", "export_nle_timeline")
spotting_mod = load_module("skills/sound-scoring-director/scripts/spotting_sheet_check.py", "spotting_sheet_check")
color_audit_mod = load_module("skills/color-vfx-finishing/scripts/color_continuity_audit.py", "color_continuity_audit")
color_script_mod = load_module("skills/color-script-lookdev/scripts/color_script_check.py", "color_script_check")


class AnimaticPrevisTests(unittest.TestCase):
    def test_dialogue_overflow_blocks_and_clean_manifest_passes(self):
        bad = {
            "project_id": "ep01_bad",
            "fps": 24,
            "width": 768,
            "height": 1344,
            "shots": [
                {"shot_id": "S01", "image": "s01.png", "duration_sec": 2.0, "dialogue_sec": 2.8, "beat_type": "hook"},
            ],
        }
        report = animatic_mod.audit_manifest(bad)
        self.assertEqual(report["status"], "block")
        self.assertTrue(any(f["code"] == "DIALOGUE_OVERFLOW" for f in report["findings"]))

        good = {
            "project_id": "ep01_good",
            "fps": 24,
            "width": 768,
            "height": 1344,
            "shots": [
                {"shot_id": "S01", "image": "s01.png", "duration_sec": 2.5, "dialogue_sec": 1.6, "beat_type": "hook", "motion": "push_in"},
                {"shot_id": "S02", "image": "s02.png", "duration_sec": 3.5, "dialogue_sec": 2.2, "beat_type": "heavy_line", "motion": "static"},
                {"shot_id": "S03", "image": "s03.png", "duration_sec": 2.0, "dialogue_sec": 0.0, "beat_type": "reaction", "motion": "static"},
            ],
        }
        ok = animatic_mod.audit_manifest(good)
        self.assertEqual(ok["status"], "pass")
        self.assertEqual(ok["total_frames"], 192)
        self.assertEqual(ok["total_timecode"], "00:00:08:00")

    def test_missing_reaction_and_monotony_trigger_review_warnings(self):
        manifest = {
            "project_id": "ep01_warn",
            "fps": 24,
            "width": 768,
            "height": 1344,
            "shots": [
                {"shot_id": f"S0{i}", "image": f"s0{i}.png", "duration_sec": 3.0, "dialogue_sec": 2.6, "beat_type": "heavy_line" if i == 1 else "dialogue"}
                for i in range(1, 6)
            ],
        }
        report = animatic_mod.audit_manifest(manifest)
        self.assertEqual(report["status"], "review")
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("MISSING_REACTION_SPACE", codes)
        self.assertIn("MONOTONOUS_SHOT_LENGTHS", codes)

    def test_dry_run_command_builds_valid_ffmpeg_args(self):
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            manifest_path = base / "animatic_manifest.json"
            manifest = {
                "project_id": "dry_run_test",
                "fps": 24,
                "width": 768,
                "height": 1344,
                "shots": [
                    {"shot_id": "S01", "image": "s01.png", "duration_sec": 2.0, "beat_type": "hook", "motion": "push_in"},
                    {"shot_id": "S02", "image": "s02.png", "duration_sec": 3.0, "beat_type": "reaction", "motion": "static"},
                ],
            }
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            out_mp4 = base / "out.mp4"
            rc = animatic_mod.main(["render", "--manifest", str(manifest_path), "--output", str(out_mp4), "--burn-hud", "--dry-run"])
            self.assertEqual(rc, 0)


class NleTimelineExportTests(unittest.TestCase):
    def test_export_edl_otio_and_fcpxml_with_jl_cuts(self):
        plan = {
            "timeline_name": "EP01_FineCut",
            "fps": 24,
            "width": 768,
            "height": 1344,
            "start_tc_frames": 86400,
            "clips": [
                {
                    "clip_id": "C001", "reel": "ep01a", "source_file": "renders/s01.mp4",
                    "src_in_frame": 10, "src_out_frame": 70, "audio_l_cut_frames": 12,
                    "cut_motive": "opening", "notes": "Push door open",
                },
                {
                    "clip_id": "C002", "reel": "ep01b", "source_file": "renders/s02.mp4",
                    "src_in_frame": 6, "src_out_frame": 102, "audio_j_cut_frames": 8,
                    "cut_motive": "reaction", "notes": "Silent reaction under L-cut",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            plan_path = base / "cut_plan.json"
            out_dir = base / "turnover"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            rc = nle_mod.main(["--input", str(plan_path), "--out-dir", str(out_dir), "--formats", "edl,otio,fcpxml"])
            self.assertEqual(rc, 0)

            edl_text = (out_dir / "EP01_FineCut.edl").read_text(encoding="utf-8")
            self.assertIn("TITLE: EP01_FineCut", edl_text)
            self.assertIn("001  EP01A", edl_text)
            self.assertIn("l_cut=12f", edl_text)

            otio_data = json.loads((out_dir / "EP01_FineCut.otio").read_text(encoding="utf-8"))
            self.assertEqual(otio_data["OTIO_SCHEMA"], "Timeline.1")
            self.assertEqual(len(otio_data["tracks"]["children"]), 2)
            self.assertEqual(otio_data["tracks"]["children"][1]["children"][0]["metadata"]["l_cut_frames"], 12)

            fcpxml_root = ET.fromstring((out_dir / "EP01_FineCut.fcpxml").read_text(encoding="utf-8"))
            self.assertEqual(fcpxml_root.tag, "fcpxml")
            clips = fcpxml_root.findall(".//asset-clip")
            self.assertEqual(len(clips), 2)

    def test_invalid_frame_range_blocks(self):
        bad = {
            "timeline_name": "BadCut",
            "fps": 24,
            "clips": [{"clip_id": "C001", "source_file": "a.mp4", "src_in_frame": 50, "src_out_frame": 40}],
        }
        _, report = nle_mod.validate_and_analyze(bad)
        self.assertEqual(report["status"], "block")
        self.assertTrue(any(f["code"] == "INVALID_RANGE" for f in report["findings"]))


class SpottingSheetCheckTests(unittest.TestCase):
    def test_music_over_dialogue_without_vocal_carve_blocks(self):
        sheet = {
            "project_id": "ep01_spot",
            "duration_sec": 60.0,
            "dialogue_windows": [{"id": "D01", "start_sec": 5.0, "end_sec": 15.0}],
            "cues": [
                {"cue_id": "Q01", "kind": "music", "motif_id": "M01", "start_sec": 0.0, "end_sec": 55.0, "trigger": "open"},
            ],
        }
        report = spotting_mod.audit_spotting_sheet(sheet)
        self.assertEqual(report["status"], "block")
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("MISSING_VOCAL_CARVE", codes)
        self.assertIn("WALL_TO_WALL_MUSIC", codes)

    def test_vocal_safe_scoring_with_strategic_silence_passes(self):
        sheet = {
            "project_id": "ep01_spot_ok",
            "duration_sec": 60.0,
            "dialogue_windows": [{"id": "D01", "start_sec": 5.0, "end_sec": 15.0}],
            "cues": [
                {
                    "cue_id": "Q01", "kind": "music", "motif_id": "M01", "start_sec": 2.0, "end_sec": 24.0,
                    "energy_level": 2, "trigger": "door opens", "vocal_carve": "sub-bass cello drone <180Hz",
                },
                {
                    "cue_id": "Q02", "kind": "silence", "start_sec": 24.0, "end_sec": 27.0,
                    "energy_level": 1, "trigger": "verdict lands",
                },
            ],
        }
        report = spotting_mod.audit_spotting_sheet(sheet)
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["silence_cues"], 1)


class ColorContinuityAuditTests(unittest.TestCase):
    def test_image_pixel_measurement_detects_severe_cast_and_matches_clean_shot(self):
        from PIL import Image

        with tempfile.TemporaryDirectory() as raw:
            base = Path(raw)
            Image.new("RGB", (64, 64), (120, 118, 115)).save(base / "hero.png")
            Image.new("RGB", (64, 64), (122, 119, 114)).save(base / "match.png")
            Image.new("RGB", (64, 64), (70, 130, 175)).save(base / "bad_cast.png")
            manifest = {
                "project_id": "color_test",
                "scenes": [
                    {
                        "scene_id": "SC01",
                        "hero_ref": {"frame": "hero.png"},
                        "shots": [
                            {"shot_id": "S01", "frame": "match.png"},
                            {"shot_id": "S02", "frame": "bad_cast.png"},
                            {"shot_id": "S03", "frame": "bad_cast.png", "intentional_light_shift": True},
                        ],
                    }
                ],
            }
            report = color_audit_mod.audit_color_continuity(manifest, base_dir=base)
            self.assertEqual(report["status"], "block")
            shots = {s["shot_id"]: s for s in report["scenes"][0]["shots"]}
            self.assertEqual(shots["S01"]["status"], "pass")
            self.assertEqual(shots["S02"]["status"], "block")
            self.assertEqual(shots["S03"]["status"], "pass")
            self.assertTrue(any(f["code"] == "SEVERE_WB_CAST" for f in report["findings"]))


class ColorScriptLookdevTests(unittest.TestCase):
    def test_stripboard_orders_poc_gate_first_and_flags_flat_or_unmotivated_jumps(self):
        payload = {
            "project_id": "lookdev_ep01",
            "scenes": [
                {
                    "scene_id": "SC01", "act": "open", "dominant_palette": ["slate"],
                    "temp_kelvin_band": "cool", "key_luminance": "mid", "contrast": "low",
                    "light_motivation": "overcast window", "risk_tier": "low", "asset_group": ["C01", "S01"],
                },
                {
                    "scene_id": "SC02", "act": "turn", "dominant_palette": ["amber"],
                    "temp_kelvin_band": "warm", "key_luminance": "low", "contrast": "high",
                    "light_motivation": "tungsten lamp", "continuous_with_prev": True,
                    "risk_tier": "poc_gate", "poc_hypothesis": "verify two-shot skin tone under low tungsten",
                    "asset_group": ["C01", "C02", "S02"],
                },
            ],
        }
        report = color_script_mod.audit_color_script(payload)
        self.assertEqual(report["status"], "review")
        self.assertEqual(report["stripboard_order"][0]["scene_id"], "SC02")
        self.assertTrue(any(f["code"] == "UNMOTIVATED_CONTINUOUS_TEMP_JUMP" for f in report["findings"]))

        payload["scenes"][1]["light_change_event"] = "protagonist switches off fluorescent ceiling light and turns on amber desk lamp"
        clean = color_script_mod.audit_color_script(payload)
        self.assertEqual(clean["status"], "pass")


if __name__ == "__main__":
    unittest.main()
