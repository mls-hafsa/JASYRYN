from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.logic import demo_tasks
from core.models import Account, Assignment, Organization, Place, Task


class Command(BaseCommand):
    help = "Загрузить учебные симуляции в выделенную демобазу. Без реальных адресатов и отзывов."

    @transaction.atomic
    def handle(self, **options):
        if not settings.DEMO_MODE or Organization.objects.filter(demo=False).exists():
            raise CommandError("Только отдельная демонстрационная база с DEMO_MODE=True.")
        place, _ = Place.objects.get_or_create(name="Елтоқ")
        org = Organization.objects.filter(seed=True, demo=True).first()
        if not org:
            account = Account.objects.create_user(
                "template@jasyr.demo.invalid", role="mentor", name="Демо-наставник",
                sandbox=True, is_test=True,
            )
            org = Organization.objects.create(
                owner=account, place=place, name="Учебный пример", demo=True, seed=True,
                basis="Учебная симуляция. Реальных партнёров нет.",
                status="simulation", reason="Не является организацией или партнёром.",
            )
        now = timezone.now()
        for row in demo_tasks():
            content = {lang: {k: val[lang] for k, val in row.items() if isinstance(val, dict)}
                       for lang in ("ru", "kk")}
            task, _ = Task.objects.update_or_create(slug=row["slug"], org=org, defaults={
                "content": content, "approved": True, "language": "both", "device": row["device"],
                "minutes": row["minutes"], "min_age": row["minAge"], "max_age": row["maxAge"],
                "reason": "Учебная симуляция",
            })
            if not Assignment.objects.filter(task=task, deadline__gt=now).exists():
                Assignment.objects.update_or_create(task=task, defaults={
                    "mentor": org.owner, "accepted": now, "withdrawn": None, "capacity": 1,
                    "deadline": now + timedelta(days=14), "reply_by": now + timedelta(days=15),
                })
        self.stdout.write("Демокаталог готов, отдельное место для каждой пары.")
