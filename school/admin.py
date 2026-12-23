from django.contrib import admin
from .models import *

@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin): list_display = ("name", "annual_fee")

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("admission_number", "first_name", "last_name", "school_class", "guardian_phone", "active")
    list_filter = ("school_class", "gender", "active")
    search_fields = ("admission_number", "first_name", "last_name", "guardian_name")

@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin): list_display = ("name", "is_current")

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin): search_fields = ("name",)

class ResultInline(admin.TabularInline):
    model = Result
    extra = 0

@admin.register(Examination)
class ExaminationAdmin(admin.ModelAdmin):
    list_display = ("name", "academic_year", "term", "school_class", "date")
    list_filter = ("academic_year", "term", "school_class")
    inlines = [ResultInline]

@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ("student", "examination", "subject", "marks")
    list_filter = ("examination", "subject")
    search_fields = ("student__admission_number", "student__first_name", "student__last_name")

class PaymentInline(admin.TabularInline):
    model = FeePayment
    extra = 0

@admin.register(FeeCharge)
class FeeChargeAdmin(admin.ModelAdmin):
    list_display = ("student", "academic_year", "amount_due", "paid", "balance")
    list_filter = ("academic_year", "student__school_class")
    search_fields = ("student__admission_number", "student__first_name", "student__last_name")
    inlines = [PaymentInline]
    @admin.display(description="Paid")
    def paid(self, obj): return obj.amount_paid
    @admin.display(description="Balance")
    def balance(self, obj): return obj.balance

@admin.register(FeePayment)
class FeePaymentAdmin(admin.ModelAdmin):
    list_display = ("charge", "amount", "payment_date", "method", "reference")
    list_filter = ("method", "payment_date")

from .models import UserProfile, TeacherClassAssignment, ParentStudentLink
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "phone")
    list_filter = ("role",)
    search_fields = ("user__username", "user__first_name", "user__last_name")

@admin.register(TeacherClassAssignment)
class TeacherClassAssignmentAdmin(admin.ModelAdmin):
    list_display = ("teacher", "school_class", "subject")
    list_filter = ("school_class", "subject")

@admin.register(ParentStudentLink)
class ParentStudentLinkAdmin(admin.ModelAdmin):
    list_display = ("parent", "student", "relationship")
    search_fields = ("parent__username", "student__admission_number", "student__first_name", "student__last_name")


from .models import ExpenseCategory, Expense, InventoryCategory, InventoryItem, InventoryMovement

@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    search_fields = ("name",)

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("expense_date", "description", "category", "amount", "paid_to", "payment_method", "authorized_by")
    list_filter = ("category", "payment_method", "expense_date")
    search_fields = ("description", "paid_to", "reference")
    date_hierarchy = "expense_date"

@admin.register(InventoryCategory)
class InventoryCategoryAdmin(admin.ModelAdmin):
    search_fields = ("name",)

@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ("sku", "name", "category", "quantity_on_hand", "unit", "reorder_level", "location", "is_fixed_asset")
    list_filter = ("category", "is_fixed_asset", "active")
    search_fields = ("sku", "name", "serial_number")
    readonly_fields = ("quantity_on_hand",)

@admin.register(InventoryMovement)
class InventoryMovementAdmin(admin.ModelAdmin):
    list_display = ("movement_date", "item", "movement_type", "quantity", "reference", "issued_to", "recorded_by")
    list_filter = ("movement_type", "movement_date", "item__category")
    search_fields = ("item__name", "item__sku", "reference", "issued_to")
    readonly_fields = ("created_at",)
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


from .models import OtherIncomeCategory, OtherIncome, PurchaseOrder, PurchaseOrderLine
@admin.register(OtherIncomeCategory)
class OtherIncomeCategoryAdmin(admin.ModelAdmin):
    search_fields = ("name",)
    
@admin.register(OtherIncome)
class OtherIncomeAdmin(admin.ModelAdmin):
    list_display = ("income_date", "description", "category", "amount", "received_from", "payment_method")
    list_filter = ("category", "payment_method", "income_date")
    search_fields = ("description", "received_from", "reference")

class PurchaseOrderLineInline(admin.TabularInline):
    model = PurchaseOrderLine
    extra = 0
    readonly_fields = ("received_quantity",)

@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("po_number", "supplier", "order_date", "status", "created_by", "approved_by", "received_date")
    list_filter = ("status", "order_date")
    search_fields = ("po_number", "supplier")
    inlines = [PurchaseOrderLineInline]
    readonly_fields = ("po_number", "created_at", "received_date")

@admin.register(PurchaseOrderLine)
class PurchaseOrderLineAdmin(admin.ModelAdmin):
    list_display = ("purchase_order", "item", "quantity", "received_quantity", "unit_cost")
    readonly_fields = ("received_quantity",)

from .models import AuditLog

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "actor_username", "action", "model_name", "object_repr", "ip_address")
    list_filter = ("action", "model_name", "timestamp")
    search_fields = ("actor_username", "object_repr", "object_id")
    readonly_fields = tuple(field.name for field in AuditLog._meta.fields)
    date_hierarchy = "timestamp"

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False