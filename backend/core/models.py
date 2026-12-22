"""Persistent identities, independent verification, and versioned submissions."""
from datetime import timedelta

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.db.models import F, Q
from django.utils import timezone
from django.utils.crypto import get_random_string


class AccountManager(BaseUserManager):
    def create_user(self, email, password=None, **fields):
        if not email:
            raise ValueError("Email required")
        user = self.model(email=email.strip().lower(), **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **fields):
        return self.create_user(email, password, role="admin", is_staff=True, is_superuser=True, **fields)


class Account(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=80, blank=True)
    role = models.CharField(max_length=12, choices=[
        ("student", "Ученик"), ("mentor", "Наставник / организатор"), ("admin", "Администратор"),
    ], default="student")
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_test = models.BooleanField(default=False)
    sandbox = models.BooleanField(default=False)  # disposable user, no password
    created = models.DateTimeField(default=timezone.now)
    epoch = models.PositiveIntegerField(default=0)
    USERNAME_FIELD = "email"
    objects = AccountManager()

    def _get_session_auth_hash(self, secret=None):
        # Include a revocation counter. Global logout doesn't need the password.
        from django.utils.crypto import salted_hmac
        return salted_hmac("core.account.session", f"{self.password}:{self.epoch}",
                           secret=secret, algorithm="sha256").hexdigest()

    def __str__(self):
        return self.name or f"№ {self.pk}"

    class Meta:
        verbose_name = "учётная запись"
        verbose_name_plural = "Учётные записи"


def room_code():
    return get_random_string(24)


class Room(models.Model):
    """Capability-scoped role switching. The code never authenticates regular accounts."""
    code = models.CharField(unique=True, max_length=24, default=room_code)
    student = models.OneToOneField(Account, related_name="student_room", on_delete=models.CASCADE)
    mentor = models.OneToOneField(Account, related_name="mentor_room", on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True)

    @property
    def expires_at(self):
        return self.created + timedelta(hours=24)

    @property
    def expired(self):
        return self.expires_at <= timezone.now()


class Place(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "населённый пункт"
        verbose_name_plural = "Населённые пункты"


class Organization(models.Model):
    STATES = [("simulation", "Учебный пример"), ("pending", "Ожидает проверки"), ("verified", "Проверено"), ("clarify", "Нужно уточнение"),
              ("rejected", "Отказ"), ("suspended", "Приостановлено")]
    name = models.CharField("Название", max_length=120)
    owner = models.ForeignKey(Account, related_name="orgs", on_delete=models.PROTECT)
    place = models.ForeignKey(Place, on_delete=models.PROTECT)
    individual = models.BooleanField("Индивидуальный специалист", default=False)
    basis = models.TextField("Заявление представителя")
    status = models.CharField("Решение", choices=STATES, max_length=16, default="pending")
    reason = models.TextField("Обоснование без персональных данных", blank=True)
    demo = models.BooleanField(default=False)
    seed = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "заявка"
        verbose_name_plural = "Заявки организаций и специалистов"
        constraints = [
            models.UniqueConstraint(fields=["owner", "name", "place"], name="one_org_per_applicant"),
            models.CheckConstraint(condition=~Q(status="verified") | ~Q(reason=""), name="verified_has_basis"),
        ]

    def __str__(self):
        return self.name


class Task(models.Model):
    org = models.ForeignKey(Organization, related_name="tasks", on_delete=models.PROTECT)
    slug = models.SlugField(unique=True, null=True, blank=True)  # only built-in simulations
    # Author-approved localizations. A single-language exercise intentionally falls back to its own language.
    content = models.JSONField("Условие и критерии")
    language = models.CharField(max_length=4, choices=[("ru", "Русский"), ("kk", "Қазақша"), ("both", "RU / KK")])
    device = models.CharField(max_length=5, choices=[("phone", "Телефон"), ("pc", "Компьютер")])
    minutes = models.PositiveSmallIntegerField()
    min_age = models.PositiveSmallIntegerField(default=14)
    max_age = models.PositiveSmallIntegerField(default=18)
    approved = models.BooleanField("Содержание проверено и безопасно", default=False)
    reason = models.TextField("Обоснование модератора", blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "проба"
        verbose_name_plural = "Модерация проб"
        constraints = [
            models.CheckConstraint(condition=Q(minutes__gte=1, minutes__lte=120), name="valid_minutes"),
            models.CheckConstraint(condition=Q(min_age__lte=F("max_age")), name="valid_age"),
        ]

    def __str__(self):
        return self.content.get("ru", self.content.get("kk", {})).get("title", f"№ {self.pk}")


class Assignment(models.Model):
    """Current consent only. Revocations and changes are retained in Event."""
    task = models.OneToOneField(Task, related_name="assignment", on_delete=models.CASCADE)
    mentor = models.ForeignKey(Account, related_name="assignments", on_delete=models.PROTECT)
    capacity = models.PositiveSmallIntegerField(default=0)
    deadline = models.DateTimeField(null=True)
    reply_by = models.DateTimeField(null=True)
    accepted = models.DateTimeField(null=True)
    withdrawn = models.DateTimeField(null=True)
    changed = models.DateTimeField(auto_now=True)
    reassigned = models.BooleanField(default=False)

    class Meta:
        constraints = [models.CheckConstraint(
            condition=Q(accepted__isnull=True) | (
                Q(capacity__gte=1, capacity__lte=100, withdrawn__isnull=True,
                  deadline__isnull=False, reply_by__isnull=False)
                & Q(deadline__gt=F("accepted")) & Q(reply_by__gte=F("deadline"))
            ), name="accepted_has_terms",
        )]


class Work(models.Model):
    STATES = [(k, k) for k in ("draft", "submitted", "reviewing", "revise", "done")]
    task = models.ForeignKey(Task, related_name="works", on_delete=models.PROTECT)
    student = models.ForeignKey(Account, related_name="works", on_delete=models.CASCADE)
    status = models.CharField(max_length=10, choices=STATES, default="draft")
    draft = models.JSONField(null=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    delivered = models.DateTimeField(null=True)
    done = models.DateTimeField(null=True)
    reply_by = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("task", "student"), name="one_work_per_student_task"),
            models.CheckConstraint(condition=Q(status="draft", delivered__isnull=True) |
                                   (~Q(status="draft") & Q(delivered__isnull=False)),
                                   name="delivered_state_matches"),
            models.CheckConstraint(condition=Q(status="done", done__isnull=False) |
                                   (~Q(status="done") & Q(done__isnull=True)), name="done_state_matches"),
        ]


class Version(models.Model):
    work = models.ForeignKey(Work, related_name="versions", on_delete=models.CASCADE)
    number = models.PositiveIntegerField()
    key = models.CharField(max_length=128)
    solution = models.TextField()
    reason = models.TextField()
    verification = models.TextField(db_column="check")
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("number",)
        constraints = [
            models.UniqueConstraint(fields=("work", "number"), name="unique_attempt_number"),
            models.UniqueConstraint(fields=("work", "key"), name="unique_transmission"),
        ]


class Review(models.Model):
    version = models.OneToOneField(Version, related_name="review", on_delete=models.CASCADE)
    mentor = models.ForeignKey(Account, verbose_name="Наставник", on_delete=models.PROTECT)
    strength = models.TextField("Сильная сторона")
    advice = models.TextField("Конкретный совет")
    next = models.TextField("Следующий шаг")
    substantive = models.BooleanField(
        "Содержательность проверена вручную", default=False,
        help_text="Сверьте отзыв с этой версией ответа. Местный специалист лично указал сильную сторону, "
                  "дал конкретный совет и предложил следующий шаг.",
    )
    decision = models.CharField("Решение", max_length=8, choices=[("revise", "На доработку"), ("done", "Принято")])
    created = models.DateTimeField("Дата отзыва", auto_now_add=True)

    class Meta:
        verbose_name = "отзыв"
        verbose_name_plural = "Проверка отзывов пилота"


class Event(models.Model):
    """Metadata only. No student answers, email addresses, or auth credentials."""
    actor = models.ForeignKey(Account, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=32)
    entity = models.CharField(max_length=32)
    ref = models.PositiveBigIntegerField()
    detail = models.JSONField(default=dict)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "событие"
        verbose_name_plural = "Закрытый журнал решений"


def audit(actor, action, obj, **detail):
    Event.objects.create(actor=actor, action=action, entity=obj._meta.model_name, ref=obj.pk, detail=detail)


class Report(models.Model):
    task = models.ForeignKey(Task, on_delete=models.PROTECT)
    author = models.ForeignKey(Account, null=True, on_delete=models.SET_NULL)
    message = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField("Рассмотрена", default=False)

    class Meta:
        verbose_name = "жалоба"
        verbose_name_plural = "Жалобы"
