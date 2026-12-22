"""Synthetic operational counts. No metric of real pilot success is computed."""
from datetime import timedelta

from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .insights import organization_insights
from .models import Account, Organization, Task, Version, Work
from .test_integration import PilotFixture, answer, feedback, state, terms


@override_settings(DEMO_MODE=False, SECURE_SSL_REDIRECT=False)
class OrganizationInsights(PilotFixture, TestCase):
    def totals(self):
        return state(self.owner)["orgs"][0]["insights"]

    def test_delivery_review_revision_and_deletion(self):
        self.assertNotIn("insights", state(self.owner)["orgs"][0])
        self.publish()
        self.ok(self.student, "draft", **answer(self.task.pk))
        empty = dict(participants=0, submitted=0, completed=0, reviews=0,
                     revised=0, oldestWaitMinutes=None)
        self.assertEqual(self.totals(), empty)
        work = self.send()
        self.assertEqual(self.send(), work)
        Version.objects.filter(work_id=work).update(created=timezone.now() - timedelta(minutes=92))
        self.ok(self.owner, "start-review", workId=work)
        self.assertEqual(self.totals(), dict(empty, participants=1, submitted=1, oldestWaitMinutes=92))
        self.ok(self.owner, "review", **feedback(work, decision="revise"))
        Work.objects.filter(pk=work).update(reply_by=timezone.now() - timedelta(minutes=1))
        self.assertFalse(state(self.student)["works"][0]["delayed"])
        self.assertIsNone(self.totals()["oldestWaitMinutes"])
        self.ok(self.student, "submit", **answer(self.task.pk, key="revision", baseNumber=1))
        self.assertEqual(self.totals(), dict(empty, participants=1, submitted=1,
                                             reviews=1, revised=1, oldestWaitMinutes=0))
        self.ok(self.owner, "start-review", workId=work)
        self.ok(self.owner, "review", **feedback(work, number=2))
        self.assertEqual(self.totals(), dict(empty, participants=1, submitted=1,
                                             completed=1, reviews=2, revised=1))
        self.ok(self.student, "delete-account", password=self.password)
        self.assertEqual(self.totals(), empty)

    def test_owner_scope_with_external_reviewer_and_two_tasks(self):
        self.publish()
        self.send()
        other = self.register("external", "mentor")
        self.ok(other, "org", **self.application)
        other_org = Organization.objects.exclude(pk=self.org.pk).get()
        self.moderate(other_org, status="verified")
        self.ok(self.owner, "task", **dict(self.content, title="Другое задание", mentorId=other_org.owner_id))
        second = Task.objects.exclude(pk=self.task.pk).get()
        self.moderate(second, approved="on")
        self.ok(other, "accept", **terms(second.pk))
        self.ok(self.student, "submit", **answer(second.pk, solution="Отдельный учебный ответ"))
        self.assertNotIn("Отдельный учебный ответ", str(state(self.owner)))
        self.assertEqual(self.totals()["participants"], 1)
        self.assertEqual(self.totals()["submitted"], 2)
        self.assertEqual(state(other)["orgs"][0]["insights"]["submitted"], 0)
        self.assertEqual(len(state(other)["works"]), 1)
        self.assertNotIn("insights", str(state(self.student)))
        self.assertNotIn("insights", str(state(Client())))
        self.moderate(self.org, status="suspended")
        self.assertNotIn("insights", state(self.owner)["orgs"][0])

    def test_mode_and_owner_rechecked_in_a_single_query(self):
        self.publish()
        self.send()
        owner = self.org.owner
        demo_org = Organization.objects.create(name="Учебный стенд", owner=owner, place=self.org.place,
                                               status="verified", reason="Условный пример", demo=True)
        visitor = Account.objects.create_user("another@example.invalid", role="mentor")
        with self.assertNumQueries(1):
            result = organization_insights(owner, [demo_org, self.org])
        self.assertEqual(list(result), [self.org.pk])
        self.assertEqual(organization_insights(visitor, [self.org]), {})
        with self.settings(DEMO_MODE=True):
            self.assertEqual(organization_insights(owner, [demo_org, self.org]), {})
        # A synthetic delivery erroneously marked as a pilot must not enter totals.
        Account.objects.filter(role="student").update(is_test=True)
        self.assertEqual(self.totals()["submitted"], 0)
