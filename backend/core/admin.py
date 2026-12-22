import json

from django import forms
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.utils.crypto import constant_time_compare, salted_hmac

from .models import Account, Event, Organization, Report, Review, Task, audit

admin.site.site_header = "JASYRYN · Проверка и безопасность"
admin.site.site_title = "JASYRYN"
admin.site.index_title = "Заявки, пробы и обращения"


class ExistingOnly(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class ModerationForm(forms.ModelForm):
    def clean_reason(self):
        reason = self.cleaned_data["reason"].strip()
        if len(reason) < 5:
            raise forms.ValidationError("Запишите основание решения без имён, телефонов и адресов.")
        return reason


def task_snapshot(task):
    # Bind the form to the conditions actually shown when it was opened.
    data = (task.pk, task.org_id, task.assignment.mentor_id, task.language, task.content,
            task.device, task.minutes, task.min_age, task.max_age, task.approved, task.reason)
    return salted_hmac("task.moderation", json.dumps(data, sort_keys=True), algorithm="sha256").hexdigest()


class TaskModerationForm(ModerationForm):
    snapshot = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["snapshot"] = task_snapshot(self.instance)

    def clean(self):
        data = super().clean()
        if not constant_time_compare(data.get("snapshot", ""), self.initial["snapshot"]):
            raise forms.ValidationError("Проба изменилась. Обновите страницу и проверьте новые условия.")
        return data


class Moderation(ExistingOnly):
    form = ModerationForm

    def has_change_permission(self, request, obj=None):
        if obj:
            org = obj.org if isinstance(obj, Task) else obj
            if org.seed or org.owner_id == request.user.pk:
                return False
            if isinstance(obj, Task) and obj.assignment.mentor_id == request.user.pk:
                return False
        return super().has_change_permission(request, obj)

    def save_model(self, request, obj, form, change):
        if not change or not self.has_change_permission(request, obj):
            raise PermissionDenied
        old = type(obj).objects.select_for_update().get(pk=obj.pk)
        decision = "approved" if isinstance(obj, Task) else "status"
        # Check again under the lock in case an edit raced form validation.
        if isinstance(obj, Task) and not constant_time_compare(task_snapshot(old), form.cleaned_data["snapshot"]):
            raise PermissionDenied
        obj.save(update_fields=(decision, "reason"))
        audit(request.user, "moderated", obj, previous=getattr(old, decision),
              decision=getattr(obj, decision), reason=obj.reason)


@admin.register(Organization)
class Organizations(Moderation):
    list_display = ("name", "place", "individual", "status", "demo", "created")
    list_filter = ("status", "demo", "individual")
    readonly_fields = ("name", "owner", "place", "basis", "individual", "demo", "created")
    fields = (*readonly_fields, "status", "reason")

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if "status" in form.base_fields:
            form.base_fields["status"].choices = [s for s in Organization.STATES if s[0] != "simulation"]
        if "reason" in form.base_fields:
            form.base_fields["reason"].help_text = (
                "Проверьте личность и связь с Елтоқ через официальный канал или подтверждение учреждения. "
                "Автор заявки видит обоснование. Не записывайте указанные в ответе личные данные."
            )
        return form


@admin.register(Task)
class Tasks(Moderation):
    form = TaskModerationForm
    list_display = ("__str__", "org", "language", "approved", "created")
    list_filter = ("approved", "language", "org__demo")
    readonly_fields = ("org", "assigned", "language", "description", "device", "minutes", "min_age", "max_age")
    fields = (*readonly_fields, "approved", "reason")

    def get_fields(self, request, obj=None):
        if self.has_change_permission(request, obj):
            return (*self.fields, "snapshot")
        return self.fields

    @admin.display(description="Наставник")
    def assigned(self, obj):
        return obj.assignment.mentor

    @admin.display(description="Текст задания")
    def description(self, obj):
        labels = {"title": "Название", "skill": "Навык", "profession": "Профессия", "action": "Действие",
                  "context": "Ситуация", "prompt": "Задача", "criteria": "Критерии", "example": "Пример",
                  "followup": "Уточнение", "result": "Результат"}
        return "\n".join(f"{lang} · {labels.get(k, k)} — {', '.join(v) if isinstance(v, list) else v}"
                         for lang, content in obj.content.items() for k, v in content.items())

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if "approved" in form.base_fields:
            form.base_fields["approved"].help_text = (
                "Только учебные примеры. Запрещены личные данные, обмен контактами, доступ к технике, "
                "опасные действия и бесплатные коммерческие заказы."
            )
        return form


@admin.register(Review)
class Reviews(ExistingOnly):
    list_display = ("id", "task", "decision", "substantive", "created")
    list_filter = ("substantive", "decision")
    readonly_fields = ("task", "attempt", "mentor", "decision", "strength", "advice", "next", "created")
    fields = (*readonly_fields, "substantive")

    def get_queryset(self, request):
        return (super().get_queryset(request)
                .filter(version__work__task__org__demo=False, version__work__task__org__seed=False,
                        version__work__student__is_test=False, mentor__is_test=False)
                .select_related("version__work__task__org", "mentor"))

    def has_change_permission(self, request, obj=None):
        if obj and request.user.pk in (obj.mentor_id, obj.version.work.task.org.owner_id,
                                       obj.version.work.student_id):
            return False
        return super().has_change_permission(request, obj)

    @admin.display(description="Проба")
    def task(self, obj):
        return obj.version.work.task

    @admin.display(description="Версия ответа")
    def attempt(self, obj):
        v = obj.version
        return f"№ {v.number}\n{v.solution}\n{v.reason}\n{v.verification}"

    def save_model(self, request, obj, form, change):
        if not change or not self.has_change_permission(request, obj):
            raise PermissionDenied
        obj.save(update_fields=["substantive"])
        audit(request.user, "review_checked", obj, substantive=obj.substantive)


@admin.register(Report)
class Reports(ExistingOnly):
    list_display = ("task", "created", "resolved")
    list_filter = ("resolved",)
    readonly_fields = ("task", "message", "created")
    fields = (*readonly_fields, "resolved")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        audit(request.user, "report_status", obj, resolved=obj.resolved)


class ReadOnly(ExistingOnly):
    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Event)
class Events(ReadOnly):
    list_display = ("created", "actor", "action", "entity", "ref")
    list_filter = ("action", "entity")
    ordering = ("-created",)


@admin.register(Account)
class Accounts(ReadOnly):
    list_display = ("id", "role", "is_test", "is_active", "created")
    fields = list_display
