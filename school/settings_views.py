"""Role-protected CRUD screens for the school's configuration records."""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from .settings_forms import (
    AcademicYearForm, ExaminationForm, ExpenseCategoryForm,
    InventoryCategoryForm, OtherIncomeCategoryForm, SchoolClassForm,
    TeacherClassAssignmentForm, UserForm, UserProfileForm,
)
from .models import (
    AcademicYear, Examination, ExpenseCategory, InventoryCategory,
    OtherIncomeCategory, SchoolClass, TeacherClassAssignment, User, UserProfile,
)
from .views import role_required


SETTINGS_MODELS = {
    "school-classes": {
        "model": SchoolClass, "form": SchoolClassForm,
        "title": "School classes", "singular": "school class",
        "fields": [("Class", "name"), ("Annual fee (TSh)", "annual_fee")],
    },
    "expense-categories": {
        "model": ExpenseCategory, "form": ExpenseCategoryForm,
        "title": "Expense categories", "singular": "expense category",
        "fields": [("Category", "name"), ("Description", "description")],
    },
    "inventory-categories": {
        "model": InventoryCategory, "form": InventoryCategoryForm,
        "title": "Inventory categories", "singular": "inventory category",
        "fields": [("Category", "name"), ("Description", "description")],
    },
    "other-income-categories": {
        "model": OtherIncomeCategory, "form": OtherIncomeCategoryForm,
        "title": "Other income categories", "singular": "other income category",
        "fields": [("Category", "name"), ("Description", "description")],
    },
    "teacher-assignments": {
        "model": TeacherClassAssignment, "form": TeacherClassAssignmentForm,
        "title": "Teacher class assignments", "singular": "teacher assignment",
        "fields": [("Teacher", "teacher"), ("Class", "school_class"), ("Subject", "subject")],
    },
    "examinations": {
        "model": Examination, "form": ExaminationForm,
        "title": "Examinations", "singular": "examination",
        "fields": [("Examination", "name"), ("Academic year", "academic_year"), ("Term", "get_term_display"), ("Class", "school_class"), ("Date", "date")],
    },
    "academic-years": {
        "model": AcademicYear, "form": AcademicYearForm,
        "title": "Academic years", "singular": "academic year",
        "fields": [("Year", "name"), ("Current year", "is_current")],
    },
    "users": {
        "model": User, "form": UserForm,
        "title": "System users", "singular": "system user",
        "fields": [("Username", "username"), ("Full name", "get_full_name"), ("Email", "email"), ("Role", "school_profile.get_role_display"), ("Active", "is_active")],
    },
    "user-profiles": {
        "model": UserProfile, "form": UserProfileForm,
        "title": "User profiles", "singular": "user profile",
        "fields": [("User", "user"), ("Role", "get_role_display"), ("Phone", "phone")],
    },
}


def _get_config(model_key):
    return SETTINGS_MODELS.get(model_key)


def _field_value(obj, path):
    value = obj
    for part in path.split("."):
        try:
            value = getattr(value, part)
        except Exception:
            return "—"
        if callable(value):
            value = value()
        if value is None or value == "":
            return "—"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return value


@role_required("HEADTEACHER", "BURSAR")
def settings_home(request):
    sections = [
        ("school-classes", "School classes", "Manage classes and annual fee rates."),
        ("academic-years", "Academic years", "Set the current academic year."),
        ("examinations", "Examinations", "Configure class examinations and terms."),
        ("expense-categories", "Expense categories", "Organise school expenditure."),
        ("inventory-categories", "Inventory categories", "Organise stock and assets."),
        ("other-income-categories", "Other income categories", "Classify non-fee income."),
        ("teacher-assignments", "Teacher assignments", "Assign teachers to classes and subjects."),
        ("users", "System users", "Create and manage staff and parent login accounts."),
        ("user-profiles", "User profiles", "Manage roles and contact details."),
    ]
    return render(request, "school/settings/home.html", {"sections": sections})


@role_required("HEADTEACHER", "BURSAR")
def settings_list(request, model_key):
    config = _get_config(model_key)
    if not config:
        return redirect("settings_home")
    objects = config["model"].objects.all()
    rows = [{
        "object": obj,
        "cells": [_field_value(obj, field_name) for _label, field_name in config["fields"]],
    } for obj in objects]
    return render(request, "school/settings/list.html", {
        "model_key": model_key,
        "title": config["title"],
        "columns": [label for label, _field in config["fields"]],
        "rows": rows,
        "singular": config["singular"],
    })


@role_required("HEADTEACHER", "BURSAR")
def settings_create(request, model_key):
    config = _get_config(model_key)
    if not config:
        return redirect("settings_home")
    form = config["form"](request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, f"{config['singular'].capitalize()} created successfully.")
        return redirect("settings_list", model_key=model_key)
    return render(request, "school/settings/form.html", {
        "form": form, "title": f"Add {config['singular']}",
        "model_key": model_key, "submit_label": "Create",
    })


@role_required("HEADTEACHER", "BURSAR")
def settings_update(request, model_key, pk):
    config = _get_config(model_key)
    if not config:
        return redirect("settings_home")
    obj = get_object_or_404(config["model"], pk=pk)
    form = config["form"](request.POST or None, instance=obj)
    if form.is_valid():
        form.save()
        messages.success(request, f"{config['singular'].capitalize()} updated successfully.")
        return redirect("settings_list", model_key=model_key)
    return render(request, "school/settings/form.html", {
        "form": form, "title": f"Update {config['singular']}",
        "model_key": model_key, "submit_label": "Save changes",
    })
