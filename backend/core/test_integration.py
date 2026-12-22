"""HTTP integration tests on Django's isolated PostgreSQL test database."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import StringIO
from threading import Barrier
from urllib.parse import parse_qs, urlsplit

from django.core import mail
from django.core.cache import cache
from django.core.management import call_command, CommandError
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import get_random_string

from .models import Account, Assignment, Event, Organization, Report, Review, Task, Version, Work


def post(client, endpoint, **data):
    return client.post(f"/api/{endpoint}", data=data, content_type="application/json")


def state(client, lang="ru"):
    return client.get(f"/api/state?lang={lang}").json()


def terms(task_id, capacity=1):
    now = timezone.now()
    return dict(taskId=task_id, capacity=capacity, deadline=(now + timedelta(days=1)).isoformat(),
                replyBy=(now + timedelta(days=2)).isoformat())


def answer(task_id, **overrides):
    return dict(dict(taskId=task_id, solution="Порядок шагов", reason="Обоснование",
                     check="Сверил по схеме", key="request-1", baseNumber=0), **overrides)


def feedback(work_id, number=1, decision="done"):
    return dict(workId=work_id, number=number, decision=decision,
                strength="Тест поля 1", advice="Тест поля 2", next="Тест поля 3")


def change_url(obj):
    return reverse(f"admin:core_{obj._meta.model_name}_change", args=[obj.pk])


def decision(client, obj, **changes):
    url = change_url(obj)
    form = client.get(url).context["adminform"].form
    if "snapshot" in form.fields:
        changes["snapshot"] = form["snapshot"].value()
    return client.post(url, changes)


class ApiFixture:
    def setUp(self):
        super().setUp()
        cache.clear()
        self.password = get_random_string(20)

    def ok(self, client, endpoint, **data):
        response = post(client, endpoint, **data)
        self.assertEqual(response.status_code, 200, (endpoint, response.content[:200]))
        self.assertIn("no-store", response["Cache-Control"])
        return response.json()

    def register(self, name, role="student"):
        client = Client()
        self.ok(client, "register", email=f"{name}@example.invalid", password=self.password,
                role=role, name=name)
        return client


@override_settings(DEMO_MODE=False, EMAIL_HOST="", SECURE_SSL_REDIRECT=False)
class Authentication(ApiFixture, TestCase):
    def test_csrf_auth_and_input_validation(self):
        client = Client(enforce_csrf_checks=True)
        self.assertIsNone(state(client)["user"])
        self.assertEqual(post(client, "register").json()["code"], "csrf")
        response = client.post("/api/submit?lang=kk", {}, content_type="application/json",
                               HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
        self.assertEqual(response.status_code, 401)
        self.assertIn("кіріңіз", response.json()["error"])
        self.assertEqual(post(self.client, "register", role="admin").status_code, 400)
        self.assertEqual(post(self.client, "register", role="student",
                              password="123", email="user@example.invalid").json()["code"], "password")
        self.assertEqual(post(self.client, "demo", role="student").status_code, 404)
        self.assertEqual(self.client.get("/api/logout").status_code, 405)
        self.assertEqual(self.client.post("/api/login", "[", content_type="application/json").status_code, 400)
        self.assertFalse(Account.objects.exists())

    def test_email_login_logout_all_and_deletion(self):
        first = self.register("student")
        args = dict(email="STUDENT@example.invalid", password=self.password)
        self.assertEqual(post(self.client, "register", role="mentor", name="mentor", **args).status_code, 409)
        self.assertEqual(post(self.client, "login", email=args["email"], password="incorrect").status_code, 401)
        self.assertEqual(self.ok(self.client, "login", **args)["user"]["role"], "student")
        self.assertEqual(post(first, "reset", email=args["email"]).status_code, 503)
        self.assertIsNone(self.ok(first, "logout-all")["user"])
        self.assertIsNone(state(self.client)["user"])
        self.ok(first, "login", **args)
        self.assertEqual(post(first, "delete-account", password="wrong").status_code, 403)
        self.assertIsNone(self.ok(first, "delete-account", password=self.password)["user"])
        self.assertFalse(Account.objects.exists())

    @override_settings(EMAIL_HOST="smtp.example.invalid", DEFAULT_FROM_EMAIL="sender@example.invalid",
                       SITE_URL="https://example.invalid", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_password_recovery_local_mailbox_and_single_use(self):
        original = self.register("student")
        email = "student@example.invalid"
        self.ok(self.client, "reset", email="absent@example.invalid")
        self.assertEqual(len(mail.outbox), 0)
        self.ok(self.client, "reset", email=email)
        self.assertEqual(len(mail.outbox), 1)
        params = parse_qs(urlsplit(mail.outbox[0].body.splitlines()[-1]).query)
        new = get_random_string(20)
        data = dict(uid=params["uid"][0], token=params["token"][0], password=new)
        self.ok(self.client, "reset-confirm", **data)
        self.assertIsNone(state(original)["user"])
        self.assertEqual(post(self.client, "reset-confirm", **data).json()["code"], "token")
        self.assertEqual(post(self.client, "login", email=email, password=self.password).status_code, 401)
        self.assertEqual(self.ok(self.client, "login", email=email, password=new)["user"]["email"], email)


class PilotFixture(ApiFixture):
    def setUp(self):
        super().setUp()
        self.admin = Account.objects.create_superuser("staff@example.invalid", self.password)
        self.assertTrue(self.client.login(email=self.admin.email, password=self.password))
        self.owner = self.register("editor", "mentor")
        self.student = self.register("student")
        self.application = dict(name="Тест заявки", basis="Тест формы", individual=True, place="Елтоқ")
        self.ok(self.owner, "org", **self.application)
        self.org = Organization.objects.get()
        self.content = dict(orgId=self.org.pk, language="ru", title="Тест задания",
                            profession="Педагог", skill="Планирование", action="спланировать",
                            context="Занятие", prompt="Опишите шаги", criteria=["Порядок", "Проверка"],
                            example="Первый шаг", followup="Что изменится?", result="План",
                            device="phone", minutes=10)
        self.ok(self.owner, "task", **self.content)
        self.task = Task.objects.get()

    def moderate(self, obj, **values):
        response = decision(self.client, obj, reason="Основание в изолированном тесте", **values)
        self.assertEqual(response.status_code, 302)
        obj.refresh_from_db()

    def publish(self):
        self.moderate(self.org, status="verified")
        self.moderate(self.task, approved="on")
        self.ok(self.owner, "accept", **terms(self.task.pk))
        self.assertEqual(state(self.student)["tasks"][0]["status"], "open")

    def send(self):
        return self.ok(self.student, "submit", **answer(self.task.pk))["works"][0]["id"]


@override_settings(DEMO_MODE=False, SECURE_SSL_REDIRECT=False)
class Pilot(PilotFixture, TestCase):
    def test_verification_content_consent_and_suspension(self):
        self.assertFalse(state(self.student)["tasks"])
        self.assertEqual(post(self.owner, "accept", **terms(self.task.pk)).status_code, 403)
        self.assertEqual(post(self.student, "submit", **answer(self.task.pk)).status_code, 404)
        self.assertFalse(Work.objects.exists())
        self.moderate(self.org, status="clarify")
        self.assertEqual(state(self.owner)["orgs"][0]["status"], "clarify")
        self.ok(self.owner, "org", **dict(self.application, basis="Повторный тест"))
        self.assertEqual(Organization.objects.get().status, "pending")
        self.moderate(self.org, status="verified")
        self.assertFalse(state(self.student)["tasks"])
        self.ok(self.owner, "accept", **terms(self.task.pk))
        self.assertFalse(state(self.student)["tasks"])
        self.moderate(self.task, approved="on")
        self.assertEqual(state(self.student)["tasks"][0]["status"], "open")
        self.assertNotIn("reason", state(self.student)["tasks"][0])
        self.assertTrue(state(self.owner)["tasks"][0]["reason"])
        work = self.send()
        self.assertEqual(state(self.owner)["tasks"][0]["used"], 1)
        self.moderate(self.org, status="suspended")
        self.assertFalse(state(self.owner)["works"])
        self.assertTrue(state(self.student)["works"][0]["delayed"])
        self.assertEqual(post(self.owner, "review", **feedback(work)).status_code, 403)
        self.assertEqual(Event.objects.filter(actor=self.admin, action="moderated").count(), 4)

    def test_admin_permissions_basis_and_stale_form(self):
        self.assertEqual(self.owner.get(change_url(self.org)).status_code, 302)
        self.assertEqual(self.client.post(change_url(self.org), {"reason": "", "status": "verified"}).status_code, 200)
        self.assertEqual(Organization.objects.get().status, "pending")
        staff_owner = self.org.owner
        staff_owner.is_superuser = staff_owner.is_staff = True
        staff_owner.save()
        self.assertEqual(self.owner.post(change_url(self.org), {"reason": "Тест формы",
                                                                "status": "verified"}).status_code, 403)
        self.assertEqual(self.owner.post(change_url(self.task), {"approved": "on"}).status_code, 403)
        self.moderate(self.org, status="verified")
        url = change_url(self.task)
        page = self.client.get(url)
        self.assertContains(page, 'name="snapshot"')
        previous = page.context["adminform"].form
        self.ok(self.owner, "task", **dict(self.content, id=self.task.pk, prompt="Новое условие"))
        stale = {"reason": "Старое основание", "approved": "on", "snapshot": previous["snapshot"].value()}
        response = self.client.post(url, stale)
        self.assertIn(response.status_code, (200, 403))
        self.assertFalse(Task.objects.get().approved)
        self.moderate(self.task, approved="on")
        self.ok(self.owner, "accept", **terms(self.task.pk))
        self.ok(self.owner, "task", **dict(self.content, id=self.task.pk, minutes=20))
        self.assertFalse(Task.objects.get().approved)
        self.assertIsNone(Assignment.objects.get().accepted)

    def test_incomplete_or_private_answers_do_not_take_a_place(self):
        self.publish()
        for value in ("...", "\u200b", "+7 000–000–00–00", "ЖСН: мысал"):
            response = post(self.student, "submit", **answer(self.task.pk, solution=value))
            self.assertEqual(response.status_code, 400)
        self.assertFalse(Version.objects.exists())
        self.assertEqual(state(self.owner)["tasks"][0]["remaining"], 1)

    def test_revision_requires_current_base_even_for_drafts(self):
        self.publish()
        work = self.send()
        self.ok(self.owner, "start-review", workId=work)
        self.ok(self.owner, "review", **feedback(work, decision="revise"))
        revision = answer(self.task.pk, key="request-2", baseNumber=1)
        self.ok(self.student, "draft", **revision)
        del revision["baseNumber"]
        for op in ("draft", "submit"):
            response = post(self.student, op, **dict(revision, solution="Старая вкладка"))
            self.assertEqual(response.status_code, 409)
        saved = Work.objects.get(pk=work)
        self.assertEqual(saved.draft["solution"], revision["solution"])
        self.assertEqual(saved.versions.count(), 1)

    def test_delivery_review_revision_repeat_login_and_removal(self):
        self.publish()
        task = self.task.pk
        other = self.register("outsider", "mentor")
        different = self.register("another")
        self.assertEqual(post(self.student, "task", **self.content).status_code, 403)
        self.assertEqual(post(other, "task", **self.content).status_code, 403)
        self.assertEqual(post(other, "withdraw", taskId=task).status_code, 403)
        self.assertEqual(post(self.student, "draft", **answer(task, solution="person@example.invalid")).json()["code"],
                         "unsafe")
        self.ok(self.student, "draft", **answer(task))
        self.assertFalse(state(self.owner)["works"])
        self.assertEqual(state(self.owner)["tasks"][0]["remaining"], 1)
        self.assertEqual(post(self.owner, "task", id=task, **self.content).status_code, 409)
        work = self.send()
        self.assertEqual(work, self.send())
        self.assertEqual(post(self.student, "submit", **answer(task, solution="Другое")).status_code, 409)
        self.assertEqual(Version.objects.count(), 1)
        self.assertEqual(Event.objects.get(action="delivered").detail["recipient"], self.org.owner_id)
        self.assertEqual(state(self.owner)["works"][0]["id"], work)
        self.assertNotIn("student@example.invalid", str(state(self.owner)))
        self.assertFalse(state(other)["works"])
        self.assertFalse(state(different)["works"])
        self.assertEqual(post(other, "start-review", workId=work).status_code, 403)
        self.assertEqual(post(different, "review", **feedback(work)).status_code, 403)
        self.assertEqual(post(self.owner, "review", **dict(feedback(work), advice="ОК")).status_code, 400)
        self.ok(self.owner, "start-review", workId=work)
        self.assertEqual(state(self.student)["works"][0]["status"], "reviewing")
        self.ok(self.owner, "review", **feedback(work, decision="revise"))
        self.assertFalse(Event.objects.filter(action="completed").exists())
        revision = answer(task, solution="Новая версия", key="request-2", baseNumber=1)
        self.assertEqual(post(self.student, "submit", **dict(revision, baseNumber=0)).status_code, 409)
        self.ok(self.student, "submit", **revision)
        self.assertEqual(post(self.owner, "review", **feedback(work)).status_code, 409)
        self.ok(self.owner, "review", **feedback(work, 2))
        self.assertEqual(post(self.owner, "review", **feedback(work, 2)).status_code, 409)
        self.ok(self.student, "logout")
        self.assertFalse(state(self.student)["works"])
        self.ok(self.student, "login", email="student@example.invalid", password=self.password)
        restored = state(self.student, "kk")["works"]
        self.assertEqual(len(restored), 1)
        self.assertEqual(restored[0]["status"], "done")
        self.assertEqual([v["review"]["decision"] for v in restored[0]["versions"]], ["revise", "done"])
        self.assertEqual(restored[0]["versions"][-1]["solution"], revision["solution"])
        self.assertEqual(Event.objects.filter(action="feedback").count(), 2)
        self.assertEqual(Event.objects.filter(action="completed").count(), 1)
        self.ok(self.student, "report", taskId=task, message="Тест жалобы")
        self.assertEqual(decision(self.client, Report.objects.get(), resolved="on").status_code, 302)
        self.assertTrue(Report.objects.get().resolved)
        self.ok(self.student, "delete-account", password=self.password)
        self.assertFalse(Work.objects.exists() or Review.objects.exists() or Version.objects.exists())

    def test_withdraw_reassign_and_delay(self):
        self.publish()
        work = self.send()
        task = self.task.pk
        self.ok(self.owner, "start-review", workId=work)
        self.ok(self.owner, "withdraw", taskId=task)
        self.assertTrue(state(self.student)["works"][0]["delayed"])
        self.assertFalse(state(self.owner)["works"])
        self.assertEqual(post(self.owner, "review", **feedback(work)).status_code, 403)
        other = self.register("replacement", "mentor")
        mentor = state(other)["user"]["id"]
        self.assertEqual(post(self.owner, "reassign", taskId=task, mentorId=mentor).status_code, 403)
        self.ok(other, "org", **self.application)
        self.moderate(Organization.objects.get(owner_id=mentor), status="verified")
        self.ok(self.owner, "reassign", taskId=task, mentorId=mentor)
        self.assertEqual(post(self.owner, "accept", **terms(task)).status_code, 403)
        self.assertFalse(state(other)["works"])
        self.assertEqual(state(other)["tasks"][0]["used"], 1)
        self.assertNotIn("reason", state(other)["tasks"][0])
        self.ok(other, "accept", **terms(task))
        self.assertIn("новый наставник", state(self.student)["works"][0]["notice"])
        self.assertEqual(state(other)["works"][0]["status"], "submitted")
        self.assertFalse(state(self.owner)["works"])
        self.assertEqual(post(self.owner, "review", **feedback(work)).status_code, 403)
        Work.objects.update(reply_by=timezone.now() - timedelta(minutes=1))
        self.assertTrue(state(self.student)["works"][0]["delayed"])
        self.ok(other, "review", **feedback(work))
        self.assertFalse(state(self.student)["works"][0]["delayed"])

    def test_deadline_and_last_slot_keep_drafts(self):
        self.publish()
        second = self.register("second")
        self.ok(self.student, "draft", **answer(self.task.pk))
        self.send()
        self.assertEqual(post(second, "submit", **answer(self.task.pk)).json()["code"], "full")
        self.assertEqual(state(second)["works"][0]["draft"]["reason"], "Обоснование")
        now = timezone.now()
        Assignment.objects.update(accepted=now - timedelta(hours=2), deadline=now - timedelta(hours=1), capacity=2)
        self.assertEqual(post(second, "submit", **answer(self.task.pk)).json()["code"], "closed")
        self.assertEqual(state(second)["works"][0]["status"], "draft")
        self.assertEqual(Version.objects.count(), 1)


    def test_account_deletion_with_multiple_applications_retains_feedback(self):
        self.publish()
        work = self.send()
        self.ok(self.owner, "review", **feedback(work))
        self.ok(self.owner, "org", **dict(self.application, name="Другая заявка"))
        self.ok(self.owner, "delete-account", password=self.password)
        self.assertIsNone(state(self.owner)["user"])
        self.assertFalse(Account.objects.get(pk=self.org.owner_id).is_active)
        self.assertEqual(Organization.objects.filter(status="suspended", basis="").count(), 2)
        self.assertIsNone(Assignment.objects.get().accepted)
        self.assertEqual(state(self.student)["works"][0]["versions"][0]["review"]["decision"], "done")


@override_settings(DEMO_MODE=False, SECURE_SSL_REDIRECT=False)
class Concurrency(PilotFixture, TransactionTestCase):
    def test_two_simultaneous_requests_for_last_slot(self):
        self.publish()
        clients = [self.student, self.register("second")]
        gate = Barrier(2, timeout=10)

        def submit(client):
            try:
                gate.wait()
                return post(client, "submit", **answer(self.task.pk)).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(submit, clients), [200, 409])
        self.assertEqual(Work.objects.filter(status="draft", draft__isnull=False).count(), 1)
        self.assertEqual(Work.objects.filter(status="submitted").count(), 1)
        self.assertEqual(Version.objects.count(), 1)
        self.assertEqual(Event.objects.filter(action="delivered").count(), 1)


@override_settings(DEMO_MODE=True, SECURE_SSL_REDIRECT=False)
class Simulation(ApiFixture, TestCase):
    def test_demo_session_does_not_survive_switch_to_pilot(self):
        self.ok(self.client, "demo", role="student")
        with self.settings(DEMO_MODE=False):
            self.assertIsNone(state(self.client)["user"])
            self.assertEqual(post(self.client, "submit").status_code, 401)

    def test_private_rooms_private_drafts_and_no_real_partner(self):
        for _ in range(2):
            call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Organization.objects.get().status, "simulation")
        self.assertFalse(Organization.objects.filter(status="verified").exists())
        student = self.ok(self.client, "demo", role="student")
        mentor, outsider = Client(), Client()
        self.ok(mentor, "demo", role="mentor", room=student["user"]["room"])
        self.ok(outsider, "demo", role="mentor")
        task = next(t for t in student["tasks"] if t["slug"] == "bell")
        self.assertTrue(task["demo"])
        work = self.ok(self.client, "submit", **answer(task["id"]))["works"][0]["id"]
        self.assertFalse(state(outsider)["works"])
        self.assertEqual(post(outsider, "review", **feedback(work)).status_code, 403)
        self.assertEqual(state(mentor)["works"][0]["id"], work)
        self.assertEqual(post(mentor, "org").status_code, 403)
        self.ok(mentor, "review", **feedback(work))
        self.assertEqual(state(self.client)["works"][0]["status"], "done")
        self.assertTrue(Event.objects.get(action="delivered").detail["demo"])
        self.assertTrue(all(Account.objects.values_list("is_test", flat=True)))


@override_settings(DEMO_MODE=False, SECURE_SSL_REDIRECT=False)
class PilotCommands(PilotFixture, TestCase):
    def setUp(self):
        super().setUp()
        self.publish()
        self.work = self.send()
        self.ok(self.owner, "review", **feedback(self.work))
        self.review = Review.objects.get()
        self.student_id = self.review.version.work.student_id

    def metric(self, **overrides):
        now = timezone.now()
        options = dict(students=[self.student_id], start=(now - timedelta(days=1)).isoformat(),
                       end=(now + timedelta(days=1)).isoformat())
        output = StringIO()
        call_command("pilot_metric", stdout=output, **dict(options, **overrides))
        return output.getvalue()

    def test_eligible_group_manual_check_and_exclusive_end(self):
        self.assertIn("0 из 1", self.metric())
        self.assertEqual(decision(self.client, self.review, substantive="on").status_code, 302)
        self.assertTrue(Event.objects.get(action="review_checked", actor=self.admin).detail["substantive"])
        self.assertIn("1 из 1", self.metric(students=[self.student_id, self.student_id]))
        self.assertIn("0 из 1", self.metric(end=self.review.version.work.done.isoformat()))
        self.assertIn("0 из 1", self.metric(start="2000-01-01", end="2000-01-02"))
        for params in (dict(students=[self.admin.pk]), dict(students=[-1]), dict(start="invalid"),
                       dict(start="2026-01-02", end="2026-01-01"), dict(start="2026-12-01T10:00:00")):
            with self.assertRaises(CommandError):
                self.metric(**params)
        Account.objects.filter(pk=self.review.mentor_id).update(is_test=True)
        self.assertIn("0 из 1", self.metric())
        Account.objects.filter(pk=self.student_id).update(is_test=True)
        with self.assertRaises(CommandError):
            self.metric()

    def test_reject_demo_mode_and_mixed_databases(self):
        with self.settings(DEMO_MODE=True), self.assertRaises(CommandError):
            self.metric()
        Organization.objects.update(demo=True)
        with self.assertRaises(CommandError):
            self.metric()

    @override_settings(RETENTION_DAYS=15)
    def test_expiry_preview_then_apply_in_disposable_test_database(self):
        Work.objects.filter(pk=self.work).update(updated=timezone.now() - timedelta(days=16))
        other = self.register("other")
        self.ok(other, "draft", **answer(self.task.pk))
        output = StringIO()
        call_command("purge_expired", stdout=output)
        self.assertIn("работ: 1", output.getvalue())
        self.assertEqual(Work.objects.count(), 2)
        self.assertTrue(Review.objects.exists())
        call_command("purge_expired", "--apply", stdout=output)
        self.assertEqual(Work.objects.get().status, "draft")
        self.assertFalse(Version.objects.exists() or Review.objects.exists())
        self.assertTrue(Account.objects.filter(pk=self.student_id).exists())
