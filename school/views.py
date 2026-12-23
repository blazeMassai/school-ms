from functools import wraps
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseForbidden
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from datetime import date
from decimal import Decimal
from .models import (Student, SchoolClass, AcademicYear, Examination, Result,
                     FeeCharge, FeePayment, UserProfile, TeacherClassAssignment, ParentStudentLink,
                     Expense, ExpenseCategory, InventoryItem, InventoryCategory, InventoryMovement,
                     PurchaseOrder, PurchaseOrderLine, OtherIncome, OtherIncomeCategory)
from .forms import (StudentForm, FeePaymentForm, ResultForm, ExpenseForm, InventoryItemForm,
                    InventoryMovementForm, PurchaseOrderForm, PurchaseOrderLineFormSet, OtherIncomeForm)

def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(request, *args, **kwargs):
            profile = getattr(request.user, "school_profile", None)
            if request.user.is_superuser or (profile and profile.role == "HEADTEACHER"):
                return view(request, *args, **kwargs)
            if not profile or profile.role not in roles:
                return HttpResponseForbidden("You do not have permission to access this page.")
            return view(request, *args, **kwargs)
        return wrapped
    return decorator

def dashboard(request):
    profile = getattr(request.user, "school_profile", None)
    if request.user.is_superuser or (profile and profile.role == "HEADTEACHER"):
        return headteacher_dashboard(request)
    if not profile:
        return render(request, "school/no_role.html")
    return {"TEACHER": teacher_dashboard, "BURSAR": bursar_dashboard, "PARENT": parent_dashboard}.get(profile.role, lambda r: render(r, "school/no_role.html"))(request)

@role_required("HEADTEACHER","MANAGER")
def headteacher_dashboard(request):
    year = AcademicYear.objects.filter(is_current=True).first()
    selected_year = int(year.name) if year and str(year.name).isdigit() else timezone.localdate().year
    start_date, end_date = date(selected_year, 1, 1), date(selected_year, 12, 31)
    charges = FeeCharge.objects.filter(academic_year=year) if year else FeeCharge.objects.none()
    fees_collected = FeePayment.objects.filter(payment_date__range=(start_date, end_date)).aggregate(total=Sum("amount"))["total"] or 0
    other_income = OtherIncome.objects.filter(income_date__range=(start_date, end_date)).aggregate(total=Sum("amount"))["total"] or 0
    expenses = Expense.objects.filter(expense_date__range=(start_date, end_date)).aggregate(total=Sum("amount"))["total"] or 0
    inventory_items = InventoryItem.objects.filter(active=True)
    inventory_value = sum((item.stock_value for item in inventory_items), start=0)
    total_income = fees_collected + other_income
    context = {
        "student_count": Student.objects.filter(active=True).count(), "class_count": SchoolClass.objects.count(),
        "year": year, "reporting_year": selected_year,
        "due": sum((c.amount_due for c in charges), start=0),
        "paid": sum((c.amount_paid for c in charges), start=0),
        "balance": sum((c.balance for c in charges), start=0),
        "fees_collected": fees_collected, "other_income": other_income,
        "total_income": total_income, "expense_total": expenses,
        "net_position": total_income - expenses,
        "inventory_count": inventory_items.count(),
        "inventory_value": inventory_value,
        "low_stock_count": sum(1 for item in inventory_items if item.is_low_stock),
        "purchase_orders_open": PurchaseOrder.objects.filter(status__in=["DRAFT", "APPROVED"]).count(),
        "recent_payments": FeePayment.objects.select_related("charge__student").order_by("-payment_date")[:8],
    }
    return render(request, "school/dashboard.html", context)

@role_required("TEACHER","MANAGER")
def teacher_dashboard(request):
    assignments = TeacherClassAssignment.objects.filter(teacher=request.user).select_related("school_class", "subject")
    class_ids = assignments.values_list("school_class_id", flat=True)
    exams = Examination.objects.filter(school_class_id__in=class_ids).select_related("school_class", "academic_year").distinct()
    return render(request, "school/teacher_dashboard.html", {"assignments": assignments, "exams": exams})

@role_required("BURSAR","MANAGER")
def bursar_dashboard(request):
    return render(request, "school/bursar_dashboard.html", {"charges": FeeCharge.objects.select_related("student", "academic_year").order_by("-academic_year__name")[:20], "payments": FeePayment.objects.select_related("charge__student").order_by("-payment_date")[:10]})

@role_required("PARENT","MANAGER")
def parent_dashboard(request):
    links = ParentStudentLink.objects.filter(parent=request.user).select_related("student", "student__school_class")
    children = []
    for link in links:
        student = link.student
        children.append({"student": student, "fees": student.fee_charges.select_related("academic_year").all(), "results": student.results.select_related("examination", "subject").order_by("-examination__date")[:20]})
    return render(request, "school/parent_dashboard.html", {"children": children})

@role_required("HEADTEACHER", "TEACHER","MANAGER", "BURSAR")
def student_list(request):
    students = Student.objects.select_related("school_class").all()
    profile = getattr(request.user, "school_profile", None)
    if profile and profile.role == "TEACHER":
        students = students.filter(school_class_id__in=TeacherClassAssignment.objects.filter(teacher=request.user).values("school_class_id"))
    class_id, q = request.GET.get("class"), request.GET.get("q", "")
    if class_id: students = students.filter(school_class_id=class_id)
    if q: students = students.filter(first_name__icontains=q) | students.filter(last_name__icontains=q) | students.filter(admission_number__icontains=q)
    return render(request, "school/student_list.html", {"students": students, "classes": SchoolClass.objects.all(), "selected_class": class_id, "q": q})


@login_required
def student_detail(request, student_id):
    """One-page student profile with role-aware access to personal, fee and result data."""
    student = get_object_or_404(
        Student.objects.select_related("school_class"), pk=student_id
    )
    profile = getattr(request.user, "school_profile", None)
    role = profile.role if profile else ("HEADTEACHER" if request.user.is_superuser else None)

    # Parents can only open profiles explicitly linked to their own account.
    if role == "PARENT":
        if not ParentStudentLink.objects.filter(parent=request.user, student=student).exists():
            return HttpResponseForbidden("You can only view profiles linked to your parent account.")
    elif role == "TEACHER":
        if not TeacherClassAssignment.objects.filter(
            teacher=request.user, school_class=student.school_class
        ).exists():
            return HttpResponseForbidden("This student is not in a class assigned to you.")
    elif role not in ("HEADTEACHER", "BURSAR") and not request.user.is_superuser:
        return HttpResponseForbidden("You do not have permission to view this student.")

    results = student.results.select_related(
        "examination", "examination__academic_year", "examination__school_class", "subject"
    ).order_by("-examination__academic_year__name", "-examination__date", "subject__name")

    # Teachers can see personal and academic information, but not confidential fee records.
    show_fees = role in ("HEADTEACHER", "BURSAR", "PARENT") or request.user.is_superuser
    charges = []
    total_due = total_paid = total_balance = Decimal("0.00")
    if show_fees:
        charges = list(
            student.fee_charges.select_related("academic_year")
            .prefetch_related("payments").order_by("-academic_year__name")
        )
        for charge in charges:
            charge.payment_history = charge.payments.all().order_by("-payment_date", "-id")
            total_due += charge.amount_due
            total_paid += charge.amount_paid
            total_balance += charge.balance

    result_count = results.count()
    result_average = None
    if result_count:
        result_average = sum((r.marks for r in results), Decimal("0.00")) / result_count

    return render(request, "school/student_detail.html", {
        "student": student,
        "results": results,
        "charges": charges,
        "show_fees": show_fees,
        "total_due": total_due,
        "total_paid": total_paid,
        "total_balance": total_balance,
        "result_count": result_count,
        "result_average": result_average,
    })


@role_required("HEADTEACHER","MANAGER", "BURSAR")
def student_add(request):
    form = StudentForm(request.POST or None)
    if form.is_valid(): form.save(); messages.success(request, "Student registered successfully."); return redirect("student_list")
    return render(request, "school/form.html", {"form": form, "heading": "Register student"})

@role_required("HEADTEACHER", "BURSAR","MANAGER")
def fee_report(request):
    charges = FeeCharge.objects.select_related("student", "student__school_class", "academic_year").prefetch_related("payments")
    year_id, class_id = request.GET.get("year"), request.GET.get("class")
    if year_id: charges = charges.filter(academic_year_id=year_id)
    if class_id: charges = charges.filter(student__school_class_id=class_id)
    return render(request, "school/fees.html", {"charges": charges, "years": AcademicYear.objects.all(), "classes": SchoolClass.objects.all(), "year_id": year_id, "class_id": class_id})

@role_required("HEADTEACHER", "BURSAR","MANAGER")
def create_fee_charges(request):
    if request.method != "POST": return redirect("fee_report")
    year = get_object_or_404(AcademicYear, pk=request.POST.get("year")); class_id = request.POST.get("school_class")
    students = Student.objects.filter(active=True)
    if class_id: students = students.filter(school_class_id=class_id)
    created = 0
    for student in students:
        _, made = FeeCharge.objects.get_or_create(student=student, academic_year=year, defaults={"amount_due": student.school_class.annual_fee})
        created += int(made)
    messages.success(request, f"Created {created} fee accounts. Existing accounts were left unchanged.")
    return redirect("fee_report")

@role_required("HEADTEACHER", "BURSAR","MANAGER")
def record_payment(request, charge_id):
    charge = get_object_or_404(FeeCharge, pk=charge_id); form = FeePaymentForm(request.POST or None)
    if form.is_valid():
        payment = form.save(commit=False); payment.charge = charge
        if payment.amount > charge.balance: form.add_error("amount", "Payment cannot exceed the outstanding balance.")
        else: payment.save(); messages.success(request, "Payment recorded."); return redirect("fee_report")
    return render(request, "school/form.html", {"form": form, "heading": f"Record payment — {charge.student}", "subheading": f"Balance: {charge.balance:,.2f}"})

@role_required("HEADTEACHER", "TEACHER","MANAGER")
def results_report(request):
    exams = Examination.objects.select_related("school_class", "academic_year").order_by("-academic_year__name", "-date")
    profile = getattr(request.user, "school_profile", None)
    if profile and profile.role == "TEACHER": exams = exams.filter(school_class_id__in=TeacherClassAssignment.objects.filter(teacher=request.user).values("school_class_id"))
    return render(request, "school/results.html", {"exams": exams})

@role_required("HEADTEACHER", "TEACHER","MANAGER")
def examination_report(request, exam_id):
    exam = get_object_or_404(Examination.objects.select_related("school_class", "academic_year"), pk=exam_id)
    profile = getattr(request.user, "school_profile", None)
    if profile and profile.role == "TEACHER" and not TeacherClassAssignment.objects.filter(teacher=request.user, school_class=exam.school_class).exists(): return HttpResponseForbidden("This class is not assigned to you.")
    rows = {}
    for result in exam.results.select_related("student", "subject"):
        row = rows.setdefault(result.student_id, {"student": result.student, "marks": [], "subjects": []})
        row["marks"].append(float(result.marks)); row["subjects"].append(result)
    report = []
    for row in rows.values():
        row["total"] = sum(row["marks"]); row["average"] = row["total"] / len(row["marks"]) if row["marks"] else 0
        row["grade"] = "A" if row["average"] >= 81 else "B" if row["average"] >= 61 else "C" if row["average"] >= 41 else "D" if row["average"] >= 21 else "E"
        report.append(row)
    report.sort(key=lambda x: x["total"], reverse=True)
    for i, row in enumerate(report, 1): row["position"] = i
    return render(request, "school/examination_report.html", {"exam": exam, "report": report})
    

@role_required("HEADTEACHER", "TEACHER","MANAGER")
def enter_result(request, exam_id):
    exam = get_object_or_404(Examination, pk=exam_id)
    profile = getattr(request.user, "school_profile", None)
    assignments = TeacherClassAssignment.objects.filter(teacher=request.user, school_class=exam.school_class)
    if profile and profile.role == "TEACHER" and not assignments.exists(): return HttpResponseForbidden("This class is not assigned to you.")
    form = ResultForm(request.POST or None)
    form.fields["student"].queryset = Student.objects.filter(school_class=exam.school_class, active=True)
    if profile and profile.role == "TEACHER":
        if not assignments.filter(subject__isnull=True).exists():
            allowed_subject_ids = assignments.exclude(subject__isnull=True).values_list("subject_id", flat=True)
            form.fields["subject"].queryset = form.fields["subject"].queryset.filter(id__in=allowed_subject_ids)
    if form.is_valid():
        result = form.save(commit=False); result.examination = exam
        Result.objects.update_or_create(examination=exam, student=result.student, subject=result.subject,
                                        defaults={"marks": result.marks, "remarks": result.remarks})
        messages.success(request, "Result saved. You can enter the next student or subject result."); return redirect("enter_result", exam_id=exam.id)
    return render(request, "school/form.html", {"form": form, "heading": f"Enter result — {exam}"})

# finance and inventory

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def finance_dashboard(request):
    year_value = request.GET.get("year", str(timezone.localdate().year))
    try: selected_year = int(year_value)
    except (TypeError, ValueError): selected_year = timezone.localdate().year
    start_date, end_date = date(selected_year, 1, 1), date(selected_year, 12, 31)
    fees = FeePayment.objects.filter(payment_date__range=(start_date, end_date)).aggregate(total=Sum("amount"))["total"] or 0
    other = OtherIncome.objects.filter(income_date__range=(start_date, end_date)).aggregate(total=Sum("amount"))["total"] or 0
    expenses = Expense.objects.filter(expense_date__range=(start_date, end_date)).aggregate(total=Sum("amount"))["total"] or 0
    purchases = PurchaseOrder.objects.filter(order_date__range=(start_date, end_date))
    return render(request, "school/finance_dashboard.html", {
        "reporting_year": selected_year, "fees": fees, "other_income": other,
        "total_income": fees + other, "expenses": expenses,
        "net_position": fees + other - expenses,
        "purchase_total": sum((po.received_amount for po in purchases), start=0),
        "recent_expenses": Expense.objects.filter(expense_date__range=(start_date, end_date)).order_by("-expense_date")[:10],
        "recent_income": OtherIncome.objects.filter(income_date__range=(start_date, end_date)).order_by("-income_date")[:10],
    })

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def other_income_list(request):
    entries = OtherIncome.objects.select_related("category")
    start, end = request.GET.get("start"), request.GET.get("end")
    if start: entries = entries.filter(income_date__gte=start)
    if end: entries = entries.filter(income_date__lte=end)
    total = entries.aggregate(total=Sum("amount"))["total"] or 0
    return render(request, "school/income.html", {"entries": entries, "categories": OtherIncomeCategory.objects.all(), "total": total, "start": start, "end": end})

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def other_income_add(request):
    for category_name in ["Donations", "Grants", "Transport", "Uniform Sales", "Other"]:
        OtherIncomeCategory.objects.get_or_create(name=category_name)
    form = OtherIncomeForm(request.POST or None)
    if form.is_valid():
        entry = form.save(commit=False)
        if not entry.recorded_by: entry.recorded_by = request.user.get_full_name() or request.user.username
        entry.save(); messages.success(request, "Other income recorded."); return redirect("other_income_list")
    return render(request, "school/form.html", {"form": form, "heading": "Record other school income"})

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def purchase_order_list(request):
    orders = PurchaseOrder.objects.prefetch_related("lines__item")
    status = request.GET.get("status")
    if status: orders = orders.filter(status=status)
    return render(request, "school/purchase_orders.html", {"orders": orders, "selected_status": status})

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def purchase_order_add(request):
    form = PurchaseOrderForm(request.POST or None)
    formset = PurchaseOrderLineFormSet(request.POST or None, prefix="lines")
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        active_lines = [f for f in formset.forms if f.cleaned_data and not f.cleaned_data.get("DELETE", False)]
        if not active_lines:
            messages.error(request, "Add at least one purchase item.")
        else:
            with transaction.atomic():
                order = form.save(commit=False)
                order.created_by = request.user.get_full_name() or request.user.username
                order.save()
                formset.instance = order
                formset.save()
            messages.success(request, f"Purchase order {order.po_number} created as a draft.")
            return redirect("purchase_order_list")
    return render(request, "school/purchase_order_form.html", {"form": form, "formset": formset})

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def purchase_order_approve(request, order_id):
    if request.method != "POST": return redirect("purchase_order_list")
    order = get_object_or_404(PurchaseOrder, pk=order_id)
    if order.status != "DRAFT":
        messages.error(request, "Only draft purchase orders can be approved.")
    elif not order.lines.exists():
        messages.error(request, "Add at least one item before approving this order.")
    else:
        order.status = "APPROVED"
        order.approved_by = request.user.get_full_name() or request.user.username
        order.save(update_fields=["status", "approved_by"])
        messages.success(request, f"{order.po_number} approved. It can now be received.")
    return redirect("purchase_order_list")

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def purchase_order_receive(request, order_id):
    if request.method != "POST": return redirect("purchase_order_list")
    from django.core.exceptions import ValidationError
    order = get_object_or_404(PurchaseOrder, pk=order_id)
    if order.status != "APPROVED":
        messages.error(request, "Only approved purchase orders can be received.")
        return redirect("purchase_order_list")
    try:
        with transaction.atomic():
            order = PurchaseOrder.objects.select_for_update().get(pk=order.pk)
            lines = list(order.lines.select_related("item"))
            received_total = 0
            for line in lines:
                remaining = line.quantity - line.received_quantity
                if remaining <= 0: continue
                item = line.item
                item.refresh_from_db(fields=["quantity_on_hand", "unit_cost"])
                old_quantity = item.quantity_on_hand
                old_cost = item.unit_cost
                InventoryMovement.objects.create(
                    item=item, movement_type="RECEIVE", quantity=remaining,
                    movement_date=timezone.localdate(), reference=order.po_number,
                    recorded_by=request.user.get_full_name() or request.user.username,
                    notes=f"Received against purchase order {order.po_number} from {order.supplier}."
                )
                item.refresh_from_db(fields=["quantity_on_hand", "unit_cost"])
                new_quantity = item.quantity_on_hand
                if new_quantity > 0:
                    item.unit_cost = ((old_quantity * old_cost) + (remaining * line.unit_cost)) / new_quantity
                    item.save(update_fields=["unit_cost"])
                line.received_quantity += remaining
                line.save(update_fields=["received_quantity"])
                received_total += remaining * line.unit_cost
            if received_total <= 0:
                raise ValidationError("There are no outstanding quantities to receive.")
            procurement_category, _ = ExpenseCategory.objects.get_or_create(name="Procurement")
            Expense.objects.create(
                category=procurement_category, expense_date=timezone.localdate(),
                description=f"Goods received — {order.po_number}", amount=received_total,
                paid_to=order.supplier, payment_method="Other", reference=order.po_number,
                authorized_by=order.approved_by, recorded_by=request.user.get_full_name() or request.user.username,
                notes="Automatically recorded from received purchase order. This records procurement cost, not proof of supplier payment.",
            )
            order.status = "RECEIVED"
            order.received_date = timezone.localdate()
            order.save(update_fields=["status", "received_date"])
        messages.success(request, f"{order.po_number} received. Inventory and procurement expense updated automatically.")
    except (ValidationError, ValueError) as exc:
        messages.error(request, str(exc))
    return redirect("purchase_order_list")

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def expense_list(request):
    expenses = Expense.objects.select_related("category")
    start, end, category_id = request.GET.get("start"), request.GET.get("end"), request.GET.get("category")
    if start: expenses = expenses.filter(expense_date__gte=start)
    if end: expenses = expenses.filter(expense_date__lte=end)
    if category_id: expenses = expenses.filter(category_id=category_id)
    total = expenses.aggregate(total=Sum("amount"))["total"] or 0
    return render(request, "school/expenses.html", {"expenses": expenses, "categories": ExpenseCategory.objects.all(), "total": total, "start": start, "end": end, "category_id": category_id})

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def expense_add(request):
    form = ExpenseForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        expense = form.save(commit=False)
        if not expense.recorded_by: expense.recorded_by = request.user.get_full_name() or request.user.username
        expense.save(); messages.success(request, "Expense recorded successfully."); return redirect("expense_list")
    return render(request, "school/form.html", {"form": form, "heading": "Record school expense"})

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def inventory_list(request):
    items = InventoryItem.objects.select_related("category").filter(active=True)
    category_id, q, low = request.GET.get("category"), request.GET.get("q", ""), request.GET.get("low")
    if category_id: items = items.filter(category_id=category_id)
    if q: items = items.filter(name__icontains=q) | items.filter(sku__icontains=q)
    if low: items = [item for item in items if item.is_low_stock]
    return render(request, "school/inventory.html", {"items": items, "categories": InventoryCategory.objects.all(), "category_id": category_id, "q": q, "low": low})

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def inventory_item_add(request):
    form = InventoryItemForm(request.POST or None)
    if form.is_valid(): form.save(); messages.success(request, "Inventory item created. Record an opening stock receipt to add quantities."); return redirect("inventory_list")
    return render(request, "school/form.html", {"form": form, "heading": "Add inventory item"})

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def inventory_movement_add(request):
    form = InventoryMovementForm(request.POST or None)
    if form.is_valid():
        movement = form.save(commit=False)
        if not movement.recorded_by: movement.recorded_by = request.user.get_full_name() or request.user.username
        try:
            movement.save()
        except Exception as exc:
            form.add_error(None, str(exc))
        else:
            messages.success(request, "Stock movement recorded and balance updated.")
            return redirect("inventory_list")
    return render(request, "school/form.html", {"form": form, "heading": "Record stock movement", "subheading": "Use RECEIVE for new stock, ISSUE for stock given out, or ADJUST for a signed correction."})

@role_required("HEADTEACHER", "BURSAR", "MANAGER")
def inventory_movements(request, item_id):
    item = get_object_or_404(InventoryItem, pk=item_id)
    movements = item.movements.all()
    return render(request, "school/inventory_movements.html", {"item": item, "movements": movements})
