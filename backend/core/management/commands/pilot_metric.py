"""Count only manually checked feedback, never automatic self-checks."""
from datetime import datetime, time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from core.logic import metric_count
from core.models import Account, Organization, Review


def boundary(raw):
    try:
        day = parse_date(raw)
        if day:
            return timezone.make_aware(datetime.combine(day, time.min), timezone.get_default_timezone())
        value = parse_datetime(raw)
        if value and timezone.is_aware(value):
            return value
    except (ValueError, OverflowError):
        pass
    raise CommandError("Укажите дату YYYY-MM-DD по времени Казахстана или момент ISO 8601 с часовым поясом.")


def feedback_events(students, start, end):
    # Delivery and review both check verification and consent in the same transaction.
    # Read the actual review author, not today's assignment after a possible handover.
    reviews = Review.objects.filter(
        substantive=True, created__gte=start, created__lt=end,
        version__work__student_id__in=students, version__work__status="done",
        version__work__done__gte=start, version__work__done__lt=end,
        version__work__task__org__place__name="Елтоқ",
        version__work__task__org__demo=False, version__work__task__org__seed=False,
        version__work__task__org__owner__is_test=False, version__work__task__org__owner__sandbox=False,
        mentor__role="mentor", mentor__sandbox=False, mentor__is_test=False,
    ).values("version__work__student_id", "version__work__done", "created", "substantive")
    for row in reviews.iterator():
        yield dict(student_id=row["version__work__student_id"], done_at=row["version__work__done"],
                   review_at=row["created"], substantive=row["substantive"],
                   demo=False, test=False, human=True, local=True)


class Command(BaseCommand):
    help = "Число учеников группы, завершивших пробу с содержательным отзывом за период [start, end)."

    def add_arguments(self, parser):
        parser.add_argument("--students", nargs="+", type=int, required=True, help="ID учеников выбранной группы")
        parser.add_argument("--start", required=True, help="Начало включительно")
        parser.add_argument("--end", required=True, help="Окончание исключительно")

    def handle(self, **options):
        if settings.DEMO_MODE or Organization.objects.filter(demo=True).exists():
            raise CommandError("Демобаза исключена из метрики. Укажите отдельную базу реального пилота.")
        start, end = (boundary(options[key]) for key in ("start", "end"))
        if start >= end:
            raise CommandError("Конец периода должен быть позже начала.")
        students = set(options["students"])
        if not students or Account.objects.filter(pk__in=students, role="student", is_test=False,
                                                  sandbox=False).count() != len(students):
            raise CommandError("Проверьте группу. Нужны ID реальных учеников пилота без тестовых записей.")
        count = metric_count(feedback_events(students, start, end), students, start, end)
        self.stdout.write(f"Елтоқ · [{start.isoformat()}, {end.isoformat()}) · {count} из {len(students)}")
