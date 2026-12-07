import calendar
from datetime import date

from django.core.paginator import Paginator
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone

from .models import Bill, Subscription, MonthlyBudget, Income
from .forms import SubscriptionForm, MonthlyBudgetForm, IncomeForm


# LAB 4: HOME PAGE AND ADVANCED DASHBOARD

@login_required(login_url='login')
def home(request):

    bills = Bill.objects.filter(
        user=request.user
    ).order_by("-created_at")

    total_bills = bills.count()
    total_expenses = bills.aggregate(
        total=Sum('amount')
    )['total'] or 0

    paid_bills = bills.filter(status="Paid").count()
    unpaid_bills = bills.filter(status="Unpaid").count()

    today = timezone.localdate()

    total_income = Income.objects.filter(
        user=request.user
    ).aggregate(total=Sum('amount'))['total'] or 0

    # RECENT INCOME RECORDS
    recent_income = Income.objects.filter(
        user=request.user
    ).order_by('-date', '-created_at')[:5]

    # MONTHLY BUDGET CALCULATIONS
    monthly_budget = MonthlyBudget.objects.filter(
        user=request.user,
        month=today.month,
        year=today.year
    ).first()

    monthly_expenses = bills.filter(
        due_date__year=today.year,
        due_date__month=today.month
    ).aggregate(
        total=Sum('amount')
    )['total'] or 0

    if monthly_budget:
        budget_remaining = monthly_budget.amount - monthly_expenses
        budget_percentage = (
            float(monthly_expenses / monthly_budget.amount * 100)
            if monthly_budget.amount > 0 else 0
        )
    else:
        budget_remaining = 0
        budget_percentage = 0

    # UPCOMING SUBSCRIPTION RENEWALS
    subscriptions = Subscription.objects.filter(
        user=request.user,
        status='Active',
        next_renewal__gte=today,
        next_renewal__lte=today + timezone.timedelta(days=30)
    ).order_by('next_renewal')

    urgent_renewals = subscriptions.filter(
        next_renewal__lte=today + timezone.timedelta(days=7)
    )

    # MONTHLY EXPENSES FOR THE LAST 6 MONTHS
    monthly_data = bills.annotate(
        month=TruncMonth('due_date')
    ).values('month').annotate(
        total=Sum('amount')
    ).order_by('month')

    monthly_map = {
        (item['month'].year, item['month'].month): float(item['total'])
        for item in monthly_data
    }

    monthly_labels = []
    monthly_totals = []

    for offset in range(5, -1, -1):
        month_index = today.year * 12 + today.month - 1 - offset
        year = month_index // 12
        month = month_index % 12 + 1

        monthly_labels.append(
            timezone.datetime(year, month, 1).strftime('%b %Y')
        )
        monthly_totals.append(
            monthly_map.get((year, month), 0)
        )

    # CATEGORY-WISE EXPENSES
    category_data = bills.values(
        'category'
    ).annotate(
        total=Sum('amount')
    ).order_by('-total')

    category_labels = [
        item['category'] for item in category_data
    ]
    category_totals = [
        float(item['total']) for item in category_data
    ]

    # UPCOMING UNPAID BILLS
    upcoming_bills = bills.filter(
        status="Unpaid",
        due_date__gte=today
    ).order_by('due_date')[:5]

    overdue_bills = bills.filter(
        status="Unpaid",
        due_date__lt=today
    ).count()

    # DASHBOARD INFORMATION
    context = {
        "username": request.user.username,
        "bills": bills[:5],
        "total_bills": total_bills,
        "total_expenses": total_expenses,
        "paid_bills": paid_bills,
        "unpaid_bills": unpaid_bills,
        "monthly_labels": monthly_labels,
        "monthly_totals": monthly_totals,
        "category_labels": category_labels,
        "category_totals": category_totals,
        "upcoming_bills": upcoming_bills,
        "overdue_bills": overdue_bills,
        "upcoming_subscriptions": subscriptions,
        "urgent_renewals": urgent_renewals,
        "monthly_budget": monthly_budget,
        "monthly_expenses": monthly_expenses,
        "budget_remaining": budget_remaining,
        "budget_percentage": budget_percentage,
        "total_income": total_income,
        "recent_income": recent_income,
    }

    return render(request, "bills/home.html", context)


# LAB 5 & 6: READ, SEARCH, FILTER AND SORT BILLS

@login_required(login_url='login')
def bill_list(request):

    bills = Bill.objects.filter(user=request.user)

    # SEARCH
    search_query = request.GET.get('q', '').strip()

    if search_query:
        bills = bills.filter(
            Q(name__icontains=search_query) |
            Q(category__icontains=search_query)
        )

    # FILTER BY PAYMENT STATUS
    status_filter = request.GET.get('status', '')

    if status_filter in dict(Bill.PAYMENT_STATUS):
        bills = bills.filter(status=status_filter)

    # FILTER BY CATEGORY
    category_filter = request.GET.get('category', '')

    if category_filter:
        bills = bills.filter(category=category_filter)

    # SORT BILLS
    sort_by = request.GET.get('sort', 'due_date')

    allowed_sort_options = [
        'due_date',
        '-due_date',
        'amount',
        '-amount',
        'name',
        '-name'
    ]

    if sort_by not in allowed_sort_options:
        sort_by = 'due_date'

    bills = bills.order_by(sort_by)

    # AVAILABLE CATEGORIES
    categories = (
        Bill.objects
        .filter(user=request.user)
        .values_list('category', flat=True)
        .distinct()
        .order_by('category')
    )

    # PAGINATION
    paginator = Paginator(bills, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'sort_by': sort_by,
        'categories': categories,
    }

    return render(
        request,
        'bills/bill_list.html',
        context
    )


# LAB 5: CREATE A NEW BILL

@login_required(login_url='login')
def bill_create(request):

    if request.method == "POST":

        name = request.POST.get("name", "").strip()
        category = request.POST.get("category", "").strip()
        amount = request.POST.get("amount", "")
        due_date = request.POST.get("due_date", "")
        status = request.POST.get("status", "Unpaid")

        if status not in dict(Bill.PAYMENT_STATUS):
            status = "Unpaid"

        if name and category and amount and due_date:

            Bill.objects.create(
                user=request.user,
                name=name,
                category=category,
                amount=amount,
                due_date=due_date,
                status=status
            )

            return redirect("home")

    return render(request, "bills/bill_create.html")


# LAB 5: UPDATE A BILL

@login_required(login_url='login')
def bill_update(request, bill_id):

    bill = get_object_or_404(
        Bill,
        id=bill_id,
        user=request.user
    )

    if request.method == "POST":

        name = request.POST.get("name", "").strip()
        category = request.POST.get("category", "").strip()
        amount = request.POST.get("amount", "")
        due_date = request.POST.get("due_date", "")
        status = request.POST.get("status", "Unpaid")

        if status not in dict(Bill.PAYMENT_STATUS):
            status = "Unpaid"

        if name and category and amount and due_date:

            bill.name = name
            bill.category = category
            bill.amount = amount
            bill.due_date = due_date
            bill.status = status

            bill.save()

            return redirect("bill_list")

    return render(
        request,
        "bills/bill_update.html",
        {"bill": bill}
    )


# LAB 5: DELETE A BILL

@login_required(login_url='login')
def bill_delete(request, bill_id):

    bill = get_object_or_404(
        Bill,
        id=bill_id,
        user=request.user
    )

    if request.method == "POST":

        bill.delete()

        return redirect("home")

    return render(
        request,
        "bills/bill_delete.html",
        {"bill": bill}
    )


# LAB 7: SUBSCRIPTION TRACKER

@login_required(login_url='login')
def subscription_list(request):

    subscriptions = Subscription.objects.filter(
        user=request.user
    ).order_by('next_renewal')

    return render(
        request,
        'bills/subscription_list.html',
        {'subscriptions': subscriptions}
    )


@login_required(login_url='login')
def subscription_create(request):

    if request.method == 'POST':

        name = request.POST.get('name', '').strip()
        category = request.POST.get('category', '').strip()
        amount = request.POST.get('amount', '')
        frequency = request.POST.get('frequency', 'Monthly')
        next_renewal = request.POST.get('next_renewal', '')

        if (
            name and category and amount and next_renewal
            and frequency in dict(Subscription.FREQUENCY_CHOICES)
        ):

            Subscription.objects.create(
                user=request.user,
                name=name,
                category=category,
                amount=amount,
                frequency=frequency,
                next_renewal=next_renewal,
                status='Active'
            )

            return redirect('subscription_list')

    return render(
        request,
        'bills/subscription_create.html'
    )


# LAB 7: EDIT SUBSCRIPTION

@login_required(login_url='login')
def subscription_update(request, subscription_id):

    subscription = get_object_or_404(
        Subscription,
        id=subscription_id,
        user=request.user
    )

    if request.method == 'POST':

        form = SubscriptionForm(
            request.POST,
            instance=subscription
        )

        if form.is_valid():
            form.save()
            return redirect('subscription_list')

    else:
        form = SubscriptionForm(instance=subscription)

    return render(
        request,
        'bills/subscription_update.html',
        {'form': form, 'subscription': subscription}
    )


# LAB 7: CANCEL SUBSCRIPTION

@login_required(login_url='login')
def subscription_cancel(request, subscription_id):

    subscription = get_object_or_404(
        Subscription,
        id=subscription_id,
        user=request.user
    )

    if request.method == 'POST':

        subscription.status = 'Cancelled'
        subscription.save()

        return redirect('subscription_list')

    return redirect('subscription_list')


# LAB 8: ADD OR UPDATE MONTHLY BUDGET

@login_required(login_url='login')
def budget_create(request):

    today = timezone.localdate()

    if request.method == 'POST':

        form = MonthlyBudgetForm(request.POST)

        if form.is_valid():

            MonthlyBudget.objects.update_or_create(
                user=request.user,
                month=form.cleaned_data['month'],
                year=form.cleaned_data['year'],
                defaults={
                    'amount': form.cleaned_data['amount']
                }
            )

            return redirect('home')

    else:

        form = MonthlyBudgetForm(initial={
            'month': today.month,
            'year': today.year
        })

    return render(
        request,
        'bills/budget_create.html',
        {'form': form}
    )


# LAB 9: PAYMENT CALENDAR

@login_required(login_url='login')
def payment_calendar(request):

    today = timezone.localdate()

    # GET SELECTED MONTH AND YEAR
    try:
        month = int(request.GET.get('month', today.month))
        year = int(request.GET.get('year', today.year))

        if month < 1 or month > 12 or year < 2000 or year > 2100:
            raise ValueError

    except (ValueError, TypeError):
        month = today.month
        year = today.year

    # GET USER'S BILLS FOR THE SELECTED MONTH
    bills = Bill.objects.filter(
        user=request.user,
        due_date__year=year,
        due_date__month=month
    ).order_by('due_date')

    # GROUP BILLS BY DUE DATE
    bills_by_day = {}

    for bill in bills:

        day = bill.due_date.day

        if day not in bills_by_day:
            bills_by_day[day] = []

        bills_by_day[day].append(bill)

    # GENERATE CALENDAR WEEKS
    month_calendar = calendar.monthcalendar(year, month)

    calendar_weeks = []

    for week in month_calendar:

        week_data = []

        for day in week:

            if day == 0:
                week_data.append(None)

            else:
                week_data.append({
                    'day': day,
                    'bills': bills_by_day.get(day, []),
                    'is_today': (
                        date(year, month, day) == today
                    )
                })

        calendar_weeks.append(week_data)

    # PREVIOUS AND NEXT MONTH
    previous_month = 12 if month == 1 else month - 1
    previous_year = year - 1 if month == 1 else year

    next_month = 1 if month == 12 else month + 1
    next_year = year + 1 if month == 12 else year

    context = {
        'calendar_weeks': calendar_weeks,
        'month_name': calendar.month_name[month],
        'year': year,
        'previous_month': previous_month,
        'previous_year': previous_year,
        'next_month': next_month,
        'next_year': next_year,
    }

    return render(
        request,
        'bills/payment_calendar.html',
        context
    )


# NEW FEATURE: INCOME MANAGEMENT

@login_required(login_url='login')
def income_list(request):

    incomes = Income.objects.filter(
        user=request.user
    ).order_by('-date', '-created_at')

    total_income = incomes.aggregate(
        total=Sum('amount')
    )['total'] or 0

    return render(
        request,
        'bills/income_list.html',
        {
            'incomes': incomes,
            'total_income': total_income,
        }
    )


@login_required(login_url='login')
def income_create(request):

    if request.method == 'POST':

        form = IncomeForm(request.POST)

        if form.is_valid():

            income = form.save(commit=False)
            income.user = request.user
            income.save()

            return redirect('income_list')

    else:
        form = IncomeForm()

    return render(
        request,
        'bills/income_create.html',
        {
            'form': form,
            'title': 'Add Income',
        }
    )


@login_required(login_url='login')
def income_update(request, income_id):

    income = get_object_or_404(
        Income,
        id=income_id,
        user=request.user
    )

    if request.method == 'POST':

        form = IncomeForm(
            request.POST,
            instance=income
        )

        if form.is_valid():
            form.save()
            return redirect('income_list')

    else:
        form = IncomeForm(instance=income)

    return render(
        request,
        'bills/income_update.html',
        {
            'form': form,
            'title': 'Edit Income',
        }
    )


@login_required(login_url='login')
def income_delete(request, income_id):

    income = get_object_or_404(
        Income,
        id=income_id,
        user=request.user
    )

    if request.method == 'POST':
        income.delete()
        return redirect('income_list')

    return render(
        request,
        'bills/income_delete.html',
        {'income': income}
    )