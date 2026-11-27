
from django.urls import path
from . import views

urlpatterns = [
    path('', views.bill_list, name='bill_list'),
    path('add/', views.bill_create, name='bill_create'),
    path('<int:bill_id>/edit/', views.bill_update, name='bill_update'),
    path('<int:bill_id>/delete/', views.bill_delete, name='bill_delete'),

    # LAB 7: SUBSCRIPTION TRACKER
    path('subscriptions/', views.subscription_list, name='subscription_list'),
    path('subscriptions/add/', views.subscription_create, name='subscription_create'),

    # Edit Subscription
    path(
        'subscriptions/<int:subscription_id>/edit/',
        views.subscription_update,
        name='subscription_update'
    ),
    path(
    'subscriptions/<int:subscription_id>/cancel/',
    views.subscription_cancel,
    name='subscription_cancel'
    ),
    path('budget/add/', views.budget_create, name='budget_create'),
    path('payment-calendar/', views.payment_calendar, name='payment_calendar'),
]
