from django.db.models.signals import pre_save, post_save, pre_delete
from django.dispatch import receiver
from .audit_context import get_current_request
from .models import AuditLog


def _value(value):
    if value is None:
        return None
    return str(value)


def _field_values(instance):
    values = {}
    for field in instance._meta.concrete_fields:
        # Never retain password hashes or other authentication secrets in the audit trail.
        if field.name == "password":
            continue
        try:
            values[field.name] = _value(getattr(instance, field.attname))
        except Exception:
            values[field.name] = None
    return values


def _write_log(instance, action, changes):
    if isinstance(instance, AuditLog) or instance._meta.app_label != "school":
        return
    request = get_current_request()
    user = getattr(request, "user", None) if request else None
    if not getattr(user, "is_authenticated", False):
        user = None
    ip = None
    path = ""
    if request:
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        ip = (forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")) or None
        path = request.path[:500]
    AuditLog.objects.create(
        actor=user,
        actor_username=(getattr(user, "get_username", lambda: "")() if user else "System"),
        action=action,
        model_name=instance._meta.verbose_name.title(),
        object_id=str(instance.pk or ""),
        object_repr=str(instance)[:255],
        changes=changes or {},
        ip_address=ip,
        request_path=path,
    )


@receiver(pre_save)
def capture_before_update(sender, instance, **kwargs):
    if sender._meta.app_label != "school" or sender is AuditLog:
        return
    if instance.pk:
        try:
            old = sender.objects.get(pk=instance.pk)
            instance._audit_old_values = _field_values(old)
        except sender.DoesNotExist:
            instance._audit_old_values = None
    else:
        instance._audit_old_values = None


@receiver(post_save)
def record_create_or_update(sender, instance, created, **kwargs):
    if sender._meta.app_label != "school" or sender is AuditLog:
        return
    current = _field_values(instance)
    old = getattr(instance, "_audit_old_values", None)
    if created or old is None:
        changes = {key: {"new": value} for key, value in current.items()}
        _write_log(instance, "CREATE", changes)
    else:
        changes = {key: {"old": old.get(key), "new": value}
                   for key, value in current.items() if old.get(key) != value}
        if changes:
            _write_log(instance, "UPDATE", changes)
    if hasattr(instance, "_audit_old_values"):
        delattr(instance, "_audit_old_values")


@receiver(pre_delete)
def record_delete(sender, instance, **kwargs):
    if sender._meta.app_label != "school" or sender is AuditLog:
        return
    changes = {key: {"old": value} for key, value in _field_values(instance).items()}
    _write_log(instance, "DELETE", changes)
