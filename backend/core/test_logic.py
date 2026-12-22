"""Fast, offline unit tests. All event records here are synthetic fixtures."""
import unittest
from datetime import datetime, timedelta, timezone

from . import logic


NOW = datetime(2026, 12, 14, 5, 0, tzinfo=timezone.utc)
END = NOW + timedelta(hours=1)
TOMORROW = END + timedelta(days=1)
ANSWER = {"solution": "План на бумаге", "reason": "Сверяю шаги", "check": "Повторяю расчёт"}
INPUT = {"context": "Кружки начинаются в один час", "decision": "Выбор расписания",
         "skill": "Координация", "action": "Спланировать"}


def cards(lang="ru"):
    for i, item in enumerate(logic.demo_tasks(), start=1):
        task = {k: v[lang] if isinstance(v, dict) else v for k, v in item.items()}
        yield dict(
            task, id=i, approved=True, accepted=True, remaining=1, status="open",
            deadline=END.isoformat(), replyBy=TOMORROW.isoformat(),
        )


class ExercisesTest(unittest.TestCase):
    def test_catalogue_is_bilingual_and_has_no_grades(self):
        for lang in ("ru", "kk"):
            tasks = list(cards(lang))
            self.assertEqual([t["slug"] for t in tasks], ["bell", "translation", "law", "teaching", "data", "design",
                "backend", "logistics", "agriculture", "engineering", "ecology", "journalism"])
            for task in tasks:
                self.assertEqual(len(task["criteria"]), 2)
                for key in ("title", "skill", "profession", "action", "context", "prompt",
                            "example", "followup", "result"):
                    self.assertTrue(task[key].strip())
                    self.assertFalse(logic.unsafe_reason(task[key], lang))
                self.assertNotIn("review", task)
                self.assertNotIn("5:00", task["prompt"])
                check = logic.self_check(task, ANSWER, lang)
                self.assertEqual(set(check), {"text"})
                self.assertTrue(check["text"])

    def test_parallel_work_and_modified_duration(self):
        self.assertEqual(logic.ready_times(), (150, 180, 210, 240, 270, 300))
        self.assertEqual(sum(t <= 240 for t in logic.ready_times()), 4)
        self.assertEqual(logic.ready_times(3, 20, 90), (110, 130, 150))
        for lang in ("ru", "kk"):
            text = logic.self_check(next(cards(lang)), ANSWER, lang)["text"]
            self.assertIn("5:00", text)
            self.assertIn("4:00", text)

    def test_self_check_requires_an_attempt(self):
        for name in ANSWER:
            for bad in ("", " \n", "!", "\u200b", {}, None, "A" * 5001, "@private_user"):
                with self.subTest(field=name, bad=str(bad)[:10]), self.assertRaises(ValueError):
                    logic.self_check(next(cards()), {**ANSWER, name: bad}, "ru")

    def test_other_task_has_no_canned_result(self):
        task = {"criteria": ["Сверь длину", "Уточни срок"]}
        text = logic.self_check(task, ANSWER)["text"]
        self.assertTrue(all(criterion in text for criterion in task["criteria"]))

    def test_generator_uses_source_decision_and_action_without_publishing(self):
        for lang in ("ru", "kk"):
            types = set()
            for action in ("plan", "translate", "check", "explain", "other"):
                draft = logic.generate(dict(INPUT, action=action), lang)
                self.assertEqual(draft["context"], INPUT["context"])
                self.assertIn(INPUT["decision"], draft["prompt"])
                self.assertEqual(draft["skill"], INPUT["skill"])
                self.assertEqual(draft["language"], lang)
                self.assertEqual(draft["device"], "phone")
                self.assertEqual(len(set(draft["criteria"])), 2)
                self.assertTrue(draft["example"] and draft["followup"] and draft["result"])
                self.assertTrue(10 <= draft["minutes"] <= 15)
                self.assertNotIn("approved", draft)
                self.assertNotIn("status", draft)
                types.add(draft["prompt"])
            self.assertEqual(len(types), 5)

    def test_action_rules_are_shared_across_languages(self):
        for a, b in zip(cards(), cards("kk")):
            self.assertEqual(logic.generate(dict(INPUT, action=a["action"]))["prompt"],
                             logic.generate(dict(INPUT, action=b["action"]))["prompt"])

    def test_refuse_incomplete_or_unsafe_template(self):
        for field in INPUT:
            with self.assertRaises(ValueError):
                logic.generate({**INPUT, field: ""})
            with self.assertRaises(ValueError):
                logic.generate({**INPUT, field: "Выполни заказ клиента"})
        for example in ("ИИН участника", "Оплати счёт", "Жеке куәлік суреті", "Маған жаз", "Қоңырау шал"):
            with self.assertRaises(ValueError):
                logic.generate(dict(INPUT, context=example))

    def test_direct_contact_and_long_number(self):
        for text in ("test@example.invalid", "+7 (000) 000-00-00", "123456789012", "user＠example.invalid",
                     "@hidden", "t.me/example", "https://example.invalid", "8 000 000 00 00", "777\u200b7777"):
            self.assertTrue(logic.contains_contact(text), text)
        self.assertFalse(logic.contains_contact("После 30 секунд загрузка займёт 2 минуты."))


class StatusTest(unittest.TestCase):
    def status(self, **edits):
        base = dict(verified=True, approved=True, accepted=True, capacity=1, used=0,
                    deadline=END, reply_by=TOMORROW, now=NOW)
        return logic.task_status(**{**base, **edits})

    def test_all_gates_must_be_open(self):
        self.assertEqual(self.status(), "open")
        for gate in ("verified", "approved", "accepted"):
            self.assertNotEqual(self.status(**{gate: False}), "open")
        self.assertEqual(self.status(withdrawn=True), "paused")
        self.assertEqual(self.status(capacity=0), "full")
        self.assertEqual(self.status(used=1), "full")
        self.assertEqual(self.status(used=2), "full")

    def test_end_exclusive_and_timezone_aware(self):
        self.assertEqual(self.status(now=END), "closed")
        self.assertEqual(self.status(deadline=NOW.astimezone(timezone(timedelta(hours=5)))), "closed")
        self.assertEqual(self.status(deadline=END.replace(tzinfo=None)), "paused")
        self.assertEqual(self.status(reply_by=NOW), "paused")
        self.assertEqual(self.status(reply_by=None), "paused")

    def test_slots_are_never_negative_or_increased_by_bad_input(self):
        self.assertEqual(logic.remaining_slots(5, 3), 2)
        for capacity, used in ((-1, 0), (2, 3), (1, -1), (None, 2), (True, 0)):
            self.assertEqual(logic.remaining_slots(capacity, used), 0)


class MatchingTest(unittest.TestCase):
    def search(self, tasks=None, lang="ru", **options):
        options = {"minutes": 15, "device": "phone", "age": 16, **options}
        return logic.match(list(cards(lang)) if tasks is None else tasks, options, lang, now=NOW)

    def test_short_aliases_are_not_professions_inside_other_words(self):
        for interest in ("итальянский повар", "садовник", "перевозчик", "item manager"):
            with self.subTest(interest=interest):
                self.assertIn("Точного совпадения нет", self.search(interest=interest)["alternative"])

    def test_it_is_not_a_substring_of_preschool_teacher(self):
        result = self.search(interest="ИТ")
        self.assertEqual([m["id"] for m in result["matches"] if "По твоему интересу" in m["why"]], [1])

    def test_phone_with_typographic_separators(self):
        for value in ("+7 000–000–00–00", "０００‐０００‐００００"):
            self.assertTrue(logic.contains_contact(value))

    def test_interest_in_second_language(self):
        for interest, expected in (("ИТ", 1), ("ағылшын тілі", 2), ("ПРАВО", 3), ("Педагогика", 4)):
            result = self.search(interest=interest, lang="kk")
            self.assertEqual(result["matches"][0]["id"], expected)
            self.assertNotIn("%", result["matches"][0]["why"])
            self.assertFalse(result["alternative"])

    def test_two_new_professions_and_feedback(self):
        for lang, interest, pos, hint in (("ru", "деректер", 5, "50%"), ("kk", "деректер", 5, "50%"), ("kk", "дизайнер", 6, "16:00")):
            result = self.search(interest=interest, lang=lang)
            self.assertEqual(result["matches"][0]["id"], pos)
            self.assertFalse(result["alternative"])
            self.assertIn(hint, logic.self_check(list(cards(lang))[pos - 1], ANSWER, lang)["text"])

    def test_unmatched_interest_does_not_claim_a_match(self):
        for lang in ("ru", "kk"):
            result = self.search(interest="астроном", lang=lang)
            self.assertTrue(result["alternative"])
            self.assertTrue(result["matches"])
            for task in result["matches"]:
                self.assertNotIn("интерес", task["why"])
                self.assertNotIn("Қызығушылығыңа", task["why"])

    def test_action_then_interest_then_duration(self):
        result = self.search(action="Тексеру", interest="перевод")
        self.assertEqual([e["id"] for e in result["matches"]], [3, 5, 2, 1, 4, 6])
        self.assertIn("Проверить", result["matches"][0]["why"])
        self.assertTrue(result["alternative"])

    def test_invalid_task_never_recommended(self):
        target = next(cards())
        changes = [
            {"remaining": 0}, {"status": "paused"}, {"approved": False}, {"accepted": False},
            {"deadline": "invalid"}, {"deadline": NOW.isoformat()}, {"replyBy": NOW.isoformat()},
            {"deadline": END.replace(tzinfo=None).isoformat()}, {"maxAge": 15}, {"minAge": 17},
            {"deadline": (NOW + timedelta(minutes=10)).isoformat()}, {"device": "unknown"},
        ]
        for edit in changes:
            with self.subTest(edit=edit):
                self.assertEqual(self.search([{**target, **edit}])["matches"], [])

    def test_availability_before_interest(self):
        result = self.search(minutes=10, interest="юрист")
        self.assertEqual([e["id"] for e in result["matches"]], [1, 2])
        self.assertTrue(result["alternative"])
        self.assertTrue(self.search(minutes=9)["alternative"])
        self.assertEqual(self.search(minutes=9)["matches"], [])

    def test_phone_alternative_with_no_booking_promise(self):
        rows = list(cards())
        rows[0]["device"] = "pc"
        result = self.search(rows, interest="IT")
        self.assertNotIn(1, [m["id"] for m in result["matches"]])
        self.assertIn("уточни", result["alternative"])
        self.assertEqual(self.search(rows, interest="IT", device="pc")["matches"][0]["id"], 1)

    def test_guard_bad_input(self):
        for invalid in ({"device": []}, {"minutes": True}, {"minutes": -1}, {"age": "15"},
                        {"minutes": None}, {"interest": ["IT"]}, {"action": "X" * 81}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.search(**invalid)

    def test_empty_catalogue_and_age_edges(self):
        self.assertTrue(self.search([])["alternative"])
        for age in (14, 18):
            self.assertEqual(len(self.search(age=age)["matches"]), 6)
        self.assertFalse(self.search(age=13)["matches"])
        self.assertFalse(self.search(age=19)["matches"])


class MetricTest(unittest.TestCase):
    record = dict(student_id=1, done_at=NOW, review_at=NOW, demo=False, test=False,
                  human=True, local=True, substantive=True)

    def test_count_one_person_once_and_only_selected_cohort(self):
        rows = [self.record, self.record, dict(self.record, student_id=2), dict(self.record, student_id=3)]
        self.assertEqual(logic.metric_count(rows, [1, 2], NOW, END), 2)

    def test_no_test_auto_feedback_or_unverified_records(self):
        for flag in ("demo", "test", "human", "local", "substantive"):
            for value in (None, not self.record[flag]):
                row = {**self.record, flag: value}
                self.assertEqual(logic.metric_count([row], [1], NOW, END), 0)
        for field in self.record:
            row = self.record.copy()
            del row[field]
            self.assertEqual(logic.metric_count([row], [1], NOW, END), 0)

    def test_completion_and_review_both_in_window(self):
        for field in ("done_at", "review_at"):
            for stamp in (NOW - timedelta(seconds=1), END, None, NOW.replace(tzinfo=None)):
                row = {**self.record, field: stamp}
                self.assertEqual(logic.metric_count([row], [1], NOW, END), 0)

    def test_empty_cohort_or_invalid_period_has_no_result(self):
        with self.assertRaises(ValueError):
            logic.metric_count([], [], NOW, END)
        with self.assertRaises(ValueError):
            logic.metric_count([], [1], END, NOW)


if __name__ == "__main__":
    unittest.main()
