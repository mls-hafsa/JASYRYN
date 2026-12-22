"""Small, actor-specific read models. Never expose participant contacts in a queue."""
from datetime import timedelta

from django.conf import settings
from django.db.models import Count, Exists, OuterRef, Q
from django.utils import timezone

from . import logic
from .insights import organization_insights
from .models import Account, Organization, Task, Work


def tr(lang, ru, kk):
    return kk if lang == "kk" else ru


def room_of(user):
    if user and settings.DEMO_MODE:
        return getattr(user, "student_room" if user.role == "student" else "mentor_room", None)


def catalog(user=None):
    """Counts for a simulation are scoped to the pair, not other testers."""
    room = room_of(user)
    learner_id = room.student_id if room else None
    eligible = Q(works__delivered__isnull=False) & (Q(org__seed=False) | Q(works__student_id=learner_id))
    qualified = Organization.objects.filter(
        status="verified", owner_id=OuterRef("assignment__mentor_id"), owner__is_active=True,
        place_id=OuterRef("org__place_id"), demo=settings.DEMO_MODE,
    )
    return (Task.objects.filter(org__demo=settings.DEMO_MODE)
            .select_related("org__place", "assignment__mentor")
            .annotate(used=Count("works", filter=eligible), qualified=Exists(qualified))
            .order_by("pk"))


def verified_or_simulation(task):
    if task.org.seed:
        return settings.DEMO_MODE and task.org.demo and task.org.status == "simulation"
    return task.org.status == "verified" and task.qualified


def serialize_task(task, user, lang):
    a = task.assignment
    org = task.org
    room = room_of(user) if org.seed else None
    deadline, reply_by = a.deadline, a.reply_by
    if org.seed and deadline and reply_by:
        # Reserve the final four hours for reviews and requested corrections.
        # Public previews assume a fresh pair. Never extend a shorter assignment.
        end = room.expires_at if room else timezone.now() + timedelta(hours=24)
        deadline = min(deadline, end - timedelta(hours=4))
        reply_by = min(reply_by, end)
    status = logic.task_status(
        verified=verified_or_simulation(task),
        approved=task.approved, accepted=bool(a.accepted), withdrawn=bool(a.withdrawn),
        capacity=a.capacity, used=task.used, deadline=deadline, reply_by=reply_by,
    )
    owner = bool(user and user.pk == org.owner_id)
    assigned = bool(user and user.pk == (room.mentor_id if room else a.mentor_id))
    mentor = tr(lang, "Демо-наставник", "Демо-тәлімгер") if org.seed else a.mentor.name
    org_name = tr(lang, "Учебный пример", "Оқу үлгісі") if org.seed else org.name
    return {
        "id": task.pk, "slug": task.slug or "", **task.content.get(lang, task.content.get(task.language, {})),
        **({"search": logic.search_terms(task.slug, task.content)} if org.seed else {}),
        "device": task.device, "minutes": task.minutes, "language": task.language,
        "minAge": task.min_age, "maxAge": task.max_age, "place": org.place.name,
        "orgId": org.pk, "orgName": org_name, "ownerId": org.owner_id if owner else None,
        **({"reason": task.reason} if owner else {}),
        **({"used": task.used} if owner or assigned else {}),
        "mentorId": room.mentor_id if room else a.mentor_id, "mentorName": mentor,
        "status": status, "approved": task.approved, "accepted": bool(a.accepted),
        "capacity": a.capacity, "remaining": logic.remaining_slots(a.capacity, task.used),
        "deadline": deadline.isoformat() if deadline else None,
        "replyBy": reply_by.isoformat() if reply_by else None, "demo": org.demo,
    }


def active(task):
    return (verified_or_simulation(task) and task.approved
            and bool(task.assignment.accepted))


def version_data(version):
    review = getattr(version, "review", None)
    return {
        "solution": version.solution, "reason": version.reason, "check": version.verification,
        "number": version.number, "created": version.created,
        "review": {
            "strength": review.strength, "advice": review.advice, "next": review.next,
            "decision": review.decision, "created": review.created,
        } if review else None,
    }


def serialize_work(work, task, card, lang, student, room=None):
    # Older deliveries kept the assignment deadline. Preserve that historical
    # record but never promise more time than this pair has left.
    reply_by = work.reply_by
    if task.org.seed and room and reply_by:
        reply_by = min(reply_by, room.expires_at)
    pending = work.status in ("submitted", "reviewing", "revise")
    waiting = work.status in ("submitted", "reviewing")
    delayed = waiting and (not active(task) or (reply_by and reply_by < timezone.now()))
    notice = ""
    if pending and task.assignment.reassigned and active(task):
        notice = tr(lang, "Назначен новый наставник", "Жаңа тәлімгер тағайындалды")
    if work.status == "revise" and not active(task):
        notice = tr(lang, "Проверка приостановлена. Доработку можно сохранить в черновике.",
                    "Тексеру тоқтатылды. Өзгерістерді нобай ретінде сақтауға болады.")
    if delayed:
        notice = tr(lang, "Ответ задерживается. Работа сохранена.", "Жауап кешігіп жатыр. Жұмыс сақталды.")
    return {
        "id": work.pk, "taskId": task.pk, "taskTitle": card["title"], "mentorName": card["mentorName"],
        "student": tr(lang, f"Ученик №{work.pk}", f"Оқушы №{work.pk}"),
        "status": work.status, "notice": notice, "delayed": bool(delayed),
        "replyBy": reply_by, "draft": work.draft if student else None,
        "versions": [version_data(v) for v in work.versions.all()],
    }


def state(user, lang):
    room = room_of(user)
    data = {
        "demo": settings.DEMO_MODE,
        "user": {
            "id": user.pk, "email": "" if user.sandbox else user.email, "name": user.name,
            "role": user.role, "sandbox": user.sandbox, "room": room.code if room and not room.expired else "",
        } if user else None,
        "tasks": [], "works": [], "orgs": [], "mentors": [],
    }
    student = bool(user and user.role == "student")
    mentor = bool(user and user.role == "mentor")
    if mentor and not user.sandbox:
        orgs = list(user.orgs.filter(demo=settings.DEMO_MODE).select_related("place").order_by("id"))
        insights = organization_insights(user, orgs)
        data["orgs"] = [
            {"id": o.pk, "name": o.name, "place": o.place.name, "status": o.status,
             "reason": o.reason, "individual": o.individual,
             **({"insights": insights[o.pk]} if o.pk in insights else {})} for o in orgs
        ]
        places = {o.place_id for o in orgs if o.status == "verified"}
        data["mentors"] = list(Account.objects.filter(
            role="mentor", sandbox=False, is_active=True, orgs__demo=settings.DEMO_MODE,
            orgs__status="verified", orgs__place_id__in=places,
        ).values("id", "name").distinct())
    tasks = {t.pk: t for t in catalog(user)}
    cards = {pk: serialize_task(t, user, lang) for pk, t in tasks.items()}
    visible = {pk for pk, t in tasks.items() if cards[pk]["status"] == "open" or
               (mentor and user.pk in (t.org.owner_id, t.assignment.mentor_id))}
    works = Work.objects.filter(task_id__in=tasks).prefetch_related("versions__review")
    if student:
        works = works.filter(student=user).order_by("-updated")
    elif mentor:
        if user.sandbox and room:
            reviewable = [pk for pk, task in tasks.items() if task.org.seed and active(task)]
            works = works.filter(student_id=room.student_id)
        else:
            reviewable = [pk for pk, task in tasks.items() if not task.org.seed
                          and task.assignment.mentor_id == user.id and active(task)]
        works = works.filter(task_id__in=reviewable, delivered__isnull=False).order_by("reply_by", "pk")
    else:
        works = works.none()
    for w in works:
        visible.add(w.task_id)
        data["works"].append(serialize_work(w, tasks[w.task_id], cards[w.task_id], lang, student, room))
    data["tasks"] = [card for pk, card in cards.items() if pk in visible]
    return data
