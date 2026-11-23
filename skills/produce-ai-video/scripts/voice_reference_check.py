#!/usr/bin/env python3
"""Voice-reference mapping gate.

Every character must use exactly one locked voice reference across the whole
series, and one reference file must never be shared by two characters. Scans
episode prompt JSON files (top-level 'shots' list with audio_refs) and reports:
  - SHARED_VOICE: one wav is used by more than one character (block)
  - MULTIPLE_REFS: one character uses more than one wav (block)
  - UNKNOWN_SPEAKER: an audio ref is attached but no known character appears in
    the prompt (review)

Exit codes: 0 pass, 1 block, 2 review, 3 error.
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path
import re
import sys

DEFAULT_CHARACTERS = ["韩峥", "沈远", "沈国栋", "周启明", "老赵", "老魏", "陈某",
                      "邱建民", "李承泽", "方某", "公诉人"]
ENGLISH = {"韩峥": "Han Zheng", "沈远": "Shen Yuan", "沈国栋": "Shen Guodong",
           "周启明": "Zhou Qiming", "老赵": "Lao Zhao", "老魏": "Lao Wei"}
NAME_EN = {v: k for k, v in ENGLISH.items()}
NAME_EN.update({"Qiu Jianmin": "邱建民", "Li Chengze": "李承泽", "Chen": "陈某"})


def scan(paths: list[Path], characters: list[str]) -> tuple[dict, dict, list[dict]]:
    by_character: dict[str, dict[str, set]] = {}
    by_wav: dict[str, set] = {}
    unknown = []
    for path in paths:
        ep = path.parts[-3] if len(path.parts) >= 3 else path.parent.name
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        shots = data.get("shots") if isinstance(data, dict) else None
        if not isinstance(shots, list):
            continue
        for shot in shots:
            text = shot.get("prompt", "")
            refs = shot.get("audio_refs", [])
            # Assign each audio ref to the character it serves, by tag:
            #   1. explicit "<Audio N> ... for <Subject M>" definitions;
            #   2. name-based "<Audio N> is <Name>'s voice" definitions;
            #   3. fallback: the single speaking/present character.
            # Characters merely present in the scene do not count.
            audio_subject = {m.group(1): m.group(2) for m in
                             re.finditer(r"<Audio (\d+)>[^\n]*?for <Subject (\d+)>", text)}
            audio_name = {m.group(1): m.group(2).strip() for m in
                          re.finditer(r"<Audio (\d+)> is ([A-Za-z][A-Za-z ]+?|韩峥|沈远|沈国栋|周启明|老赵|老魏|陈某|邱建民|李承泽|公诉人)'s voice", text)}
            defs = {m.group(1): m.group(2).strip() for m in
                    re.finditer(r"<Subject (\d+)> \(S\d\), ([A-Za-z][A-Za-z ]+?|韩峥|沈远|沈国栋|周启明|老赵|老魏|陈某|邱建民|李承泽|公诉人):", text)}
            speaking = {m.group(1) for m in re.finditer(r"<Subject (\d+)>[^\n<]*?says", text)}
            speakers = {defs[s] for s in speaking if s in defs}
            all_present = [name for name in characters
                           if name in text or ENGLISH.get(name, "\0") in text]
            fallback = next(iter(speakers)) if len(speakers) == 1 else (
                all_present[0] if len(all_present) == 1 else None)
            for ref in refs:
                wav = Path(ref.get("file", "")).name
                if not wav:
                    continue
                tag = str(ref.get("tag", "1"))
                subject = audio_subject.get(tag)
                name = audio_name.get(tag)
                if subject is not None and subject in defs:
                    name = defs[subject]
                if name is None:
                    name = fallback
                if name is None:
                    unknown.append({"file": str(path), "shot": shot.get("shot"), "wav": wav})
                    continue
                name = NAME_EN.get(name, name)
                by_character.setdefault(name, {}).setdefault(wav, set()).add(ep)
                by_wav.setdefault(wav, set()).add(name)
    return by_character, by_wav, unknown


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompts", nargs="+", required=True,
                        help="prompt JSON paths or glob patterns")
    parser.add_argument("--characters", default=",".join(DEFAULT_CHARACTERS))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    paths = []
    for pattern in args.prompts:
        paths.extend(Path(p) for p in sorted(glob.glob(pattern)))
    if not paths:
        print(json.dumps({"status": "ERROR", "error": "no prompt files"}, ensure_ascii=False))
        return 3
    characters = [c.strip() for c in args.characters.split(",") if c.strip()]
    by_character, by_wav, unknown = scan(paths, characters)
    findings = []
    for wav, users in sorted(by_wav.items()):
        if len(users) > 1:
            findings.append({"severity": "block", "code": "SHARED_VOICE", "wav": wav,
                             "detail": f"{wav} is used by {sorted(users)}"})
    for name, refs in sorted(by_character.items()):
        if len(refs) > 1:
            findings.append({"severity": "block", "code": "MULTIPLE_REFS", "character": name,
                             "detail": f"{name} uses {sorted(refs)} across episodes "
                                       f"{sorted({e for eps in refs.values() for e in eps})}"})
    for item in unknown:
        findings.append({"severity": "review", "code": "UNKNOWN_SPEAKER", **item})
    blocks = [f for f in findings if f["severity"] == "block"]
    status = "block" if blocks else ("review" if findings else "pass")
    report = {"status": status, "findings": findings,
              "characters": {n: sorted(r) for n, r in by_character.items()}}
    print(json.dumps(report, ensure_ascii=False, indent=2 if not args.json else None))
    return 1 if blocks else (2 if findings else 0)


if __name__ == "__main__":
    sys.exit(main())
