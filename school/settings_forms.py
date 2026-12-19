"""Bootstrap-styled forms used by the Settings CRUD screens."""
from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from .models import (
    AcademicYear, Examination, ExpenseCategory, InventoryCategory,
    OtherIncomeCategory, SchoolClass, TeacherClassAssignment, UserProfile,
)


class BootstrapModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            widget = field.widget
            existing = widget.attrs.get("class", "")
            if isinstance(widget, (forms.Select, forms.SelectMultiple)):
                css_class = "form-select"
            elif isinstance(widget, forms.CheckboxInput):
                css_class = "form-check-input"
            else:
                css_class = "form-control"
            widget.attrs["class"] = f"{existing} {css_class}".strip()
            if isinstance(widget, forms.DateInput):
                widget.attrs.setdefault("type", "date")
            if field.required:
                widget.attrs.setdefault("required", "required")


class SchoolClassForm(BootstrapModelForm):
    class Meta:
        model = SchoolClass
        fields = ["name", "annual_fee"]
        widgets = {"annual_fee": forms.NumberInput(attrs={"min": "0", "step": "0.01"})}


class ExpenseCategoryForm(BootstrapModelForm):
    class Meta:
        model = ExpenseCategory
        fields = ["name", "description"]


class InventoryCategoryForm(BootstrapModelForm):
    class Meta:
        model = InventoryCategory
        fields = ["name", "description"]


class OtherIncomeCategoryForm(BootstrapModelForm):
    class Meta:
        model = OtherIncomeCategory
        fields = ["name", "description"]


class TeacherClassAssignmentForm(BootstrapModelForm):
    class Meta:
        model = TeacherClassAssignment
        fields = ["teacher", "school_class", "subject"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["teacher"].queryset = User.objects.filter(school_profile__role="TEACHER").order_by("username")
        self.fields["subject"].required = False
        self.fields["subject"].help_text = "Leave blank if this teacher is responsible for all subjects in the class."


class ExaminationForm(BootstrapModelForm):
    class Meta:
        model = Examination
        fields = ["name", "academic_year", "term", "school_class", "date"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}


class AcademicYearForm(BootstrapModelForm):
    class Meta:
        model = AcademicYear
        fields = ["name", "is_current"]


class UserForm(BootstrapModelForm):
    ROLE_CHOICES = UserProfile.ROLE_CHOICES
    role = forms.ChoiceField(choices=ROLE_CHOICES)
    phone = forms.CharField(max_length=30, required=False)
    password1 = forms.CharField(
        label="Password", required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="Required for a new account. Leave blank when editing to keep the current password.",
    )
    password2 = forms.CharField(
        label="Confirm password", required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            profile = getattr(self.instance, "school_profile", None)
            if profile:
                self.fields["role"].initial = profile.role
                self.fields["phone"].initial = profile.phone
        else:
            self.fields["password1"].required = True
            self.fields["password2"].required = True

    def clean(self):
        cleaned = super().clean()
        password1, password2 = cleaned.get("password1"), cleaned.get("password2")
        if password1 or password2:
            if password1 != password2:
                self.add_error("password2", "The passwords do not match.")
            elif len(password1 or "") < 8:
                self.add_error("password1", "Use at least 8 characters for the password.")
        elif not self.instance.pk:
            self.add_error("password1", "A password is required for a new user.")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get("password1")
        if password:
            user.set_password(password)
        elif not user.pk:
            user.set_unusable_password()
        if commit:
            user.save()
            profile, _created = UserProfile.objects.get_or_create(user=user)
            profile.role = self.cleaned_data["role"]
            profile.phone = self.cleaned_data.get("phone", "")
            profile.save()
        return user


class UserProfileForm(BootstrapModelForm):
    class Meta:
        model = UserProfile
        fields = ["user", "role", "phone"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["user"].queryset = User.objects.order_by("username")


