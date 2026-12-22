import json

from django.conf import settings
from django.contrib import auth
from django.core.exceptions import RequestDataTooBig
from django.db import IntegrityError, transaction
from django.http import FileResponse, HttpResponse, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie

from . import accounts, logic, submissions
from .inputs import Input, Problem
from .serializers import catalog, room_of, serialize_task, state, tr


def index(request):
    path = settings.DIST / "index.html"
    if not path.exists():
        return HttpResponse("JASYRYN • npm run build", status=503)
    response = FileResponse(path.open("rb"), content_type="text/html; charset=utf-8")
    if "uid" in request.GET and "token" in request.GET:
        response["Referrer-Policy"] = "no-referrer"
        response["Cache-Control"] = "private, no-store"
    return response


def language(request):
    return "kk" if request.GET.get("lang") == "kk" else "ru"


def error(exc):
    return JsonResponse({"error": exc.message, "code": exc.code}, status=exc.status)


@never_cache
def csrf_failure(request, reason=""):
    return error(Problem("csrf", tr(language(request), "Обновите страницу и повторите вход.",
                                   "Бетті жаңартып, қайта кіріңіз."), 403))


def dispatch(endpoint, form):
    handlers = {
        "register": accounts.register, "login": accounts.login, "logout": accounts.logout,
        "logout-all": lambda f: accounts.logout(f, True), "delete-account": accounts.delete_account,
        "demo": accounts.demo, "reset": accounts.reset, "reset-confirm": accounts.reset_confirm,
        "draft": submissions.save, "submit": lambda f: submissions.save(f, True),
        "start-review": lambda f: submissions.review(f, True), "review": submissions.review,
        "report": submissions.report,
    }
    if endpoint in handlers:
        return handlers[endpoint](form)
    if endpoint in {"org", "task", "accept", "withdraw", "reassign"}:
        from .organizations import manage
        return manage(endpoint, form)
    if endpoint in {"generate", "match", "check"}:
        try:
            if endpoint == "generate":
                form.role("mentor")
                return logic.generate(form.data, form.lang)
            if endpoint == "check":
                task = catalog(form.user).filter(pk=form.number("taskId")).first()
                if not task:
                    form.missing()
                card = serialize_task(task, form.user, form.lang)
                if card["status"] != "open" and not (form.user and task.works.filter(student=form.user).exists()):
                    form.missing()
                return logic.self_check(card, form.data, form.lang)
            cards = [serialize_task(t, form.user, form.lang) for t in catalog(form.user)]
            return logic.match([c for c in cards if c["status"] == "open"], form.data, form.lang)
        except ValueError as exc:
            raise Problem("invalid", str(exc)) from exc
    form.missing()


@never_cache
@ensure_csrf_cookie
def api(request, endpoint):
    lang = language(request)
    try:
        # The session may predate a mode change. Only staff can operate in both modes.
        user = request.user
        if user.is_authenticated and not user.is_staff and user.is_test != settings.DEMO_MODE:
            auth.logout(request)
        elif user.is_authenticated and user.sandbox:
            room = room_of(user)
            if not room or room.expired:
                auth.logout(request)
        form = Input(request, {}, lang)
        if endpoint == "state" and request.method == "GET":
            pass
        elif endpoint != "state" and request.method == "POST":
            if request.content_type != "application/json":
                form.invalid()
            try:
                form.data = json.loads(request.body)
                if not isinstance(form.data, dict):
                    form.invalid()
                json.dumps(form.data, ensure_ascii=False).encode("utf-8")
            except (ValueError, UnicodeError, RequestDataTooBig, RecursionError):
                form.invalid()
            with transaction.atomic():
                result = dispatch(endpoint, form)
            if isinstance(result, Problem):
                return error(result)
            if result is not None:
                return JsonResponse(result)
        else:
            form.error("method", "Метод не разрешён.", "Әдіске рұқсат жоқ.", 405)
        return JsonResponse(state(request.user if request.user.is_authenticated else None, lang))
    except Problem as exc:
        return error(exc)
    except IntegrityError:
        return error(Problem("conflict", tr(lang, "Запись уже существует. Обновите страницу.",
                                             "Жазба бар. Бетті жаңартыңыз."), 409))
