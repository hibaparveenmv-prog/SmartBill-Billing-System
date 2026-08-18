from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views


router = DefaultRouter()
router.register(r"customers", views.CustomerViewSet)
router.register(r"products", views.ProductViewSet)
router.register(r"invoices", views.InvoiceViewSet)
router.register(r"invoiceitems", views.InvoiceItemViewSet)
router.register(r"payments", views.PaymentViewSet)

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("profile/", views.profile, name="profile"),

    path("customers/", views.customers, name="customers"),
    path("customers/add/", views.add_customer, name="add_customer"),

    path("products/", views.products, name="products"),
    path("products/add/", views.add_products, name="add_product"),
    path("products/edit/<int:id>/", views.edit_product, name="edit_product"),
    path("products/delete/<int:id>/", views.delete_product, name="delete_product"),

    path("invoices/", views.invoices, name="invoices"),
    path("invoice-create/", views.create_invoice, name="create_invoice"),
    path("invoices/<int:pk>/", views.invoice_detail, name="invoice_detail"),
    path("invoices/<int:pk>/print/", views.print_invoice, name="print_invoice"),

    path("payments/", views.payments, name="payments"),

    path("reports/", views.reports, name="reports"),

    path("api/", include(router.urls)),
    
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    
    path("customers/edit/<int:id>/", views.edit_customer, name="edit_customer"),
    path("customers/delete/<int:id>/", views.delete_customer, name="delete_customer"),
    path(
    "invoice/<int:pk>/payment/",
    views.add_payment,
    name="add_payment",
),
    path("expenses/", views.expenses, name="expenses"),
    path("expenses/add/", views.add_expense, name="add_expense"),
    path("expenses/edit/<int:pk>/", views.edit_expense, name="edit_expense"),
    path("expenses/delete/<int:pk>/", views.delete_expense, name="delete_expense"),
    
    path("profit-loss/", views.profit_loss, name="profit_loss"),
    path("reports/export/", views.export_report, name="export_report"),
]


