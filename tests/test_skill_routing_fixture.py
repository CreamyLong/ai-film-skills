"""Routing fixture coverage: every Skill has an authored request case.

Two gates:

1. Coverage — each Skill has at least one ``expect`` case, and every case
   names a real Skill.
2. Discriminability — near-miss ``avoid`` cases must not rank the avoided
   Skill first under the offline lexical baseline. This catches description
   boundaries that were never declared: two Skills sharing the same
   trigger vocabulary with nothing to tell them apart.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import skill_routing_eval as routing  # noqa: E402


def load_cases() -> list[dict]:
    return json.loads((ROOT / "tests" / "fixtures" / "skill_routing_cases.json")
                      .read_text(encoding="utf-8"))


class SkillRoutingFixtureTests(unittest.TestCase):
    def test_cases_cover_every_skill_and_target_real_names(self):
        cases = load_cases()
        skills = set(routing.load_skills())
        self.assertTrue(cases)
        queries: set[str] = set()
        expected: set[str] = set()
        for case in cases:
            self.assertIn("query", case)
            has_expect = "expect" in case
            has_avoid = "avoid" in case
            self.assertNotEqual(has_expect, has_avoid,
                                f"case needs exactly one of expect/avoid: {case}")
            self.assertNotIn(case["query"], queries, "duplicate routing query")
            queries.add(case["query"])
            if has_expect:
                self.assertIn(case["expect"], skills,
                              f"unknown skill {case['expect']}")
                expected.add(case["expect"])
            else:
                self.assertIn(case["avoid"], skills,
                              f"unknown skill {case['avoid']}")
        missing = sorted(skills - expected)
        self.assertEqual(missing, [], f"no routing case for: {missing}")

    def test_near_miss_cases_do_not_route_to_the_avoided_skill(self):
        """Description boundaries must actually separate confusable Skills."""
        cases = [c for c in load_cases() if "avoid" in c]
        self.assertTrue(cases, "no near-miss (avoid) cases authored")
        skills = routing.load_skills()
        failures = []
        for case in cases:
            ranked = routing.lexical_rank(case["query"], skills)
            if ranked[0][0] == case["avoid"]:
                failures.append(
                    f"{case['query']!r} -> {case['avoid']} "
                    f"(top3: {[n for n, _ in ranked[:3]]})")
        self.assertEqual(failures, [],
                         "near-miss query still ranks the avoided Skill first:\n"
                         + "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
