from itertools import product
from .models import Expense
from django.contrib import admin

from .models import (
    Customer,
    Product,
    Invoice,
    InvoiceItem,
    Payment,
    CompanySettings,
    Expense,
    ProfitLoss,
)

admin.site.register(Customer)
admin.site.register(Product)
admin.site.register(Invoice)
admin.site.register(InvoiceItem)
admin.site.register(Payment)
admin.site.register(CompanySettings)
admin.site.register(Expense)
admin.site.register(ProfitLoss)