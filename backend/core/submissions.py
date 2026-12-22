"""Writes touching a task always lock that task before counting or changing works."""
from django.conf import settings
from django.utils import timezone

from .inputs import Problem
from .models import Organization, Report, Review, Task, Version, Work, audit
from .serializers import active, catalog, room_of, serialize_task, tr


def lock_task(form, pk):
    # Excludes any concurrent edit to the approval, assignment or organizer decision.
    row = (Task.objects.select_related("assignment", "org")
           .select_for_update().filter(pk=pk, org__demo=settings.DEMO_MODE, assignment__isnull=False).first())
    if not row:
        form.missing()
    # Also exclude suspension of an outside mentor's verification mid-delivery.
    if row.assignment.mentor_id != row.org.owner_id:
        list(Organization.objects.select_for_update().filter(
            owner=row.assignment.mentor_id, status="verified", place=row.org.place, demo=settings.DEMO_MODE))
    return catalog(form.user).get(pk=pk)


def save(form, submit=False):
    student = form.role("student")
    task = lock_task(form, form.number("taskId"))
    card = serialize_task(task, student, form.lang)
    work = Work.objects.select_for_update().filter(student=student, task=task).first()
    key = form.field("key", 128, safe=False) if submit else ""
    answer = form.answer(draft=not submit)
    if submit and work:
        original = work.versions.filter(key=key).first()
        if original:
            if any(getattr(original, "verification" if k == "check" else k) != v for k, v in answer.items()):
                form.error("conflict", "Ключ уже использован.", "Кілт қолданылған.", 409)
            return
    if work and work.status not in ("draft", "revise"):
        form.error("sent", "Работа уже передана. Обновите страницу.", "Жұмыс жіберілді. Бетті жаңартыңыз.", 409)
    if not work and card["status"] in ("draft", "pending", "paused"):
        form.missing()
    if not work:
        work = Work.objects.create(student=student, task=task)
    attempts = work.versions.count()
    # Legacy clients may omit the base only before the first delivery.
    base = form.number("baseNumber", low=0) if "baseNumber" in form.data else 0
    if base != attempts:
        form.error("changed", "Версия изменилась. Обновите страницу.", "Нұсқа өзгерді. Бетті жаңартыңыз.", 409)
    work.draft = answer
    work.save(update_fields=("draft", "updated"))
    if not submit:
        return
    # A rejected submission keeps the saved draft, so return an error without rollback.
    # Revisions retain their existing place and do not compete for new slots.
    if not active(task) or (not attempts and card["status"] != "open"):
        full = card["status"] == "full"
        text = (tr(form.lang, "Места закончились. Черновик сохранён.", "Орын қалмады. Нобай сақталды.")
                if full else tr(form.lang, "Приём закрыт. Черновик сохранён.", "Қабылдау жабық. Нобай сақталды."))
        return Problem("full" if full else "closed", text, 409)
    if task.org.seed:
        room = room_of(student)
        if not room:
            form.denied()
        if room.expired:
            return Problem("expired", tr(form.lang,
                "Код пары истёк. Черновик сохранён. Выйди и снова войди с паролем.",
                "Жұп кодының мерзімі өтті. Нобай сақталды. Шығып, құпиясөзбен қайта кір."), 409)
    version = Version.objects.create(work=work, number=attempts + 1, key=key, solution=answer["solution"], reason=answer["reason"], verification=answer["check"])
    work.status = "submitted"
    work.draft = None
    work.delivered = work.delivered or timezone.now()
    work.reply_by = min(task.assignment.reply_by, room.expires_at) if task.org.seed else task.assignment.reply_by
    work.save()
    audit(student, "redelivered" if attempts else "delivered", work,
          version=version.number, recipient=card["mentorId"], demo=task.org.demo)


def review(form, start=False):
    mentor = form.role("mentor")
    pk = form.number("workId")
    task_id = Work.objects.filter(pk=pk, delivered__isnull=False).values_list("task_id", flat=True).first()
    if not task_id:
        form.missing()
    task = lock_task(form, task_id)
    work = Work.objects.select_for_update().filter(pk=pk, task=task).first()
    if not work or not active(task):
        form.denied()
    if task.org.seed:
        room = room_of(mentor)
        if not mentor.sandbox or not room or room.student_id != work.student_id:
            form.denied()
    elif mentor.pk != task.assignment.mentor_id or mentor.sandbox:
        form.denied()
    if work.status not in ("submitted", "reviewing"):
        form.error("changed", "Эта версия уже проверена.", "Бұл нұсқа тексерілді.", 409)
    if start:
        if work.status == "submitted":
            work.status = "reviewing"
            work.save()
            audit(mentor, "reviewing", work)
        return
    version = work.versions.last()
    if form.number("number") != version.number:
        form.error("changed", "Откройте последнюю версию.", "Соңғы нұсқаны ашыңыз.", 409)
    fields = {k: form.field(k, 1200, 5) for k in ("strength", "advice", "next")}
    decision = form.choice("decision", ("revise", "done"))
    Review.objects.create(version=version, mentor=mentor, decision=decision, **fields)
    audit(mentor, "feedback", work, version=version.number, decision=decision)
    work.status = decision
    if decision == "done":
        work.done = timezone.now()
        audit(mentor, "completed", work)
    work.save()


def report(form):
    user = form.role(None)
    task = lock_task(form, form.number("taskId"))
    if serialize_task(task, user, form.lang)["status"] != "open" and not task.works.filter(student=user).exists():
        form.missing()
    record = Report.objects.create(task=task, author=user, message=form.field("message", 1000, 3))
    audit(user, "reported", record)
