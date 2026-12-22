from datetime import datetime, timedelta

from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .models import Room, Work
from .test_integration import ApiFixture, answer, feedback, post, state


@override_settings(DEMO_MODE=True, SECURE_SSL_REDIRECT=False)
class RoomLifetime(ApiFixture, TestCase):
    def expire(self):
        Room.objects.update(created=timezone.now() - timedelta(days=1))

    def test_expired_pair_rejects_reentry_and_existing_sessions(self):
        code = self.ok(self.client, "demo", role="student")["user"]["room"]
        mentor = Client()
        self.ok(mentor, "demo", role="mentor", room=code)
        self.expire()
        for role, browser in (("student", self.client), ("mentor", mentor)):
            with self.subTest(role=role):
                self.assertIsNone(state(browser)["user"])
                self.assertEqual(post(Client(), "demo", role=role, room=code).status_code, 400)
        self.assertNotEqual(self.ok(self.client, "demo", role="student")["user"]["room"], code)

    def test_registered_learner_retains_account_but_old_mentor_loses_access(self):
        learner = self.register("learner")
        code = state(learner)["user"]["room"]
        mentor = Client()
        self.ok(mentor, "demo", role="mentor", room=code)
        self.expire()
        self.assertEqual(state(learner)["user"]["room"], "")
        self.ok(learner, "logout")
        data = self.ok(learner, "login", email="learner@example.invalid", password=self.password)
        self.assertTrue(data["user"]["room"])
        self.assertNotEqual(data["user"]["room"], code)
        self.assertIsNone(state(mentor)["user"])
        self.assertEqual(post(Client(), "demo", role="mentor", room=code).status_code, 400)
        self.ok(Client(), "demo", role="mentor", room=data["user"]["room"])

    def test_pair_deadlines_limit_first_attempt_but_allow_a_late_revision(self):
        call_command("seed_demo", verbosity=0)
        data = self.ok(self.client, "demo", role="student")
        room = Room.objects.get(code=data["user"]["room"])
        mentor = Client()
        self.ok(mentor, "demo", role="mentor", room=room.code)
        card, second = data["tasks"][:2]
        self.assertEqual(card["deadline"], (room.created + timedelta(hours=20)).isoformat())
        self.assertEqual(card["replyBy"], (room.created + timedelta(hours=24)).isoformat())
        self.ok(self.client, "submit", **answer(card["id"]))
        work = Work.objects.get()
        self.assertEqual(work.reply_by, room.created + timedelta(hours=24))
        Room.objects.filter(pk=room.pk).update(created=timezone.now() - timedelta(hours=21))
        refused = post(self.client, "submit", **answer(second["id"]))
        self.assertEqual(refused.status_code, 409)
        self.assertEqual(refused.json()["code"], "closed")
        self.ok(mentor, "start-review", workId=work.pk)
        self.ok(mentor, "review", **feedback(work.pk, decision="revise"))
        self.ok(self.client, "submit", **answer(card["id"], baseNumber=1, key="request-2"))
        self.assertEqual(work.versions.count(), 2)

    def test_existing_delivery_never_promises_a_reply_after_pair_expiry(self):
        call_command("seed_demo", verbosity=0)
        data = self.ok(self.client, "demo", role="student")
        mentor = Client()
        self.ok(mentor, "demo", role="mentor", room=data["user"]["room"])
        self.ok(self.client, "submit", **answer(data["tasks"][0]["id"]))
        room = Room.objects.get(code=data["user"]["room"])
        # Before the pair limit, Work stored the assignment's full reply date.
        Work.objects.update(reply_by=room.created + timedelta(days=15))
        for viewer in (self.client, mentor):
            deadline = datetime.fromisoformat(state(viewer)["works"][0]["replyBy"])
            self.assertLessEqual(deadline, room.expires_at)
            self.assertLess(room.expires_at - deadline, timedelta(milliseconds=1))
        self.assertEqual(Work.objects.get().reply_by, room.created + timedelta(days=15))
