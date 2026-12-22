"""Publishing is derived from verification, moderation and a current consent."""
from django.conf import settings
from django.utils import timezone

from .models import Account, Assignment, Organization, Place, Task, audit
from .submissions import lock_task


def apply(form):
    place = form.field("place", 100)
    if place.casefold() != "елтоқ":
        form.error("place", "Пилот пока доступен только в Елтоқ.", "Сынақ әзірше Елтоқта ғана қолжетімді.")
    location, _ = Place.objects.get_or_create(name="Елтоқ")
    individual = form.data.get("individual", False)
    if type(individual) is not bool:
        form.invalid()
    fields = dict(owner=form.user, name=form.field("name", 120, 2), place=location, demo=settings.DEMO_MODE)
    org = Organization.objects.select_for_update().filter(**fields).first()
    if org and org.status != "clarify":
        form.error("duplicate", "Эта заявка уже есть.", "Бұл өтінім бұрын берілген.", 409)
    org = org or Organization(**fields)
    org.basis = form.field("basis", 500, 3)
    org.individual = individual
    org.status = "pending"
    org.save()
    audit(form.user, "applied", org)


def mentor_for(form, org):
    pk = form.number("mentorId") if form.data.get("mentorId") is not None else form.user.pk
    if pk == form.user.pk:
        return form.user
    if org.status != "verified":
        form.denied()
    mentor = Account.objects.filter(
        pk=pk, role="mentor", sandbox=False, is_active=True, orgs__demo=settings.DEMO_MODE,
        orgs__status="verified", orgs__place=org.place,
    ).first()
    if not mentor:
        form.error("mentor", "Выберите проверенного местного наставника.",
                   "Тексеруден өткен жергілікті тәлімгерді таңдаңыз.", 403)
    return mentor


def task_content(form):
    limits = {"title": 160, "profession": 120, "skill": 120, "action": 80, "context": 1200,
              "prompt": 3000, "example": 600, "followup": 600, "result": 600}
    content = {k: form.field(k, limit) for k, limit in limits.items()}
    criteria = form.data.get("criteria")
    if not isinstance(criteria, list) or len(criteria) != 2:
        form.invalid()
    content["criteria"] = [form.clean(item, 400) for item in criteria]
    return content


def save_task(form):
    org_id = form.number("orgId")
    task = lock_task(form, form.number("id")) if form.data.get("id") is not None else None
    org = Organization.objects.filter(pk=org_id, demo=settings.DEMO_MODE, owner=form.user, seed=False).first()
    if not org or (task and task.org_id != org.pk):
        form.denied()
    if task and task.works.exists():
        form.error("locked", "Работа начата. Создайте отдельную пробу.", "Жұмыс басталды. Жаңа сынақ құрыңыз.", 409)
    mentor = mentor_for(form, org)
    task = task or Task(org=org)
    task.language = form.choice("language", ("ru", "kk"))
    task.content = {task.language: task_content(form)}
    task.device = form.choice("device", ("phone", "pc"))
    task.minutes = form.number("minutes", high=120)
    task.approved = False
    task.reason = ""
    task.save()
    # Changing even one condition invalidates both moderation and consent.
    Assignment.objects.update_or_create(task=task, defaults={
        "mentor": mentor, "accepted": None, "withdrawn": None, "deadline": None, "reply_by": None,
        "capacity": 0, "reassigned": False,
    })
    audit(form.user, "drafted", task, assigned=mentor.pk)


def update_assignment(form, endpoint):
    task = lock_task(form, form.number("taskId"))
    a = task.assignment
    if task.org.seed:
        form.denied()
    if endpoint == "reassign":
        if form.user.pk != task.org.owner_id:
            form.denied()
        target = mentor_for(form, task.org)
        if task.org.status != "verified" or target == a.mentor:
            form.error("reassign", "Для проверенной организации выберите другого наставника.",
                       "Тексерілген ұйымға басқа тәлімгерді таңдаңыз.", 409)
        audit(form.user, "reassigned", task, previous=a.mentor_id, proposed=target.pk)
        a.mentor = target
        a.accepted, a.withdrawn = None, None
        a.reassigned = True
        a.capacity, a.deadline, a.reply_by = 0, None, None
        task.works.filter(status="reviewing").update(status="submitted")
    elif form.user.pk != a.mentor_id:
        form.denied()
    elif endpoint == "withdraw":
        a.accepted = None
        a.withdrawn = timezone.now()
        audit(form.user, "withdrawn", task)
    else:
        if task.org.status != "verified" or not task.qualified:
            form.error("verification", "Сначала требуется проверка организации и наставника.",
                       "Алдымен ұйым мен тәлімгерді тексеру керек.", 403)
        if a.accepted:
            form.error("accepted", "Условия уже приняты.", "Шарттар қабылданған.", 409)
        a.capacity = form.number("capacity", high=100)
        a.deadline, a.reply_by = form.date("deadline"), form.date("replyBy")
        a.accepted, a.withdrawn = timezone.now(), None
        if a.deadline <= a.accepted or a.deadline >= a.reply_by:
            form.error("dates", "Укажите будущий срок подачи и более поздний срок ответа.",
                       "Қабылдау мерзімін алдағы уақытқа, жауап мерзімін одан кейінге қойыңыз.")
        if task.used > a.capacity:
            form.error("capacity", f"Уже передано работ — {task.used}. Увеличьте лимит.",
                       f"Жіберілген жұмыстар саны — {task.used}. Шекті арттырыңыз.")
        task.works.filter(delivered__isnull=False, done__isnull=True).update(reply_by=a.reply_by)
        audit(form.user, "accepted", task, capacity=a.capacity, deadline=a.deadline.isoformat(),
              replyBy=a.reply_by.isoformat())
    a.save()


def manage(endpoint, form):
    mentor = form.role("mentor")
    if mentor.sandbox:
        form.denied()
    if endpoint == "org":
        return apply(form)
    if endpoint == "task":
        return save_task(form)
    return update_assignment(form, endpoint)
