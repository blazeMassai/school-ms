from django import forms
from .models import Student, FeePayment, Result
class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ["admission_number","first_name","middle_name","last_name","gender","date_of_birth","school_class","guardian_name","guardian_phone","address","active"]
        widgets = {"date_of_birth": forms.DateInput(attrs={"type":"date"})}
class FeePaymentForm(forms.ModelForm):
    class Meta:
        model = FeePayment
        fields = ["amount","payment_date","method","reference","received_by","notes"]
        widgets = {"payment_date": forms.DateInput(attrs={"type":"date"})}
    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount <= 0: raise forms.ValidationError("Payment must be greater than zero.")
        return amount
class ResultForm(forms.ModelForm):
    class Meta:
        model = Result
        fields = ["student","subject","marks","remarks"]
    def clean_marks(self):
        value = self.cleaned_data["marks"]
        if value < 0 or value > 100: raise forms.ValidationError("Marks must be between 0 and 100.")
        return value



from .models import Expense, InventoryItem, InventoryMovement
class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["category", "expense_date", "description", "amount", "paid_to", "payment_method", "reference", "authorized_by", "recorded_by", "receipt", "notes"]
        widgets = {"expense_date": forms.DateInput(attrs={"type": "date"})}
    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount <= 0: raise forms.ValidationError("Expense amount must be greater than zero.")
        return amount

class InventoryItemForm(forms.ModelForm):
    class Meta:
        model = InventoryItem
        fields = ["name", "sku", "category", "description", "unit", "reorder_level", "unit_cost", "location", "is_fixed_asset", "serial_number", "active"]

class InventoryMovementForm(forms.ModelForm):
    class Meta:
        model = InventoryMovement
        fields = ["item", "movement_type", "quantity", "movement_date", "reference", "issued_to", "recorded_by", "notes"]
        widgets = {"movement_date": forms.DateInput(attrs={"type": "date"})}
    def clean(self):
        cleaned = super().clean()
        item, kind, quantity = cleaned.get("item"), cleaned.get("movement_type"), cleaned.get("quantity")
        if item and kind == "ISSUE" and quantity and quantity > item.quantity_on_hand:
            self.add_error("quantity", f"Only {item.quantity_on_hand} {item.unit} available.")
        if kind in ("RECEIVE", "ISSUE") and quantity is not None and quantity <= 0:
            self.add_error("quantity", "Quantity must be greater than zero.")
        if kind == "ADJUST" and quantity == 0:
            self.add_error("quantity", "Adjustment must not be zero.")
        return cleaned


from django.forms import inlineformset_factory
from .models import PurchaseOrder, PurchaseOrderLine, OtherIncome

class PurchaseOrderForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = ["supplier", "order_date", "expected_delivery", "notes"]
        widgets = {"order_date": forms.DateInput(attrs={"type": "date"}), "expected_delivery": forms.DateInput(attrs={"type": "date"})}

PurchaseOrderLineFormSet = inlineformset_factory(
    PurchaseOrder, PurchaseOrderLine,
    fields=["item", "quantity", "unit_cost"], extra=1, can_delete=True
)

class OtherIncomeForm(forms.ModelForm):
    class Meta:
        model = OtherIncome
        fields = ["category", "income_date", "description", "amount", "received_from", "payment_method", "reference", "recorded_by", "notes"]
        widgets = {"income_date": forms.DateInput(attrs={"type": "date"})}
    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount <= 0: raise forms.ValidationError("Income amount must be greater than zero.")
        return amount
