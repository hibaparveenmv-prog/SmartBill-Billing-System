import csv
import json
from decimal import Decimal
from datetime import timedelta

from django.db.models import Sum
from .models import Invoice, Customer, Product


from django import forms
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.db.models.functions import TruncDay, TruncMonth
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from rest_framework import viewsets

from .forms import ExpenseForm
from .models import (
    CompanySettings,
    Customer,
    Expense,
    Invoice,
    InvoiceItem,
    Notification,
    Payment,
    Product,
    ProfitLoss,
)
from .serializers import (
    CustomerSerializer,
    ProductSerializer,
    InvoiceSerializer,
    InvoiceItemSerializer,
    PaymentSerializer,
)


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class InvoiceViewSet(viewsets.ModelViewSet):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceSerializer


class InvoiceItemViewSet(viewsets.ModelViewSet):
    queryset = InvoiceItem.objects.all()
    serializer_class = InvoiceItemSerializer

class PaymentViewSet(viewsets.ModelViewSet):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    
class ProfitLossForm(forms.ModelForm):
    class Meta:
        model = ProfitLoss
        fields = "__all__"

        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
        }    

def create_invoice(request):
    customers = Customer.objects.all()
    products = Product.objects.all()

    if request.method == "POST":

        customer = get_object_or_404(
            Customer,
            id=request.POST.get("customer")
        )
        print("Invoice Date:", request.POST.get("invoice_date"))
        print("Due Date:", request.POST.get("due_date"))

        invoice = Invoice.objects.create(
            customer=customer,
            invoice_date=request.POST.get("invoice_date"),
            due_date=request.POST.get("due_date"),    
        )
        print("Invoice created:", invoice.invoice_number)

        product_ids = request.POST.getlist("product[]")
        qtys = request.POST.getlist("qty[]")
        prices = request.POST.getlist("price[]")
        gsts = request.POST.getlist("gst[]")

        for i in range(len(product_ids)):

            if not product_ids[i]:
                continue

            product = get_object_or_404(Product, id=product_ids[i])
            qty = int(qtys[i])
            price = Decimal(prices[i])
            gst = Decimal(gsts[i])

            # Check stock
            if product.stock < qty:
                messages.error(
                    request,
                    f"Not enough stock for {product.name}. Available: {product.stock}"
                )
                invoice.delete()
                return redirect("create_invoice")

            # Create invoice item
            InvoiceItem.objects.create(
                invoice=invoice,
                product=product,
                quantity=qty,
                price=price,
                gst_percent=gst,
            )
            print("Added item:", product.name, qty)
            # Reduce stock
            product.stock -= qty
            product.save()

        return redirect("invoice_detail", pk=invoice.pk)

    return render(
        request,
        "invoices/create_invoice.html",
        {
            "customers": customers,
            "products": products,
            "today": timezone.now().date(),
        },
    )
        
def invoice_detail(request, pk):
    invoice = get_object_or_404(Invoice, pk=pk)
    
    return render(
        request,
        "invoices/invoice_detail.html",
        {
            "invoice": invoice
        }
    ) 
    
def print_invoice(request,pk):
      
      invoice = Invoice.objects.get(pk=pk)
      return render(
        request,
        "print_invoice.html",
        {
            "invoice": invoice
        }
      )  
      
def add_products(request):
    if request.method == "POST":
            name=request.POST.get("name")
            description = request.POST.get("description", "")
            price=float(request.POST.get("price")or 0)
            stock=float(request.POST.get("stock")or 0)
            gst_percent=float(request.POST.get("gst_percent")or 0)
            
            Product.objects.create(
                name=name,
                description=description,
                price=price,
                stock=stock,
                gst_percent=gst_percent   
                
            )
        
            return redirect("products")
    return render(request, "products/add_product.html") 

def add_customer(request):
    if request.method == "POST":
        Customer.objects.create(
            name=request.POST.get("name"),
            email=request.POST.get("email"),
            phone=request.POST.get("phone"),
            address=request.POST.get("address"),
        )
                
        return redirect("customers")

    return render(request, "customers/add_customers.html")
    
def delete_product(request, id):
    product = get_object_or_404(Product, id=id)
    product.delete()
    return redirect("products")    

def edit_product(request, id):
    product = get_object_or_404(Product, id=id)

    if request.method == "POST":
        product.name = request.POST.get("name")
        product.description = request.POST.get("description", "")
        product.price = request.POST.get("price")
        product.stock = request.POST.get("stock")
        product.gst_percent = request.POST.get("gst_percent")
        product.save()
        return redirect("products")

    return render(request, "products/edit_product.html", {
        "product": product
    })
    
# def customers(request):
#     query = request.GET.get("q", "")

#     customers = Customer.objects.all()

#     if query:
#         customers = customers.filter(
#             Q(name__icontains=query) |
#             Q(phone__icontains=query) |
#             Q(email__icontains=query)|
#             Q(address__icontains=query)
#         )

#     return render(request, "customers/customers.html", {
#         "customers": customers,
#         "query": query,
#     })   

def invoices(request):
    query = request.GET.get("q", "")
     
    invoices = Invoice.objects.select_related("customer")

    if query:
       invoices = invoices.filter(
            Q(invoice_number__icontains=query) |
            Q(customer__name__icontains=query)
        )
       
    context = {
        "invoices": invoices.order_by("-created_at"),

        "total_invoices": Invoice.objects.count(),

        "paid_invoices": Invoice.objects.filter(status="paid").count(),

        "pending_invoices": Invoice.objects.filter(status="pending").count(),

        "total_revenue":
            Invoice.objects.filter(status="paid")
            .aggregate(total=Sum("total_amount"))["total"] or 0,

        "query": query,
        
    }
    return render(request, "invoices/invoices.html", context)  

@login_required
def payments(request):
    query = request.GET.get("q", "")

    payments = Payment.objects.select_related(
        "invoice",
        "invoice__customer"
    ).order_by("-created_at")

    if query:
        payments = payments.filter(
            Q(invoice__invoice_number__icontains=query) |
            Q(invoice__customer__name__icontains=query)
        )

    today = timezone.now().date()

    # Total amount of all invoices
    total_invoice = (
        Invoice.objects.aggregate(
            total=Sum("total_amount")
        )["total"] or Decimal("0")
    )

    # Actual money received
    total_payments = (
        Payment.objects.aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0")
    )

    # Actual outstanding balance
    pending_balance = max(
        total_invoice - total_payments,
        Decimal("0")
    )

    today_payments = (
        Payment.objects.filter(
            created_at__date=today
        ).aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0")
    )

    context = {
        "payments": payments,
        "query": query,

        # Payment cards
        "total_payments": total_payments,
        "total_invoice": total_invoice,
        "pending_balance": pending_balance,

        "payments_count": Payment.objects.count(),

        "paid_invoices": Invoice.objects.filter(
            status="paid"
        ).count(),

        "partial_invoices": Invoice.objects.filter(
            status="partial"
        ).count(),

        "pending_invoices": Invoice.objects.filter(
            status="pending"
        ).count(),

        "today_payments": today_payments,
    }

    return render(
        request,
        "payments/payments.html",
        context
    )
       
@login_required
def add_payment(request, pk):

    invoice = get_object_or_404(Invoice, pk=pk)

    total_paid = (
        invoice.payments.aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0")
    )

    balance = max(
        invoice.total_amount - total_paid,
        Decimal("0")
    )

    if request.method == "POST":

        try:
            amount = Decimal(
                request.POST.get("amount", "0")
            )
        except Exception:
            messages.error(
                request,
                "Please enter a valid payment amount."
            )
            return redirect("add_payment", pk=pk)

        # Payment must be positive
        if amount <= 0:
            messages.error(
                request,
                "Payment amount must be greater than zero."
            )
            return redirect("add_payment", pk=pk)

        # Prevent overpayment
        if amount > balance:
            messages.error(
                request,
                f"Payment cannot exceed the remaining "
                f"balance of ₹{balance:.2f}."
            )
            return redirect("add_payment", pk=pk)

        # Save payment
        Payment.objects.create(
            invoice=invoice,
            amount=amount,
            method=request.POST.get("method", "Cash"),
            notes=request.POST.get("notes", "")
        )

        # Recalculate after payment
        total_paid = (
            invoice.payments.aggregate(
                total=Sum("amount")
            )["total"] or Decimal("0")
        )

        # Update invoice status
        if total_paid >= invoice.total_amount:
            invoice.status = "paid"

        elif total_paid > 0:
            invoice.status = "partial"

        else:
            invoice.status = "pending"

        invoice.save(update_fields=["status"])

        messages.success(
            request,
            "Payment saved successfully."
        )

        return redirect(
            "invoice_detail",
            pk=pk
        )

    return render(
        request,
        "payments/add_payment.html",
        {
            "invoice": invoice,
            "total_paid": total_paid,
            "balance": balance,
            "payments": invoice.payments.all().order_by(
                "-created_at"
            ),
        },
    )
             
def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        print("Username:", username)
        print("Password:", password)

        user = authenticate(
            request,
            username=username,
            password=password
        )

        print("Authenticated User:", user)

        if user is not None:
            login(request, user)
            print("LOGIN SUCCESS")
            return redirect("dashboard")
        
        print("LOGIN FAILED")
        messages.error(request, "Invalid username or password.")

    return render(request, "registration/login.html")
    
def logout_view(request):
   logout(request)
   return redirect("login")

@login_required
def dashboard(request):

    today = timezone.now().date()

    revenue = Invoice.objects.aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0")

    expense_total = Expense.objects.aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0")

    profit = revenue - expense_total

    today_sales = Invoice.objects.filter(
        created_at__date=today
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0")

    pending_amount = Invoice.objects.filter(
        status="pending"
    ).aggregate(
        total=Sum("total_amount")
    )["total"] or Decimal("0")

    low_stock = Product.objects.filter(stock__lte=5)
    recent_invoices = Invoice.objects.select_related(
    "customer"
     ).order_by("-created_at")[:5]
    paid_invoices = Invoice.objects.filter(status="paid").count()
    pending_invoices = Invoice.objects.filter(status="pending").count()
    partial_invoices = Invoice.objects.filter(status="partial").count()

    top_products = (
        InvoiceItem.objects
        .values("product__name")
        .annotate(total=Sum("quantity"))
        .order_by("-total")[:5]
    )
    
    labels = []
    sales_data = []

    today = timezone.now().date()

    for i in range(6, -1, -1):
        day = today - timedelta(days=i)

        total = (
            Invoice.objects.filter(invoice_date=day)
            .aggregate(total=Sum("total_amount"))["total"] or 0
        )
        
        recent_payments = (
           Payment.objects
           .select_related("invoice")
           .order_by("-created_at")[:5]
        )

        labels.append(day.strftime("%d %b"))
        sales_data.append(float(total))
        
        
    notification_count = 0

    if request.user.is_authenticated:
        notification_count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()
    context = {
        "customers": Customer.objects.count(),
        "products": Product.objects.count(),
        "invoices": Invoice.objects.count(),
        "revenue": revenue,
        "low_stock": low_stock,
        "recent_invoices": recent_invoices,
        # New Dashboard Cards
        "expense_total": expense_total,
        "profit": profit,
        "today_sales": today_sales,
        "pending_amount": pending_amount,
        "paid_invoices": paid_invoices,
        "pending_invoices": pending_invoices,
        "partial_invoices": partial_invoices,
        "top_products": top_products,
        "notification_count": notification_count,
        "today": timezone.now(),
        "labels": json.dumps(labels),
        "sales_data": json.dumps(sales_data),
        
        # Demo trend values
        "revenue_growth": 12,
        "customer_growth": 8,
        "product_growth": 5,
        "invoice_growth": 15,
        
        "recent_payments": recent_payments,
    }

    return render(request, "dashboard.html", context)

def edit_customer(request, id):
    customer = get_object_or_404(Customer, id=id)

    if request.method == "POST":
        customer.name = request.POST.get("name")
        customer.email = request.POST.get("email")
        customer.phone = request.POST.get("phone")
        customer.address = request.POST.get("address")
        customer.save()
        return redirect("customers")

    return render(request, "customers/edit_customer.html", {
        "customer": customer
    })
    
def delete_customer(request, id):
    customer = get_object_or_404(Customer, id=id)
    customer.delete()
    return redirect("customers")             

@login_required
def profile(request):
    return render(request, "accounts/profile.html")

def expenses(request):
    query = request.GET.get("q", "")

    expenses = Expense.objects.all().order_by("-expense_date")

    if query:
        expenses = expenses.filter(
            Q(title__icontains=query) |
            Q(category__icontains=query)
        )

    total_expense = expenses.aggregate(
        total=Sum("amount")
    )["total"] or 0

    context = {
        "expenses": expenses,
        "query": query,
        "total_expense": total_expense,
    }

    return render(
        request,
        "expenses/expenses.html",
        context,
    ) 
def add_expense(request):
    if request.method == "POST":
        form = ExpenseForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("expenses")

    else:
        form = ExpenseForm()

    return render(
        request,
        "expenses/add_expense.html",
        {"form": form},
    )
def edit_expense(request, pk):

    expense = get_object_or_404(Expense, pk=pk)

    if request.method == "POST":
        form = ExpenseForm(request.POST, instance=expense)

        if form.is_valid():
            form.save()
            return redirect("expenses")

    else:
        form = ExpenseForm(instance=expense)

    return render(
        request,
        "expenses/add_expense.html",
        {"form": form},
    )    
    
def delete_expense(request, pk):

    expense = get_object_or_404(Expense, pk=pk)

    expense.delete()

    return redirect("expenses")    
    
def profit_loss(request):

    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")

    invoices = Invoice.objects.all()
    expenses = Expense.objects.all()

    if start_date and end_date:
        invoices = invoices.filter(created_at__date__range=[start_date, end_date])
        expenses = expenses.filter(expense_date__range=[start_date, end_date])

    total_sales = invoices.aggregate(total=Sum("total_amount"))["total"] or 0
    total_expense = expenses.aggregate(total=Sum("amount"))["total"] or 0
    total_profit = total_sales - total_expense

    monthly_sales = (
        invoices.annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Sum("total_amount"))
        .order_by("month")
    )

    monthly_expenses = (
        expenses.annotate(month=TruncMonth("expense_date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )

    sales_dict = {
        item["month"].strftime("%b %Y"): float(item["total"])
        for item in monthly_sales
    }

    expense_dict = {
        item["month"].strftime("%b %Y"): float(item["total"])
        for item in monthly_expenses
    }

    labels = sorted(set(sales_dict.keys()) | set(expense_dict.keys()))

    sales_data = [sales_dict.get(label, 0) for label in labels]
    expense_data = [expense_dict.get(label, 0) for label in labels]
    
    expense_categories = (
        Expense.objects
       .values("category")
       .annotate(total=Sum("amount"))
       .order_by("category")
    )
    expense_labels = [
        item["category"] for item in expense_categories
    ]

    expense_values = [
       float(item["total"]) for item in expense_categories
    ]
    
    

    context = {
       "records": expenses.order_by("-expense_date"),
       "total_sales": total_sales,
       "total_expense": total_expense,
       "total_profit": total_profit,

       "monthly_sales": monthly_sales,
       "monthly_expense": monthly_expenses,

       "labels": labels,
       "sales_data": sales_data,
       "expense_data": expense_data,

       "expense_labels": expense_labels,
       "expense_values": expense_values,

       "start_date": start_date,
       "end_date": end_date, 
    }

    return render(request, "profit_loss/profit_loss.html", context)

def reports(request):

    total_revenue = Invoice.objects.aggregate(
        total=Sum("total_amount")
    )["total"] or 0

    invoice_count = Invoice.objects.count()
    customer_count = Customer.objects.count()
    product_count = Product.objects.count()

    # Top Selling Products
    top_products = (
        InvoiceItem.objects
        .values("product__name")
        .annotate(total=Sum("quantity"))
        .exclude(product__name=None)
        .order_by("-total")[:5]
    )

    # Revenue Chart
    daily_sales = (
        Invoice.objects
        .annotate(day=TruncDay("created_at"))
        .values("day")
        .annotate(total=Sum("total_amount"))
        .order_by("day")
    )

    labels = [
        sale["day"].strftime("%d %b")
        for sale in daily_sales
    ]

    sales_data = [
        float(sale["total"])
        for sale in daily_sales
    ]

    # Top Products Chart
    product_labels = [
        item["product__name"]
        for item in top_products
    ]

    product_sales = [
        item["total"]
        for item in top_products
    ]

    # Invoice Status
    paid_count = Invoice.objects.filter(status="paid").count()
    partial_count = Invoice.objects.filter(status="partial").count()
    pending_count = Invoice.objects.filter(status="pending").count()

    # -----------------------------
    # Profit vs Expense Chart
    # -----------------------------

    monthly_sales = (
        Invoice.objects
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Sum("total_amount"))
        .order_by("month")
    )

    monthly_expenses = (
        Expense.objects
        .annotate(month=TruncMonth("expense_date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )

    sales_dict = {
        item["month"].strftime("%b %Y"): float(item["total"])
        for item in monthly_sales
    }

    expense_dict = {
        item["month"].strftime("%b %Y"): float(item["total"])
        for item in monthly_expenses
    }

    chart_labels = sorted(
        set(sales_dict.keys()) |
        set(expense_dict.keys())
    )

    profit_sales = [
        sales_dict.get(label, 0)
        for label in chart_labels
    ]

    profit_expense = [
        expense_dict.get(label, 0)
        for label in chart_labels
    ]

    context = {

        "total_revenue": total_revenue,
        "invoice_count": invoice_count,
        "customer_count": customer_count,
        "product_count": product_count,

        "top_products": top_products,

        "labels": json.dumps(labels),
        "sales_data": json.dumps(sales_data),

        "product_labels": json.dumps(product_labels),
        "product_sales": json.dumps(product_sales),

        "paid_count": paid_count,
        "partial_count": partial_count,
        "pending_count": pending_count,

        # Profit Chart
        "profit_labels": json.dumps(chart_labels),
        "profit_sales": json.dumps(profit_sales),
        "profit_expense": json.dumps(profit_expense),
    }

    return render(request, "reports.html", context)



def export_report(request):

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        'attachment; filename="SmartBill_Report.csv"'
    )

    writer = csv.writer(response)

    writer.writerow(["SMARTBILL REPORT"])
    writer.writerow([])

    writer.writerow(["Metric", "Value"])

    writer.writerow([
        "Total Revenue",
        Invoice.objects.aggregate(
            total=Sum("total_amount")
        )["total"] or 0
    ])

    writer.writerow([
        "Total Invoices",
        Invoice.objects.count()
    ])

    writer.writerow([
        "Customers",
        Customer.objects.count()
    ])

    writer.writerow([
        "Products",
        Product.objects.count()
    ])

    writer.writerow([
        "Paid Invoices",
        Invoice.objects.filter(status="paid").count()
    ])

    writer.writerow([
        "Partial Invoices",
        Invoice.objects.filter(status="partial").count()
    ])

    writer.writerow([
        "Pending Invoices",
        Invoice.objects.filter(status="pending").count()
    ])

    writer.writerow([])

    writer.writerow([
        "Invoice No",
        "Customer",
        "Date",
        "Status",
        "Total"
    ])

    invoices = Invoice.objects.select_related("customer")

    for invoice in invoices:
        writer.writerow([
            invoice.invoice_number,
            invoice.customer.name,
            invoice.invoice_date,
            invoice.status,
            invoice.total_amount,
        ])
        
    print("Invoices:", Invoice.objects.count()) 
    print("Customers:", Customer.objects.count())
    print("Products:", Product.objects.count())  

    return response

def products(request):
    query = request.GET.get("q", "")

    products = Product.objects.all()

    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query)
        )

    total_products = products.count()
    low_stock = products.filter(stock__gt=0, stock__lte=5).count()
    out_of_stock = products.filter(stock=0).count()

    from django.db.models import F, Sum

    inventory_value = (
    Product.objects.aggregate(
        total=Sum(F("price") * F("stock"))
    )["total"] or 0
)
    notification_count = 0
    if request.user.is_authenticated:
        notification_count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()

    return render(
        request,
        "products/products.html",
        {
            "products": products,
            "total_products": total_products,
            "low_stock": low_stock,
            "out_of_stock": out_of_stock,
            "inventory_value": inventory_value,
            "notification_count": notification_count,
            "query": query,
        },
    )
    
def customers(request):
    query = request.GET.get("q", "")

    customers = Customer.objects.all()

    if query:
        customers = customers.filter(
            Q(name__icontains=query) |
            Q(phone__icontains=query) |
            Q(email__icontains=query) |
            Q(address__icontains=query)
        )

    notification_count = 0
    if request.user.is_authenticated:
        notification_count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()

    return render(
        request,
        "customers/customers.html",
        {
            "customers": customers,
            "query": query,
            "notification_count": notification_count,
        },
    )    
    