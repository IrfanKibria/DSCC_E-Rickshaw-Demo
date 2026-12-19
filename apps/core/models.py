"""Core entities. Business transitions are implemented in services.py, not in views."""
import uuid
from decimal import Decimal
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator


class Organization(models.Model):
    name = models.CharField(max_length=200, unique=True)
    kind = models.CharField(max_length=30)
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Role(models.Model):
    name = models.CharField(max_length=100, unique=True)
    kind = models.CharField(max_length=30)
    actions = models.JSONField(default=list)
    menus = models.JSONField(default=list)

    def __str__(self):
        return self.name


class User(AbstractUser):
    """A user belongs to exactly one portal; institutional scope is assigned by admin."""
    portal = models.CharField(max_length=12, default='master', choices=[('master','Institutional'),('citizen','Citizen')])
    mobile = models.CharField(max_length=20, blank=True)
    designation = models.CharField(max_length=100, blank=True)
    organization = models.ForeignKey(Organization, null=True, blank=True, on_delete=models.PROTECT)
    role = models.ForeignKey(Role, null=True, blank=True, on_delete=models.PROTECT)


class Menu(models.Model):
    code = models.CharField(max_length=12, unique=True)
    parent = models.PositiveSmallIntegerField()
    main_en = models.CharField(max_length=100)
    main_bn = models.CharField(max_length=100)
    en = models.CharField(max_length=160)
    bn = models.CharField(max_length=200)
    source_roles = models.JSONField(default=list)
    baseline = models.BooleanField(default=True)
    page = models.CharField(max_length=40, blank=True)
    position = models.PositiveSmallIntegerField(default=0)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['parent','position']

    def __str__(self):
        return f'{self.code} {self.en}'


class Branding(models.Model):
    name_en = models.CharField(max_length=200, default='Dhaka South City Corporation')
    name_bn = models.CharField(max_length=200, default='ঢাকা দক্ষিণ সিটি কর্পোরেশন')
    theme = models.CharField(max_length=15, default='forest', choices=[('forest','Forest Green'),('navy','Corporate Navy'),('teal','Modern Teal'),('dark','Midnight Dark')])
    logo = models.ImageField(upload_to='branding/', blank=True)


class Application(models.Model):
    """Stable application identifier and lifecycle state; access is always record-scoped."""
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    kind = models.CharField(max_length=20, choices=[('manufacturer','Manufacturer'),('chassis','Chassis'),('license','E-Rickshaw license')])
    state = models.CharField(max_length=40, db_index=True)
    owner = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True, related_name='applications')
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT, null=True, blank=True)
    title = models.CharField(max_length=200)
    contact = models.CharField(max_length=100, blank=True)
    address = models.TextField(blank=True)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1),MaxValueValidator(500)])
    vehicle = models.ForeignKey('Chassis', null=True, blank=True, on_delete=models.PROTECT, related_name='applications')
    inspection_date = models.DateField(null=True, blank=True)
    inspection_center = models.CharField(max_length=100, blank=True)
    fitness_reference = models.CharField(max_length=64, unique=True, null=True, blank=True)
    plate_reference = models.CharField(max_length=64, unique=True, null=True, blank=True)
    qr_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    uv_reference = models.CharField(max_length=64, unique=True, null=True, blank=True)
    print_attempt = models.PositiveIntegerField(default=0)
    tracking = models.CharField(max_length=100, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)


class Chassis(models.Model):
    number = models.CharField(max_length=64, unique=True)
    application = models.ForeignKey(Application, on_delete=models.PROTECT, related_name='allocated_chassis')
    organization = models.ForeignKey(Organization, on_delete=models.PROTECT)
    state = models.CharField(max_length=20, default='allocated')
    buyer = models.ForeignKey(User, null=True, blank=True, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.number


class FeeRate(models.Model):
    code = models.CharField(max_length=20, unique=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01")),MaxValueValidator(Decimal("1000000.00"))])


class Invoice(models.Model):
    application = models.ForeignKey(Application, on_delete=models.PROTECT, related_name='invoices')
    fee = models.CharField(max_length=20)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    paid = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['application','fee'], name='one_invoice_per_fee')]


class Payment(models.Model):
    """Only fictional UAT transactions exist in this release; no bank integration."""
    invoice = models.OneToOneField(Invoice, on_delete=models.PROTECT)
    reference = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid_by = models.ForeignKey(User, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    mode = models.CharField(max_length=10, default='UAT')


class Reconciliation(models.Model):
    payment = models.OneToOneField(Payment, on_delete=models.PROTECT)
    bank_reference = models.CharField(max_length=100, unique=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    prepared_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='prepared_reconciliations')
    approved_by = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True, related_name='approved_reconciliations')
    status = models.CharField(max_length=20, default='pending')
    created = models.DateTimeField(auto_now_add=True)


class Audit(models.Model):
    actor = models.ForeignKey(User, null=True, on_delete=models.PROTECT)
    application = models.ForeignKey(Application, null=True, blank=True, on_delete=models.PROTECT)
    action = models.CharField(max_length=100)
    detail = models.TextField(blank=True)
    created = models.DateTimeField(auto_now_add=True)
