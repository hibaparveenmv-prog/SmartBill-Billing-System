from django.db import models
from django.db.models import Sum
from django.utils import timezone

# ----------------------
# CUSTOMER
# ----------------------
class Customer(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True,blank=True,default="")
    phone = models.CharField(max_length=15, blank=True, default="")
    address = models.TextField(blank=True, default="")
    
    gst_number = models.CharField(
        max_length=20,
        blank=True
    )

    state = models.CharField(
        max_length=100,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)

    def __str__(self):
        return self.name


# ----------------------
# PRODUCT
# ----------------------
class Product(models.Model):
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2)
    description = models.TextField(default="",blank=True)
    stock = models.PositiveIntegerField(default=0)
    
    barcode = models.CharField(max_length=100, blank=True)
    sku = models.CharField(max_length=50, blank=True ,default="")
    
    unit = models.CharField(max_length=20, default="Nos")
    minimum_stock = models.PositiveIntegerField(default=5)
    
    image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True
    )
    def __str__(self):
        return self.name


# ----------------------
# INVOICE
# ----------------------
class Invoice(models.Model):

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("paid", "Paid"),
        ("partial", "Partially Paid"),
    ]

    invoice_number = models.CharField(
        max_length=20,
        unique=True,
        blank=True
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="invoices"
    )
    
    invoice_date = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    gst_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    discount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    notes = models.TextField(blank=True)

    terms = models.TextField(blank=True)

    @property
    def paid_amount(self):
        return self.payments.aggregate(
            total=Sum("amount")
        )["total"] or 0

    @property
    def balance(self):
        return self.total_amount - self.paid_amount

    def save(self, *args, **kwargs):

        if not self.invoice_number:

            last_invoice = (
                Invoice.objects
                .exclude(invoice_number="")
                .order_by("-id")
                .first()
            )

            if last_invoice and "-" in last_invoice.invoice_number:
                last_number = int(last_invoice.invoice_number.split("-")[1])
            else:
                last_number = 0

            self.invoice_number = f"INV-{last_number + 1:04d}"

        super().save(*args, **kwargs)


    def update_total(self):
        subtotal = 0
        gst_total = 0
        discount_total = 0

        for item in self.items.all():
            subtotal += item.get_subtotal()
            gst_total += item.get_gst_amount()
            discount_total += item.discount

        grand_total = subtotal + gst_total - discount_total

        self.subtotal = subtotal
        self.gst_amount = gst_total
        self.discount = discount_total
        self.total_amount = grand_total

        self.save(update_fields=[
            "subtotal",
            "gst_amount",
            "discount",
            "total_amount",
        ])
    def __str__(self):
        return self.invoice_number

# ----------------------
# INVOICE ITEMS
# ----------------------
 
class InvoiceItem(models.Model):
    invoice = models.ForeignKey(
        Invoice,
        related_name="items",
        on_delete=models.CASCADE
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True
    )

    description = models.TextField(blank=True)

    quantity = models.PositiveIntegerField(default=1)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    gst_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2
    )

    discount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )    
    
    def save(self, *args, **kwargs):
        if self.product:
            if not self.description:
                self.description = self.product.name

            self.price = self.product.price
            self.gst_percent = self.product.gst_percent
           
        if self._state.adding:
               if self.product.stock < self.quantity:
                  raise ValueError(
                      f"Only {self.product.stock} items available."
                  )
                  self.product.stock -= self.quantity
                  self.product.save(update_fields=["stock"])
            
        super().save(*args, **kwargs)
        self.invoice.update_total()
       
    def get_subtotal(self):
        return self.quantity * self.price
    
    def get_gst_amount(self):
        return self.get_subtotal() * (self.gst_percent / 100)
                    
    def get_total(self):
        total = (
            self.get_subtotal() +
            self.get_gst_amount() - 
            self.discount
        )   
        return max(total, 0)     
        
    def __str__(self):
        return self.description 
    
    def delete(self, *args, **kwargs):
        invoice = self.invoice
        
        if self.product:
           self.product.stock += self.quantity
           self.product.save(update_fields=["stock"])
           
        super().delete(*args, **kwargs)
        invoice.update_total()
            

# ---------------- PAYMENT ----------------
# ---------------- PAYMENT ----------------
class Payment(models.Model):

    METHOD_CHOICES = [
        ("Cash", "Cash"),
        ("UPI", "UPI"),
        ("Card", "Card"),
        ("Bank", "Bank Transfer"),
    ]

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name="payments"
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    method = models.CharField(
        max_length=20,
        choices=METHOD_CHOICES,
        default="Cash"
    )

    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    reference_number = models.CharField(
        max_length=100,
        blank=True
    )

    def save(self, *args, **kwargs):

        # Prevent zero or negative payments
        if self.amount <= 0:
            raise ValueError(
                "Payment amount must be greater than zero."
            )

        # Check existing payments when creating a new payment
        if self._state.adding:

            already_paid = (
                Payment.objects.filter(
                    invoice=self.invoice
                ).aggregate(
                    total=Sum("amount")
                )["total"] or 0
            )

            remaining = (
                self.invoice.total_amount - already_paid
            )

            if self.amount > remaining:
                raise ValueError(
                    f"Payment cannot exceed the remaining "
                    f"balance of ₹{remaining:.2f}."
                )

        super().save(*args, **kwargs)

        self.update_invoice_status()

    def update_invoice_status(self):

        paid = (
            Payment.objects.filter(
                invoice=self.invoice
            ).aggregate(
                total=Sum("amount")
            )["total"] or 0
        )

        if paid >= self.invoice.total_amount:
            status = "paid"

        elif paid > 0:
            status = "partial"

        else:
            status = "pending"

        Invoice.objects.filter(
            pk=self.invoice_id
        ).update(
            status=status
        )

    def delete(self, *args, **kwargs):

        invoice = self.invoice

        super().delete(*args, **kwargs)

        # Recalculate invoice status after deleting payment
        paid = (
            Payment.objects.filter(
                invoice=invoice
            ).aggregate(
                total=Sum("amount")
            )["total"] or 0
        )

        if paid >= invoice.total_amount:
            status = "paid"

        elif paid > 0:
            status = "partial"

        else:
            status = "pending"

        Invoice.objects.filter(
            pk=invoice.pk
        ).update(
            status=status
        )
     
class CompanySettings(models.Model):
    company_name = models.CharField(max_length=100)
    gst_number = models.CharField(max_length=20, blank=True)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    address = models.TextField()
    logo = models.ImageField(upload_to='logos/', null=True, blank=True)
    website = models.URLField(blank=True)
    
    class Meta:
       verbose_name = "Company Settings"
       verbose_name_plural = "Company Settings"
    
class Expense(models.Model):
    CATEGORY_CHOICES = [
        ("Rent", "Rent"),
        ("Salary", "Salary"),
        ("Electricity", "Electricity"),
        ("Internet", "Internet"),
        ("Transport", "Transport"),
        ("Office", "Office Supplies"),
        ("Other", "Other"),
    ]

    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    title = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    notes = models.TextField(blank=True, null=True)
    expense_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - ₹{self.amount}"    
    
class ProfitLoss(models.Model):
    date = models.DateField()

    sales = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    other_income = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    expense = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    purchase = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    salary = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    rent = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    electricity = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    internet = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    transport = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    miscellaneous = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    @property
    def total_income(self):
        return self.sales + self.other_income

    @property
    def total_expense(self):
      return (
        self.expense +
        self.purchase +
        self.salary +
        self.rent +
        self.electricity +
        self.internet +
        self.transport +
        self.miscellaneous
    )

    @property
    def net_profit(self):
        return self.total_income - self.total_expense

    def __str__(self):
        return str(self.date)   
    
from django.db import models
from django.contrib.auth.models import User

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title
 
    