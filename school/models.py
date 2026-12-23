from django.db import models
from django.db.models import Sum
from decimal import Decimal

class SchoolClass(models.Model):
    name = models.CharField(max_length=40, unique=True)  # e.g. Standard One
    annual_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    def __str__(self): return self.name
    class Meta: ordering = ["name"]

class Student(models.Model):
    GENDER = [("M", "Male"), ("F", "Female")]
    admission_number = models.CharField(max_length=30, unique=True)
    first_name = models.CharField(max_length=80)
    middle_name = models.CharField(max_length=80, blank=True)
    last_name = models.CharField(max_length=80)
    gender = models.CharField(max_length=1, choices=GENDER)
    date_of_birth = models.DateField(null=True, blank=True)
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="students")
    guardian_name = models.CharField(max_length=150, blank=True)
    guardian_phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    enrolled_on = models.DateField(auto_now_add=True)
    active = models.BooleanField(default=True)
    def __str__(self): return f"{self.admission_number} - {self.first_name} {self.last_name}"

class AcademicYear(models.Model):
    name = models.CharField(max_length=20, unique=True)  # e.g. 2026
    is_current = models.BooleanField(default=False)
    def save(self, *args, **kwargs):
        if self.is_current:
            AcademicYear.objects.exclude(pk=self.pk).update(is_current=False)
        super().save(*args, **kwargs)
    def __str__(self): return self.name

class Subject(models.Model):
    name = models.CharField(max_length=80, unique=True)
    def __str__(self): return self.name

class Examination(models.Model):
    TERM_CHOICES = [("1", "Term 1"), ("2", "Term 2"), ("3", "Term 3"), ("4", "Term 4")]
    name = models.CharField(max_length=100)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT)
    term = models.CharField(max_length=1, choices=TERM_CHOICES)
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT)
    date = models.DateField(null=True, blank=True)
    def __str__(self): return f"{self.name} - {self.school_class} ({self.academic_year})"

class Result(models.Model):
    examination = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name="results")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="results")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT)
    marks = models.DecimalField(max_digits=5, decimal_places=2)
    remarks = models.CharField(max_length=200, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["examination", "student", "subject"], name="unique_student_exam_subject")]
        ordering = ["student__last_name", "subject__name"]
    def __str__(self): return f"{self.student} / {self.subject}: {self.marks}"
    @property
    def grade(self):
        m = float(self.marks)
        if m >= 81: return "A"
        if m >= 61: return "B"
        if m >= 41: return "C"
        if m >= 21: return "D"
        return "E"

class FeeCharge(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="fee_charges")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT)
    amount_due = models.DecimalField(max_digits=12, decimal_places=2)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["student", "academic_year"], name="unique_student_year_fee")]
    @property
    def amount_paid(self):
        return self.payments.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    @property
    def balance(self): return self.amount_due - self.amount_paid
    def __str__(self): return f"{self.student} - {self.academic_year}"

class FeePayment(models.Model):
    METHODS = [("Cash", "Cash"), ("Bank", "Bank"), ("Mobile Money", "Mobile Money"), ("Other", "Other")]
    charge = models.ForeignKey(FeeCharge, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_date = models.DateField()
    method = models.CharField(max_length=20, choices=METHODS, default="Cash")
    reference = models.CharField(max_length=80, blank=True)
    received_by = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    def __str__(self): return f"{self.charge.student} - {self.amount} on {self.payment_date}"

from django.contrib.auth.models import User

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ("Director", "Director"),
        ("MANAGER", "Manager"), ("HEADTEACHER", "Headteacher") ,
        ("ACADEMICIAN", "Academic Teacher"), ("TEACHER", "Teacher"),
        ("BURSAR", "Bursar / Accountant"),("STOREKEEPER", "Storekeeper") , ("PARENT", "Parent"),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="school_profile")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    phone = models.CharField(max_length=30, blank=True)
    def __str__(self): return f"{self.user.username} — {self.get_role_display()}"

class TeacherClassAssignment(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name="class_assignments")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="teacher_assignments")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, null=True, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["teacher", "school_class", "subject"], name="unique_teacher_class_subject")]
    def __str__(self): return f"{self.teacher} — {self.school_class} — {self.subject or 'All subjects'}"

class ParentStudentLink(models.Model):
    parent = models.ForeignKey(User, on_delete=models.CASCADE, related_name="children_links")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="parent_links")
    relationship = models.CharField(max_length=40, blank=True, default="Parent/Guardian")
    class Meta:
        constraints = [models.UniqueConstraint(fields=["parent", "student"], name="unique_parent_student_link")]
    def __str__(self): return f"{self.parent} — {self.student}"

class ExpenseCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=200, blank=True)
    def __str__(self): return self.name
    class Meta: ordering = ["name"]

class Expense(models.Model):
    METHODS = [("Cash", "Cash"), ("Bank", "Bank"), ("Mobile Money", "Mobile Money"), ("Cheque", "Cheque"), ("Other", "Other")]
    category = models.ForeignKey(ExpenseCategory, on_delete=models.PROTECT, related_name="expenses")
    expense_date = models.DateField()
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid_to = models.CharField(max_length=150, blank=True, help_text="Supplier or person paid")
    payment_method = models.CharField(max_length=20, choices=METHODS, default="Cash")
    reference = models.CharField(max_length=100, blank=True)
    authorized_by = models.CharField(max_length=120, blank=True)
    recorded_by = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)
    receipt = models.FileField(upload_to="expense_receipts/%Y/%m/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"{self.expense_date} — {self.description} — {self.amount}"
    class Meta: ordering = ["-expense_date", "-id"]

class InventoryCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=200, blank=True)
    def __str__(self): return self.name
    class Meta: ordering = ["name"]

class InventoryItem(models.Model):
    name = models.CharField(max_length=120)
    sku = models.CharField(max_length=50, unique=True)
    category = models.ForeignKey(InventoryCategory, on_delete=models.PROTECT, related_name="items")
    description = models.TextField(blank=True)
    unit = models.CharField(max_length=30, default="piece", help_text="e.g. piece, box, ream, litre")
    quantity_on_hand = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    reorder_level = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    location = models.CharField(max_length=120, blank=True)
    is_fixed_asset = models.BooleanField(default=False)
    serial_number = models.CharField(max_length=100, blank=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"{self.sku} — {self.name}"
    @property
    def stock_value(self): return self.quantity_on_hand * self.unit_cost
    @property
    def is_low_stock(self): return self.quantity_on_hand <= self.reorder_level
    class Meta: ordering = ["name"]

class InventoryMovement(models.Model):
    TYPES = [("RECEIVE", "Stock received"), ("ISSUE", "Stock issued"), ("ADJUST", "Stock adjustment")]
    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT, related_name="movements")
    movement_type = models.CharField(max_length=10, choices=TYPES)
    quantity = models.DecimalField(max_digits=12, decimal_places=2, help_text="For adjustment, enter the signed change (e.g. -2 or 5).")
    movement_date = models.DateField()
    reference = models.CharField(max_length=100, blank=True)
    issued_to = models.CharField(max_length=150, blank=True)
    notes = models.TextField(blank=True)
    recorded_by = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"{self.get_movement_type_display()} — {self.item} — {self.quantity}"
    def save(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        from django.db import transaction
        if self.pk:
            raise ValidationError("Stock movements are audit records and cannot be edited. Record a correcting movement instead.")
        if self.quantity <= 0 and self.movement_type != "ADJUST":
            raise ValidationError("Received and issued quantities must be greater than zero.")
        if self.movement_type == "ADJUST" and self.quantity == 0:
            raise ValidationError("An adjustment cannot be zero.")
        with transaction.atomic():
            item = InventoryItem.objects.select_for_update().get(pk=self.item_id)
            delta = self.quantity if self.movement_type in ("RECEIVE", "ADJUST") else -self.quantity
            if item.quantity_on_hand + delta < 0:
                raise ValidationError(f"Insufficient stock. Available: {item.quantity_on_hand} {item.unit}.")
            super().save(*args, **kwargs)
            item.quantity_on_hand += delta
            item.save(update_fields=["quantity_on_hand"])
    def delete(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        raise ValidationError("Stock movements cannot be deleted. Record a correcting movement instead.")
    class Meta: ordering = ["-movement_date", "-id"]


class OtherIncomeCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=200, blank=True)
    def __str__(self): return self.name
    class Meta: ordering = ["name"]

class OtherIncome(models.Model):
    METHODS = [("Cash", "Cash"), ("Bank", "Bank"), ("Mobile Money", "Mobile Money"), ("Cheque", "Cheque"), ("Other", "Other")]
    category = models.ForeignKey(OtherIncomeCategory, on_delete=models.PROTECT, related_name="income_entries")
    income_date = models.DateField()
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    received_from = models.CharField(max_length=150, blank=True)
    payment_method = models.CharField(max_length=20, choices=METHODS, default="Cash")
    reference = models.CharField(max_length=100, blank=True)
    recorded_by = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return f"{self.income_date} — {self.description} — {self.amount}"
    class Meta: ordering = ["-income_date", "-id"]

class PurchaseOrder(models.Model):
    STATUSES = [("DRAFT", "Draft"), ("APPROVED", "Approved"), ("RECEIVED", "Received"), ("CANCELLED", "Cancelled")]
    po_number = models.CharField(max_length=30, unique=True, blank=True)
    supplier = models.CharField(max_length=150)
    order_date = models.DateField()
    expected_delivery = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=STATUSES, default="DRAFT")
    notes = models.TextField(blank=True)
    created_by = models.CharField(max_length=120, blank=True)
    approved_by = models.CharField(max_length=120, blank=True)
    received_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def save(self, *args, **kwargs):
        if not self.po_number:
            from uuid import uuid4
            self.po_number = f"PO-{self.order_date.year}-{uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)
    @property
    def total_amount(self):
        return sum((line.quantity * line.unit_cost for line in self.lines.all()), Decimal("0.00"))
    @property
    def received_amount(self):
        return sum((line.received_quantity * line.unit_cost for line in self.lines.all()), Decimal("0.00"))
    def __str__(self): return self.po_number
    class Meta: ordering = ["-order_date", "-id"]

class PurchaseOrderLine(models.Model):
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT, related_name="purchase_lines")
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    received_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0, editable=False)
    @property
    def line_total(self): return self.quantity * self.unit_cost
    @property
    def outstanding_quantity(self): return self.quantity - self.received_quantity
    def __str__(self): return f"{self.purchase_order} — {self.item}"
    def clean(self):
        from django.core.exceptions import ValidationError
        errors = {}
        if self.quantity is not None and self.quantity <= 0:
            errors["quantity"] = "Ordered quantity must be greater than zero."
        if self.unit_cost is not None and self.unit_cost < 0:
            errors["unit_cost"] = "Unit cost cannot be negative."
        if errors: raise ValidationError(errors)
    class Meta: ordering = ["id"]


class AuditLog(models.Model):
    """Append-only record of important changes made in the school system."""
    ACTIONS = [("CREATE", "Created"), ("UPDATE", "Updated"), ("DELETE", "Deleted")]
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    actor = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="school_audit_events")
    actor_username = models.CharField(max_length=150, blank=True)
    action = models.CharField(max_length=10, choices=ACTIONS, db_index=True)
    model_name = models.CharField(max_length=100, db_index=True)
    object_id = models.CharField(max_length=100, blank=True, db_index=True)
    object_repr = models.CharField(max_length=255, blank=True)
    changes = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    request_path = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-timestamp", "-id"]
        verbose_name = "Audit log entry"
        verbose_name_plural = "Audit log entries"

    def __str__(self):
        return f"{self.timestamp:%Y-%m-%d %H:%M} — {self.actor_username or 'System'} — {self.action} {self.model_name}"

    def save(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        if self.pk:
            raise ValidationError("Audit entries cannot be edited.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        raise ValidationError("Audit entries cannot be deleted.")