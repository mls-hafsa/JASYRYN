from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.models import Work


class Command(BaseCommand):
    help = "Работы без изменений дольше RETENTION_DAYS. Без --apply только подсчёт."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Удалить работы вместе с версиями и отзывами")

    @transaction.atomic
    def handle(self, **options):
        cutoff = timezone.now() - timedelta(days=settings.RETENTION_DAYS)
        expired = Work.objects.filter(updated__lt=cutoff)
        if options["apply"]:
            # Recheck the timestamp after any in-flight review or draft save.
            ids = list(expired.select_for_update().order_by("pk").values_list("pk", flat=True))
            _, deleted = Work.objects.filter(pk__in=ids).delete()
            self.stdout.write(f"Удалено работ с версиями и отзывами: {deleted.get(Work._meta.label, 0)}.")
        else:
            self.stdout.write(f"Без удаления. Старше {settings.RETENTION_DAYS} дн., работ: {expired.count()}. "
                              "Для удаления используйте --apply.")
