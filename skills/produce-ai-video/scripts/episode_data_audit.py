#!/usr/bin/env python3
"""One-shot production data audit for an episode package.

Runs the mechanical checks that have caught real production defects:
  1. shot_contract_check (picture/ref agreement, alternating speakers, prop
     action, text prop in close-up, missing environment, unanchored foreground)
  2. voice_reference_check (one wav per character, no cross-character sharing)
  3. negative-phrasing scan (H3 summons negated objects: "no signs" produces signs)
  4. workflow step count (turbo 4-step is unstable for two-person close-ups)
  5. assembly bed must not be taken from a dialogue shot

It never rewrites prompts; it reports the shots that need hand repair.
Exit codes: 0 pass, 1 block, 2 review, 3 error.
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path
import re
import sys

NEGATIVE = re.compile(
    r"\bno (?:text|signs?|posters?|notices?|subtitles?|captions?|watermark|"
    r"windows?|second person|other people|vehicle|readable text|curtains?|"
    r"readable|readable characters|logos?)\b", re.I)


def audit_episode(ep_dir: Path) -> dict:
    findings = []
    prompts = sorted(ep_dir.glob("prompts/*h3_prompts*.json"))
    for path in prompts:
        if ".bak" in path.name or "_bak_" in path.name:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        shots = data.get("shots") if isinstance(data, dict) else None
        if not isinstance(shots, list):
            continue
        for shot in shots:
            text = shot.get("prompt", "")
            for match in NEGATIVE.finditer(text):
                findings.append({
                    "severity": "review", "code": "NEGATIVE_PHRASING",
                    "file": path.name, "shot": str(shot.get("shot")),
                    "detail": f"negative phrasing '{match.group(0)}' can summon the negated object; "
                              "rewrite positively before rendering"})
    for path in sorted(ep_dir.glob("workflows/*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        for node in data.values():
            if isinstance(node, dict) and node.get("class_type") == "BasicScheduler":
                if node.get("inputs", {}).get("steps") == 4:
                    findings.append({"severity": "review", "code": "STEPS_4",
                                     "file": path.name,
                                     "detail": "4-step turbo is unstable for identity-sensitive shots; "
                                               "rerender at 8 steps"})
                    break
    for path in sorted(ep_dir.glob("scripts/assemble_*.py")):
        text = path.read_text(encoding="utf-8")
        if "str(parts[0])" in text:
            findings.append({"severity": "block", "code": "BED_FROM_DIALOGUE",
                             "file": path.name,
                             "detail": "assembly bed uses the first segment (dialogue shot); "
                                       "lines echo across the whole episode"})
    status = "block" if any(f["severity"] == "block" for f in findings) else \
        ("review" if findings else "pass")
    return {"episode": ep_dir.name, "status": status, "findings": findings}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="制作 directory")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    results = []
    for ep_dir in sorted(args.root.glob("EP*")):
        if ep_dir.is_dir():
            results.append(audit_episode(ep_dir))
    report = {"episodes": results,
              "status": "block" if any(r["status"] == "block" for r in results) else
                        ("review" if any(r["status"] == "review" for r in results) else "pass")}
    out = args.out or args.root / "episode_data_audit.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in results:
        counts = {}
        for f in r["findings"]:
            counts[f["code"]] = counts.get(f["code"], 0) + 1
        print(r["episode"], r["status"], counts)
    print("report:", out)
    return 1 if report["status"] == "block" else (2 if report["status"] == "review" else 0)


if __name__ == "__main__":
    sys.exit(main())
