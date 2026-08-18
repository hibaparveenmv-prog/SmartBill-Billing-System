from django import forms

from .models import Expense, Customer, Product, Invoice, ProfitLoss

class CustomerForm(forms.ModelForm):
 
    class Meta:

        model = Customer

        fields = "__all__"
        
class ExpenseForm(forms.ModelForm):

    class Meta:

        model = Expense

        fields = "__all__"
        
        widgets = {
            "expense_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }                
        
class ProfitLossForm(forms.ModelForm):

    class Meta:
        model = ProfitLoss
        fields = "__all__"

        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
        }       