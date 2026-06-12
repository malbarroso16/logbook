from django import forms


class TransactionImportForm(forms.Form):
    date = forms.DateField(input_formats=["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"])
    amount = forms.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    type = forms.ChoiceField(choices=[("income", "income"), ("expense", "expense")])
    category = forms.CharField(max_length=100)
    description = forms.CharField(max_length=500, required=False)
