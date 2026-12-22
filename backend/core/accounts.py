import hashlib
import smtplib
from uuid import uuid4

from django.conf import settings
from django.contrib import auth
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import CharField, F, Value
from django.db.models.functions import Cast, Concat
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from .models import Account, Room, audit
from .serializers import room_of, tr


def throttle(form, name, limit=30):
    origin = form.request.META.get("REMOTE_ADDR", "")
    key = "limit:" + hashlib.sha256(f"{name}:{origin}".encode()).hexdigest()
    if not cache.add(key, 1, timeout=60) and cache.incr(key) > limit:
        form.error("rate", "Подождите минуту и повторите.", "Бір минут күтіп, қайталаңыз.", 429)


def email(form):
    value = form.field("email", 254, safe=False).lower()
    try:
        validate_email(value)
    except ValidationError:
        form.error("email", "Проверьте адрес почты.", "Пошта мекенжайын тексеріңіз.")
    return value


def password(form, user):
    value = form.data.get("password")
    if not isinstance(value, str) or len(value) > 128:
        form.invalid()
    try:
        validate_password(value, user)
    except ValidationError:
        form.error("password", "Используйте 8–128 символов. Избегайте простых паролей и одних цифр.",
                   "8–128 таңба қолданыңыз. Оңай немесе тек саннан тұратын құпиясөзді қолданбаңыз.")
    return value


def sandbox_user(role):
    return Account.objects.create_user(
        f"{uuid4().hex}@jasyr.demo.invalid", role=role, sandbox=True,
        is_test=True, name="Демо-наставник" if role == "mentor" else "Демо",
    )


def new_room(student=None):
    return Room.objects.create(student=student or sandbox_user("student"), mentor=sandbox_user("mentor"))


def demo(form):
    if not settings.DEMO_MODE:
        form.missing()
    throttle(form, "room", 80)
    role = form.choice("role", ("student", "mentor"))
    code = form.field("room", 24, minimum=0, safe=False)
    if code:
        room = Room.objects.select_for_update().filter(code=code).first()
        if not room or room.expired:
            form.error("room", "Проверьте код демонстрации.", "Демо кодын тексеріңіз.")
    elif form.user:
        room = room_of(form.user)
        if not room or not form.user.sandbox:
            form.denied()
    else:
        room = new_room()
    user = getattr(room, role)
    if not user.sandbox or not user.is_active:
        form.denied()
    auth.login(form.request, user)
    audit(user, "demo_login", user)


def register(form):
    throttle(form, "register", 20)
    role = form.choice("role", ("student", "mentor"))
    user = Account(email=email(form), role=role, name=form.field("name", 80, 1 if role == "mentor" else 0),
                   is_test=settings.DEMO_MODE)
    user.set_password(password(form, user))
    if Account.objects.filter(email=user.email).exists() or user.email.endswith("@jasyr.demo.invalid"):
        form.error("email_taken", "Адрес недоступен. Попробуйте войти.", "Бұл мекенжай бос емес. Кіріп көріңіз.", 409)
    user.save()
    if settings.DEMO_MODE and role == "student":
        new_room(user)
    auth.login(form.request, user)
    audit(user, "registered", user)


def login(form):
    throttle(form, "login", 30)
    raw = form.data.get("password")
    if not isinstance(raw, str) or len(raw) > 128:
        form.invalid()
    user = auth.authenticate(form.request, email=email(form), password=raw)
    if not user or user.sandbox or (not user.is_staff and user.is_test != settings.DEMO_MODE):
        form.error("credentials", "Неверная почта или пароль.", "Пошта немесе құпиясөз қате.", 401)
    if settings.DEMO_MODE and user.role == "student":
        # Only a password-authenticated learner can renew a registered pair.
        room = Room.objects.select_for_update().filter(student=user).first()
        if room and room.expired:
            Account.objects.filter(pk=room.mentor_id).update(epoch=F("epoch") + 1)
            mentor_id = room.mentor_id
            room.delete()
            Room.objects.create(student=user, mentor_id=mentor_id)
    auth.login(form.request, user)
    audit(user, "login", user)


def logout(form, all_devices=False):
    if all_devices:
        user = form.role(None)
        Account.objects.filter(pk=user.pk).update(epoch=F("epoch") + 1)
        audit(user, "logout_all", user)
    auth.logout(form.request)


def reset(form):
    throttle(form, "reset", 5)
    address = email(form)
    if not settings.EMAIL_HOST or not settings.DEFAULT_FROM_EMAIL or not settings.SITE_URL.startswith("https://"):
        form.error("mail_disabled", "Восстановление по почте пока не подключено.",
                   "Пошта арқылы қалпына келтіру әлі қосылмаған.", 503)
    user = Account.objects.filter(is_active=True, email=address, sandbox=False,
                                  is_staff=False, is_test=settings.DEMO_MODE).first()
    if not user or not user.has_usable_password():
        return
    token = default_token_generator.make_token(user)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    link = f"{settings.SITE_URL}/?uid={uid}&token={token}"
    title = tr(form.lang, "JASYRYN — смена пароля", "JASYRYN — құпиясөзді өзгерту")
    msg = tr(form.lang, "Ссылка действует 30 минут. Если вы не запрашивали её, проигнорируйте письмо.",
             "Сілтеме 30 минут жарамды. Өтінім жібермесеңіз, хатты елемеңіз.")
    try:
        send_mail(title, f"{msg}\n{link}", settings.DEFAULT_FROM_EMAIL, [address])
    except (OSError, smtplib.SMTPException):
        form.error("mail_error", "Почта недоступна. Попробуйте позже.", "Поштаға қосылу мүмкін емес.", 503)


def reset_confirm(form):
    throttle(form, "confirm", 10)
    try:
        pk = int(urlsafe_base64_decode(form.field("uid", 50, safe=False)))
        if not 0 < pk < 2**63:
            raise ValueError
    except (ValueError, UnicodeError):
        form.invalid()
    user = Account.objects.select_for_update().filter(pk=pk, is_active=True, is_staff=False,
                                                       sandbox=False, is_test=settings.DEMO_MODE).first()
    if not user or not default_token_generator.check_token(user, form.field("token", 128, safe=False)):
        form.error("token", "Ссылка недействительна или устарела.", "Сілтеме жарамсыз немесе ескірген.")
    user.set_password(password(form, user))
    user.save(update_fields=["password"])
    audit(user, "reset", user)
    auth.logout(form.request)


@transaction.atomic
def delete_account(form):
    user = form.role(None)
    raw = form.data.get("password")
    if user.sandbox or user.is_staff or not isinstance(raw, str) or not user.check_password(raw):
        form.denied()
    user = Account.objects.select_for_update().get(pk=user.pk)
    audit(user, "delete", user)
    auth.logout(form.request)
    if user.role == "student":
        room = room_of(user)
        user.delete()
        if room:
            room.mentor.delete()
        return
    # Keep authored feedback available to pupils but disable and scrub the identity.
    # (owner, name, place) stays unique even when several applications are scrubbed.
    user.orgs.update(status="suspended", name=Concat(Value("— №"), Cast("pk", CharField())),
                     basis="", reason="")
    user.assignments.update(accepted=None, withdrawn=timezone.now())
    user.email = f"deleted-{get_random_string(32)}@jasyr.demo.invalid"
    user.name, user.is_active = "—", False
    user.set_unusable_password()
    user.save()
