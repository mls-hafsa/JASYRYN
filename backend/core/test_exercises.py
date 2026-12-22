"""Check that both languages describe the same cases, including their constraints."""
import re
import unittest
from datetime import datetime, timedelta, timezone

from . import logic
from .exercises import TOPICS, extra_tasks


class RegionalCaseTests(unittest.TestCase):
    def test_translations_keep_quantities_times_and_dimensions(self):
        for case in extra_tasks():
            for key in ("context", "prompt", "example", "followup", "criteria", "hint"):
                with self.subTest(slug=case["slug"], field=key):
                    field = case[key]
                    self.assertNotEqual(field["ru"], field["kk"])
                    # Word order can differ. Times and rectangle dimensions must remain paired.
                    pattern = r"\d+(?:\s*×\s*\d+|:\d+)?"
                    self.assertCountEqual(re.findall(pattern, str(field["ru"])),
                                          re.findall(pattern, str(field["kk"])))

    def test_self_check_prompts_are_safe_and_distinct_from_initial_help(self):
        cases = extra_tasks()
        for lang in ("ru", "kk"):
            self.assertEqual(len({case["hint"][lang] for case in cases}), len(cases))
            for case in cases:
                with self.subTest(slug=case["slug"], lang=lang):
                    hint = case["hint"][lang]
                    self.assertIn("?", hint)
                    self.assertNotIn(hint, case["example"][lang])
                    for part in (hint, *case["criteria"][lang]):
                        self.assertFalse(logic.unsafe_reason(part, lang))

    def test_profession_respects_time_boundary_on_a_phone(self):
        now = datetime(2026, 12, 16, tzinfo=timezone.utc)
        for lang in ("ru", "kk"):
            cards = []
            for i, case in enumerate(extra_tasks(), 1):
                card = {k: v[lang] if isinstance(v, dict) else v for k, v in case.items()}
                cards.append(dict(card, id=i, status="open", remaining=1, accepted=True, approved=True,
                                  deadline=now + timedelta(hours=1), replyBy=now + timedelta(hours=2)))
            self.assertCountEqual([card["slug"] for card in cards], TOPICS)
            for card in cards:
                with self.subTest(slug=card["slug"], lang=lang):
                    options = dict(age=16, device="phone", minutes=card["minutes"], interest=card["profession"])
                    result = logic.match(cards, options, lang, now=now)
                    self.assertEqual(result["matches"][0]["id"], card["id"])
                    self.assertFalse(result["alternative"])
                    options["minutes"] -= 1
                    shorter = logic.match(cards, options, lang, now=now)
                    self.assertNotIn(card["id"], [row["id"] for row in shorter["matches"]])
                    self.assertTrue(shorter["alternative"])

    def test_demo_index_and_bilingual_results(self):
        now = datetime(2026, 12, 16, tzinfo=timezone.utc)
        for lang, other in (("ru", "kk"), ("kk", "ru")):
            cards = []
            for i, item in enumerate(logic.demo_tasks(), 1):
                labels = {code: {k: v[code] for k, v in item.items() if isinstance(v, dict)}
                          for code in (lang, other)}
                card = {k: v[lang] if isinstance(v, dict) else v for k, v in item.items()}
                card.update(id=i, status="open", remaining=1, accepted=True, approved=True,
                            deadline=now + timedelta(hours=1), replyBy=now + timedelta(hours=2),
                            search=logic.search_terms(item["slug"], labels))
                self.assertNotIn("hint", card)
                cards.append(card)
            for card in cards:
                query = dict(interest=card["search"]["labels"][0][1], minutes=card["minutes"], device="phone")
                result = logic.match(cards, query, lang, now=now)
                self.assertEqual(result["matches"][0]["id"], card["id"])
                self.assertTrue(result["matches"][0]["exact"])
                self.assertIn(card["profession"], result["matches"][0]["why"])
                query["minutes"] -= 1
                fallback = logic.match(cards, query, lang, now=now)
                self.assertEqual(fallback["minMinutes"], card["minutes"])
                self.assertFalse(any(row["exact"] for row in fallback["matches"]))
