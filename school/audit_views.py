from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render
from .models import AuditLog
from .views import role_required


@role_required("HEADTEACHER","MANAGER")
def audit_log_list(request):
    entries = AuditLog.objects.select_related("actor").all()
    action = request.GET.get("action", "")
    model = request.GET.get("model", "")
    query = request.GET.get("q", "").strip()
    if action in {"CREATE", "UPDATE", "DELETE"}:
        entries = entries.filter(action=action)
    if model:
        entries = entries.filter(model_name=model)
    if query:
        entries = entries.filter(
            Q(actor_username__icontains=query) |
            Q(object_repr__icontains=query) |
            Q(model_name__icontains=query) |
            Q(object_id__icontains=query)
        )
    model_names = AuditLog.objects.order_by("model_name").values_list("model_name", flat=True).distinct()
    page = Paginator(entries, 30).get_page(request.GET.get("page"))
    return render(request, "school/audit_log.html", {
        "page_obj": page,
        "action_filter": action,
        "model_filter": model,
        "query": query,
        "model_names": model_names,
    })
