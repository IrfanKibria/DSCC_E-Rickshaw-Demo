"""Initial schema derived from models.py; validate with Django before using live data."""
import uuid
from decimal import Decimal
import django.contrib.auth.models
import django.contrib.auth.validators
import django.utils.timezone
from django.db import migrations, models
from django.core.validators import MinValueValidator, MaxValueValidator


class Migration(migrations.Migration):
    initial = True
    dependencies = [('auth', '0012_alter_user_first_name_max_length')]
    operations = [
        migrations.CreateModel(
            name='Organization',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200, unique=True)),
                ('kind', models.CharField(max_length=30)),
                ('active', models.BooleanField(default=True)),
            ],
        ),
        migrations.CreateModel(
            name='Role',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, unique=True)),
                ('kind', models.CharField(max_length=30)),
                ('actions', models.JSONField(default=list)),
                ('menus', models.JSONField(default=list)),
            ],
        ),
        migrations.CreateModel(
            name='User',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('password', models.CharField(max_length=128, verbose_name='password')),
                ('last_login', models.DateTimeField(blank=True, null=True, verbose_name='last login')),
                ('is_superuser', models.BooleanField(default=False, help_text='Designates that this user has all permissions without explicitly assigning them.', verbose_name='superuser status')),
                ('username', models.CharField(error_messages={'unique': 'A user with that username already exists.'}, help_text='Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.', max_length=150, unique=True, validators=[django.contrib.auth.validators.UnicodeUsernameValidator()], verbose_name='username')),
                ('first_name', models.CharField(blank=True, max_length=150, verbose_name='first name')),
                ('last_name', models.CharField(blank=True, max_length=150, verbose_name='last name')),
                ('email', models.EmailField(blank=True, max_length=254, verbose_name='email address')),
                ('is_staff', models.BooleanField(default=False, help_text='Designates whether the user can log into this admin site.', verbose_name='staff status')),
                ('is_active', models.BooleanField(default=True, help_text='Designates whether this user should be treated as active. Unselect this instead of deleting accounts.', verbose_name='active')),
                ('date_joined', models.DateTimeField(default=django.utils.timezone.now, verbose_name='date joined')),
                ('groups', models.ManyToManyField(blank=True, help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.', related_name='user_set', related_query_name='user', to='auth.group', verbose_name='groups')),
                ('user_permissions', models.ManyToManyField(blank=True, help_text='Specific permissions for this user.', related_name='user_set', related_query_name='user', to='auth.permission', verbose_name='user permissions')),
                ('portal', models.CharField(max_length=12, default='master', choices=[('master', 'Institutional'), ('citizen', 'Citizen')])),
                ('mobile', models.CharField(max_length=20, blank=True)),
                ('designation', models.CharField(max_length=100, blank=True)),
                ('organization', models.ForeignKey(null=True, blank=True, on_delete=models.PROTECT, to='core.organization')),
                ('role', models.ForeignKey(null=True, blank=True, on_delete=models.PROTECT, to='core.role')),
            ],
            options={'verbose_name': 'user', 'verbose_name_plural': 'users', 'abstract': False},
            managers=[('objects', django.contrib.auth.models.UserManager())],
        ),
        migrations.CreateModel(
            name='Menu',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=12, unique=True)),
                ('parent', models.PositiveSmallIntegerField()),
                ('main_en', models.CharField(max_length=100)),
                ('main_bn', models.CharField(max_length=100)),
                ('en', models.CharField(max_length=160)),
                ('bn', models.CharField(max_length=200)),
                ('source_roles', models.JSONField(default=list)),
                ('baseline', models.BooleanField(default=True)),
                ('page', models.CharField(max_length=40, blank=True)),
                ('position', models.PositiveSmallIntegerField(default=0)),
                ('active', models.BooleanField(default=True)),
            ],
            options={'ordering': ['parent', 'position']},
        ),
        migrations.CreateModel(
            name='Branding',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name_en', models.CharField(max_length=200, default='Dhaka South City Corporation')),
                ('name_bn', models.CharField(max_length=200, default='ঢাকা দক্ষিণ সিটি কর্পোরেশন')),
                ('theme', models.CharField(max_length=15, default='forest', choices=[('forest', 'Forest Green'), ('navy', 'Corporate Navy'), ('teal', 'Modern Teal'), ('dark', 'Midnight Dark')])),
                ('logo', models.ImageField(upload_to='branding/', blank=True)),
            ],
        ),
        migrations.CreateModel(
            name='Application',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('reference', models.UUIDField(default=uuid.uuid4, unique=True, editable=False)),
                ('kind', models.CharField(max_length=20, choices=[('manufacturer', 'Manufacturer'), ('chassis', 'Chassis'), ('license', 'E-Rickshaw license')])),
                ('state', models.CharField(max_length=40, db_index=True)),
                ('owner', models.ForeignKey(on_delete=models.PROTECT, null=True, blank=True, related_name='applications', to='core.user')),
                ('organization', models.ForeignKey(on_delete=models.PROTECT, null=True, blank=True, to='core.organization')),
                ('title', models.CharField(max_length=200)),
                ('contact', models.CharField(max_length=100, blank=True)),
                ('address', models.TextField(blank=True)),
                ('quantity', models.PositiveIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(500)])),
                ('inspection_date', models.DateField(null=True, blank=True)),
                ('inspection_center', models.CharField(max_length=100, blank=True)),
                ('fitness_reference', models.CharField(max_length=64, unique=True, null=True, blank=True)),
                ('plate_reference', models.CharField(max_length=64, unique=True, null=True, blank=True)),
                ('qr_token', models.UUIDField(default=uuid.uuid4, unique=True, editable=False)),
                ('uv_reference', models.CharField(max_length=64, unique=True, null=True, blank=True)),
                ('print_attempt', models.PositiveIntegerField(default=0)),
                ('tracking', models.CharField(max_length=100, blank=True)),
                ('created', models.DateTimeField(auto_now_add=True)),
                ('updated', models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.CreateModel(
            name='Chassis',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('number', models.CharField(max_length=64, unique=True)),
                ('application', models.ForeignKey(on_delete=models.PROTECT, related_name='allocated_chassis', to='core.application')),
                ('organization', models.ForeignKey(on_delete=models.PROTECT, to='core.organization')),
                ('state', models.CharField(max_length=20, default='allocated')),
                ('buyer', models.ForeignKey(null=True, blank=True, on_delete=models.PROTECT, to='core.user')),
                ('created', models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name='FeeRate',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=20, unique=True)),
                ('amount', models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.01')), MaxValueValidator(Decimal('1000000.00'))])),
            ],
        ),
        migrations.CreateModel(
            name='Invoice',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('application', models.ForeignKey(on_delete=models.PROTECT, related_name='invoices', to='core.application')),
                ('fee', models.CharField(max_length=20)),
                ('amount', models.DecimalField(max_digits=12, decimal_places=2)),
                ('reference', models.UUIDField(default=uuid.uuid4, unique=True, editable=False)),
                ('paid', models.BooleanField(default=False)),
                ('created', models.DateTimeField(auto_now_add=True)),
            ],
            options={'constraints': [models.UniqueConstraint(fields=['application', 'fee'], name='one_invoice_per_fee')]},
        ),
        migrations.CreateModel(
            name='Payment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('invoice', models.OneToOneField(on_delete=models.PROTECT, to='core.invoice')),
                ('reference', models.UUIDField(default=uuid.uuid4, unique=True, editable=False)),
                ('amount', models.DecimalField(max_digits=12, decimal_places=2)),
                ('paid_by', models.ForeignKey(on_delete=models.PROTECT, to='core.user')),
                ('created', models.DateTimeField(auto_now_add=True)),
                ('mode', models.CharField(max_length=10, default='UAT')),
            ],
        ),
        migrations.CreateModel(
            name='Reconciliation',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('payment', models.OneToOneField(on_delete=models.PROTECT, to='core.payment')),
                ('bank_reference', models.CharField(max_length=100, unique=True)),
                ('amount', models.DecimalField(max_digits=12, decimal_places=2)),
                ('prepared_by', models.ForeignKey(on_delete=models.PROTECT, related_name='prepared_reconciliations', to='core.user')),
                ('approved_by', models.ForeignKey(on_delete=models.PROTECT, null=True, blank=True, related_name='approved_reconciliations', to='core.user')),
                ('status', models.CharField(max_length=20, default='pending')),
                ('created', models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name='Audit',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('actor', models.ForeignKey(null=True, on_delete=models.PROTECT, to='core.user')),
                ('application', models.ForeignKey(null=True, blank=True, on_delete=models.PROTECT, to='core.application')),
                ('action', models.CharField(max_length=100)),
                ('detail', models.TextField(blank=True)),
                ('created', models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.AddField(model_name='application', name='vehicle', field=models.ForeignKey(null=True, blank=True, on_delete=models.PROTECT, related_name='applications', to='core.chassis')),
    ]
