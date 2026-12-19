"""Transactional domain services. No gateway calls, credentials or real financial posting."""
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from .models import Application, Audit, Chassis, FeeRate, Invoice, Organization, Payment, Reconciliation
from .permissions import application_scope, chassis_scope, can, can_act, is_citizen, is_master, active_menu_codes
from .workflow import FEES, get_rule


def audit(actor, action, application=None, detail=''):
    Audit.objects.create(actor=actor, action=action, application=application, detail=detail)


def create_invoice(application):
    fee = FEES.get(application.state)
    if not fee:
        return
    rate = FeeRate.objects.get(code=fee)
    amount = rate.amount * (application.quantity if fee == 'chassis' else 1)
    if amount <= 0:
        raise ValidationError('Fee must be positive.')
    # Snapshot the approved rate; later configuration changes do not modify invoices.
    Invoice.objects.get_or_create(application=application, fee=fee, defaults={'amount':amount})


@transaction.atomic
def submit_manufacturer(data):
    app = Application.objects.create(kind='manufacturer', state='submitted', title=data['title'], contact=data['contact'], address=data['address'])
    audit(None,'manufacturer.submitted',app)
    return app


@transaction.atomic
def submit_chassis(user, quantity):
    if not (is_master(user) and not user.is_superuser and user.role.kind == 'factory' and can(user,'chassis.submit')):
        raise PermissionDenied
    if not 1 <= quantity <= 500:
        raise ValidationError('UAT quantity must be between 1 and 500.')
    app = Application.objects.create(kind='chassis',state='submitted',title=user.organization.name,owner=user,organization=user.organization,quantity=quantity)
    audit(user,'chassis.submitted',app)
    return app


@transaction.atomic
def register_vehicle(user, chassis_id, address):
    if not is_citizen(user):
        raise PermissionDenied
    vehicle = chassis_scope(user).select_for_update().get(pk=chassis_id, state='sold')
    # Lock the vehicle first, so parallel registrations cannot create two active applications.
    if Application.objects.filter(kind='license',vehicle=vehicle).exclude(state='rejected').exists():
        raise ValidationError('A registration already exists for this chassis.')
    app = Application.objects.create(kind='license',state='general_fee_due',title=vehicle.number,owner=user,organization=vehicle.organization,vehicle=vehicle,address=address)
    create_invoice(app)
    audit(user,'vehicle.registration',app)
    return app


@transaction.atomic
def transition(user, reference, action, data):
    # Lock the record and re-check both state and permissions inside the transaction.
    app = application_scope(user).select_for_update().get(reference=reference)
    rule = get_rule(app.kind,app.state,action)
    if not rule or not can_act(user,app,action,rule[1]):
        raise PermissionDenied('Action not allowed for this state.')
    previous = app.state
    target = rule[0]
    remarks = data.get('remarks','').strip()
    if action in {'reject','return','fail','qc_fail','failed_delivery'} and not remarks:
        raise ValidationError('Enter a reason before returning or rejecting an application.')
    if action == 'schedule':
        inspection_date = data.get('inspection_date')
        if not inspection_date or inspection_date < timezone.localdate():
            raise ValidationError('Select an inspection date today or later.')
        center = data.get('inspection_center','').strip()
        if not center:
            raise ValidationError('Enter the inspection centre.')
        app.inspection_date = inspection_date
        app.inspection_center = center
    if action in {'pass','fail'} and (not app.inspection_date or app.inspection_date > timezone.localdate()):
        raise ValidationError('The inspection date has not arrived.')
    if action == 'resubmit':
        if app.kind == 'chassis' and data.get('quantity') is not None:
            app.quantity = data['quantity']
        if app.kind == 'license' and data.get('address','').strip():
            app.address = data['address'].strip()
    if action == 'pay':
        fee = FEES[previous]
        invoice = Invoice.objects.select_for_update().get(application=app,fee=fee)
        if invoice.paid or Payment.objects.filter(invoice=invoice).exists():
            raise ValidationError('This invoice is already paid.')
        Payment.objects.create(invoice=invoice,amount=invoice.amount,paid_by=user,mode='UAT')
        invoice.paid = True
        invoice.save(update_fields=['paid'])
        if app.kind == 'chassis':
            # Deterministic unique identifiers tied to the immutable application ID.
            Chassis.objects.bulk_create([Chassis(number=f'UAT-CH-{app.pk:08d}-{n:03d}', application=app, organization=app.organization) for n in range(1,app.quantity+1)])
        if target == 'plate_requested':
            app.plate_reference = f'UAT-PL-{app.pk:08d}'
    if app.kind == 'manufacturer' and action == 'issue':
        if Organization.objects.filter(name=app.title).exists():
            raise ValidationError('An organization with this name already exists. Review duplicate application.')
        app.organization = Organization.objects.create(name=app.title,kind='factory')
    if action == 'countersign':
        app.fitness_reference = f'UAT-FIT-{app.pk:08d}'
    if action == 'print':
        app.print_attempt += 1
        # Test tracking identifier only, not a real manufacturing security number.
        app.uv_reference = f'UAT-UV-{app.pk:08d}-{app.print_attempt:03d}'
        remarks = f'Attempt {app.print_attempt}; {app.uv_reference}. {remarks}'
    if action == 'qc_pass':
        if not app.uv_reference or not all(data.get(k) for k in ('qr_ok','uv_ok','microtext_ok')):
            raise ValidationError('Record all three security checks before passing QC.')
        remarks = f'Attempt {app.print_attempt}: QR, UV and microtext checks recorded as passed. {remarks}'
    if action == 'dispatch':
        if not data.get('tracking','').strip():
            raise ValidationError('Enter the UAT tracking reference.')
        app.tracking = data['tracking'].strip()
    app.state = target
    app.save()
    create_invoice(app)
    audit(user,action,app,f'{previous} → {target}. {remarks}')
    return app


@transaction.atomic
def production_action(user, pk, action, buyer_username=''):
    required = {'produce':'5.1','rework':'5.1','pass':'5.5','fail':'5.5','sell':'5.8'}.get(action)
    if not can(user,'production.manage') or required not in active_menu_codes(user):
        raise PermissionDenied
    chassis = chassis_scope(user).select_for_update().get(pk=pk)
    valid = {('allocated','produce'):'produced',('produced','pass'):'qc_passed',('produced','fail'):'defective',('defective','rework'):'produced',('qc_passed','sell'):'sold'}
    target = valid.get((chassis.state,action))
    if not target:
        raise ValidationError('Invalid production transition.')
    if action == 'sell':
        from .models import User
        buyer = User.objects.filter(username=buyer_username,portal='citizen',is_active=True).first()
        if not buyer:
            raise ValidationError('Use an existing active UAT citizen username.')
        chassis.buyer = buyer
    chassis.state = target
    chassis.save()
    audit(user,f'production.{action}',chassis.application,chassis.number)


@transaction.atomic
def prepare_reconciliation(user, payment_id, bank_reference, amount):
    if not can(user,'reconcile.prepare'):
        raise PermissionDenied
    payment = Payment.objects.select_for_update().get(pk=payment_id)
    if Reconciliation.objects.filter(payment=payment).exists() or Reconciliation.objects.filter(bank_reference=bank_reference).exists():
        raise ValidationError('Payment or bank reference already reconciled.')
    record = Reconciliation.objects.create(payment=payment, bank_reference=bank_reference, amount=amount, prepared_by=user, status='pending' if amount == payment.amount else 'mismatch')
    audit(user,'reconciliation.prepare',payment.invoice.application,record.status)


@transaction.atomic
def approve_reconciliation(user, pk):
    if not can(user,'reconcile.approve'):
        raise PermissionDenied
    record = Reconciliation.objects.select_for_update().get(pk=pk)
    if record.prepared_by_id == user.pk or record.status != 'pending' or record.amount != record.payment.amount:
        raise ValidationError('Independent approval of a matching transaction is required.')
    record.status = 'approved'
    record.approved_by = user
    record.save(update_fields=['status','approved_by'])
    audit(user,'reconciliation.approve',record.payment.invoice.application)
