from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .logic import unsafe_reason
from .serializers import tr


class Problem(Exception):
    def __init__(self, code, message, status=400):
        self.code = code
        self.message = message
        self.status = status


class Input:
    def __init__(self, request, data, lang):
        self.request, self.data, self.lang = request, data, lang
        self.user = request.user if request.user.is_authenticated else None

    def error(self, code, ru, kk, status=400):
        raise Problem(code, tr(self.lang, ru, kk), status)

    def denied(self):
        self.error("forbidden", "Доступ закрыт.", "Қолжетімділік шектелген.", 403)

    def role(self, role):
        if not self.user:
            self.error("auth", "Войдите в аккаунт.", "Аккаунтқа кіріңіз.", 401)
        if role and self.user.role != role:
            self.denied()
        return self.user

    def invalid(self):
        self.error("invalid", "Проверьте данные формы.", "Форма деректерін тексеріңіз.")

    def missing(self):
        self.error("missing", "Запись не найдена.", "Жазба табылмады.", 404)

    def number(self, key, low=1, high=2**63 - 1):
        x = self.data.get(key)
        if type(x) is not int or not low <= x <= high:
            self.invalid()
        return x

    def clean(self, x, limit, minimum=1, safe=True):
        if not isinstance(x, str) or "\x00" in x or not minimum <= len(x.strip()) <= limit:
            self.error("length", f"Заполните поле. Допустимо от {minimum} до {limit} символов.",
                       f"Өрісті толтырыңыз. Рұқсат етілгені {minimum}–{limit} таңба.")
        if safe:
            reason = unsafe_reason(x, self.lang)
            if reason:
                raise Problem("unsafe", reason)
        return x.strip()

    def field(self, name, limit, minimum=1, safe=True):
        return self.clean(self.data.get(name, ""), limit, minimum, safe)

    def choice(self, key, options):
        x = self.data.get(key)
        if not isinstance(x, str) or x not in options:
            self.invalid()
        return x

    def date(self, key):
        try:
            value = parse_datetime(self.field(key, 50, safe=False))
        except ValueError:
            self.invalid()
        if not value or timezone.is_naive(value):
            self.invalid()
        return value

    def answer(self, draft=False):
        fields = {key: self.field(key, 3000, 0 if draft else 1) for key in ("solution", "reason", "check")}
        if not draft and not all(any(ch.isalnum() for ch in value) for value in fields.values()):
            self.error("invalid", "Заполни все три поля своими словами.",
                       "Үш өрісті де өз сөзіңмен толтыр.")
        return fields
