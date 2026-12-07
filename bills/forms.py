
from django import forms
from .models import Subscription, MonthlyBudget, Income


# SUBSCRIPTION FORM

class SubscriptionForm(forms.ModelForm):

    class Meta:
        model = Subscription

        fields = [
            'name',
            'category',
            'amount',
            'frequency',
            'next_renewal',
        ]

        widgets = {
            'next_renewal': forms.DateInput(
                attrs={'type': 'date'}
            ),
        }


# MONTHLY BUDGET FORM

class MonthlyBudgetForm(forms.ModelForm):

    class Meta:
        model = MonthlyBudget

        fields = [
            'month',
            'year',
            'amount',
        ]

        widgets = {
            'month': forms.Select(),

            'year': forms.NumberInput(
                attrs={
                    'min': 2026,
                    'max': 2100,
                    'placeholder': 'Enter year'
                }
            ),

            'amount': forms.NumberInput(
                attrs={
                    'step': '0.01',
                    'min': '1',
                    'placeholder': 'Enter monthly budget'
                }
            ),
        }


# NEW FEATURE: INCOME FORM

class IncomeForm(forms.ModelForm):

    class Meta:
        model = Income

        fields = [
            'source',
            'category',
            'amount',
            'date',
            'description',
        ]

        widgets = {
            'source': forms.TextInput(
                attrs={
                    'placeholder': 'e.g. Monthly Salary'
                }
            ),

            'amount': forms.NumberInput(
                attrs={
                    'step': '0.01',
                    'min': '0.01',
                    'placeholder': 'Enter income amount'
                }
            ),

            'date': forms.DateInput(
                attrs={'type': 'date'}
            ),

            'description': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'Optional notes'
                }
            ),
        }
