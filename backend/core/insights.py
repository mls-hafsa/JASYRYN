"""Owner-only operational totals over retained deliveries, never a pilot score."""
from django.conf import settings
from django.db.models import Count, Min, Q
from django.utils import timezone

from .models import Work


def organization_insights(owner, orgs):
    """One grouped query for all the owner's verified, non-seed organizations."""
    mode = settings.DEMO_MODE
    if owner.role != "mentor" or owner.sandbox or owner.is_test != mode:
        return {}
    totals = {
        org.pk: dict(participants=0, submitted=0, completed=0, reviews=0,
                     revised=0, oldestWaitMinutes=None)
        for org in orgs
        if org.owner_id == owner.pk and org.status == "verified" and org.demo == mode and not org.seed
    }
    if not totals:
        return {}

    # Joining versions repeats the same work. Count distinct works except when
    # measuring individual reviews. Only the newest version may lack a review.
    waiting = Q(status__in=("submitted", "reviewing"), versions__review__isnull=True)
    rows = (Work.objects
            .filter(task__org_id__in=totals.keys(), delivered__isnull=False,
                    student__is_test=mode, student__sandbox=False)
            .values("task__org_id")
            .annotate(
                participants=Count("student_id", distinct=True),
                submitted=Count("pk", distinct=True),
                completed=Count("pk", filter=Q(status="done"), distinct=True),
                reviews=Count("versions__review"),
                revised=Count("pk", filter=Q(versions__number__gt=1), distinct=True),
                oldest=Min("versions__created", filter=waiting),
            ))
    now = timezone.now()
    for row in rows:
        oldest = row.pop("oldest")
        row["oldestWaitMinutes"] = max(0, int((now - oldest).total_seconds() // 60)) if oldest else None
        totals[row.pop("task__org_id")] = row
    return totals
