
from django import forms
from .models import Subscription, MonthlyBudget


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

# LAB 8: MONTHLY BUDGET FORM

from .models import MonthlyBudget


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
