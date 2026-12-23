from django.urls import path
from . import views
from . import settings_views
from . import audit_views
urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("audit-log/", audit_views.audit_log_list, name="audit_log"),
    path("settings/", settings_views.settings_home, name="settings_home"),
    path("settings/<slug:model_key>/", settings_views.settings_list, name="settings_list"),
    path("settings/<slug:model_key>/add/", settings_views.settings_create, name="settings_create"),
    path("settings/<slug:model_key>/<int:pk>/edit/", settings_views.settings_update, name="settings_update"),
    path("students/", views.student_list, name="student_list"),
    path("students/add/", views.student_add, name="student_add"),
    path("students/<int:student_id>/", views.student_detail, name="student_detail"),
    path("fees/", views.fee_report, name="fee_report"),
    path("fees/charge/", views.create_fee_charges, name="create_fee_charges"),
    path("fees/<int:charge_id>/pay/", views.record_payment, name="record_payment"),
    path("finance/", views.finance_dashboard, name="finance_dashboard"),
    path("income/", views.other_income_list, name="other_income_list"),
    path("income/add/", views.other_income_add, name="other_income_add"),
    path("procurement/", views.purchase_order_list, name="purchase_order_list"),
    path("procurement/add/", views.purchase_order_add, name="purchase_order_add"),
    path("procurement/<int:order_id>/approve/", views.purchase_order_approve, name="purchase_order_approve"),
    path("procurement/<int:order_id>/receive/", views.purchase_order_receive, name="purchase_order_receive"),
    path("expenses/", views.expense_list, name="expense_list"),
    path("expenses/add/", views.expense_add, name="expense_add"),
    path("inventory/", views.inventory_list, name="inventory_list"),
    path("inventory/add/", views.inventory_item_add, name="inventory_item_add"),
    path("inventory/movement/add/", views.inventory_movement_add, name="inventory_movement_add"),
    path("inventory/<int:item_id>/movements/", views.inventory_movements, name="inventory_movements"),
    path("results/", views.results_report, name="results_report"),
    path("results/examination/<int:exam_id>/enter/", views.enter_result, name="enter_result"),
    path("results/examination/<int:exam_id>/", views.examination_report, name="examination_report"),
]
