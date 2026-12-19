"""Request handlers: validate input, authorize, call domain services, render shared templates."""
from io import BytesIO
import uuid
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.core.cache import cache
from django.core.exceptions import PermissionDenied, ValidationError, ObjectDoesNotExist
from django.db import IntegrityError
from django.db.models import Q, Sum
from django.http import Http404, HttpResponse, FileResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from . import forms, services
from .models import Application, Audit, Branding, Chassis, FeeRate, Invoice, Menu, Organization, Payment, Reconciliation, Role, User
from .permissions import is_master, is_citizen, can, menu_allowed, application_scope, chassis_scope, available_actions
from .workflow import label


def form_page(request,title,form,submit='Save',**extra):
    return render(request,'form.html',{'title':title,'form':form,'submit':submit,**extra})


def process_error(request,exc):
    if isinstance(exc,PermissionDenied):
        raise exc
    if isinstance(exc,ObjectDoesNotExist):
        raise Http404 from exc
    if isinstance(exc,ValidationError):
        messages.error(request,' '.join(exc.messages))
    else:
        messages.error(request,'A conflicting record exists. Refresh and review the latest data.')


def login_page(request,portal):
    allowed = is_master if portal=='master' else is_citizen
    destination = 'master_dashboard' if portal=='master' else 'citizen_dashboard'
    if allowed(request.user):
        return redirect(destination)
    # Keep the two login boundaries distinct; do not silently switch existing sessions.
    if request.user.is_authenticated:
        return render(request,'switch.html',{'title':'Switch portal'})
    form=AuthenticationForm(request,data=request.POST if request.method=='POST' else None)
    if request.method=='POST':
        key='login-attempts:'+portal+':'+request.META.get('REMOTE_ADDR','')
        if cache.get(key,0)>=15:
            form = AuthenticationForm(request)
            messages.error(request,'Too many attempts. Try again in 5 minutes.')
        elif form.is_valid() and allowed(form.get_user()):
            login(request,form.get_user())
            cache.delete(key)
            services.audit(request.user,'login.'+portal)
            return redirect(destination)
        else:
            cache.set(key,cache.get(key,0)+1,300)
            if not form.errors:
                form.add_error(None,'Invalid credentials for this portal.')
    return render(request,'login.html',{'title':'Master Portal Login' if portal=='master' else 'Citizen Login','form':form,'portal':portal})


def master_login(request): return login_page(request,'master')
def citizen_login(request): return login_page(request,'citizen')

@require_POST
def sign_out(request):
    dest='master_login' if is_master(request.user) else 'home'
    logout(request)
    return redirect(dest)

@require_POST
def language(request):
    request.session['language']='bn' if request.POST.get('lang')=='bn' else 'en'
    return redirect('master_dashboard' if is_master(request.user) else 'citizen_dashboard' if is_citizen(request.user) else 'home')


def citizen_register(request):
    if request.user.is_authenticated:
        raise PermissionDenied
    form=forms.CitizenForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        user=form.save(commit=False)
        user.portal='citizen';user.save()
        messages.success(request,'Test account created. Sign in with your username.')
        return redirect('home')
    return form_page(request,'Create citizen account',form,'Register')


def manufacturer_apply(request):
    if request.user.is_authenticated:
        raise PermissionDenied
    form=forms.ManufacturerForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        app=services.submit_manufacturer(form.cleaned_data)
        return render(request,'tracking.html',{'title':'Application submitted','reference':app.reference,'state':app.state})
    return form_page(request,'Manufacturer approval application',form,'Submit application')


def track(request):
    state=None; error=None
    if request.method=='POST':
        try:
            ref=uuid.UUID(request.POST.get('reference',''))
            app=Application.objects.filter(reference=ref,kind='manufacturer').first()
            if app: state=app.state
            else: error='No matching public application.'
        except ValueError:
            error='Enter the complete tracking reference.'
    return render(request,'tracking.html',{'title':'Manufacturer application tracking','state':state,'error':error})


def verify(request,token):
    # Public verification returns minimum data only, never citizen identity or address.
    app=get_object_or_404(Application,qr_token=token,kind='license',state='delivered',plate_reference__isnull=False)
    return render(request,'verify.html',{'title':'Vehicle verification — UAT','app':app})


def logo(request):
    brand=get_object_or_404(Branding,pk=1)
    if not brand.logo: raise Http404
    # Uploaded logos are normalized to PNG before storage. Private media has no public directory route.
    return FileResponse(brand.logo.open('rb'),content_type='image/png')


def master_required(request):
    if not is_master(request.user): raise PermissionDenied


def admin_required(request):
    master_required(request)
    if not request.user.is_superuser: raise PermissionDenied


def dashboard(request):
    qs=application_scope(request.user)
    # Count only visible application records and their invoices.
    stats=[('Applications',qs.count()),('Awaiting your action',sum(bool(available_actions(request.user,a)) for a in qs.iterator())),('Verified UAT payments',Invoice.objects.filter(application__in=qs,paid=True).count()),('UAT collected (BDT)',Invoice.objects.filter(application__in=qs,paid=True).aggregate(total=Sum('amount'))['total'] or 0)]
    return render(request,'dashboard.html',{'title':'Master dashboard' if is_master(request.user) else 'My services','stats':stats,'apps':qs.order_by('-created')[:10]})


def master_dashboard(request):
    if not request.user.is_authenticated: return redirect('master_login')
    master_required(request)
    return dashboard(request)


def citizen_dashboard(request):
    if not request.user.is_authenticated: return redirect('home')
    if not is_citizen(request.user): raise PermissionDenied
    return dashboard(request)


def vehicle_register(request):
    if not is_citizen(request.user): raise PermissionDenied
    form=forms.RegistrationForm(request.POST or None,user=request.user)
    if request.method=='POST' and form.is_valid():
        try:
            app=services.register_vehicle(request.user,form.cleaned_data['chassis'].pk,form.cleaned_data['address'])
            return redirect('application_detail',reference=app.reference)
        except (ValidationError,IntegrityError,ObjectDoesNotExist) as exc: process_error(request,exc)
    return form_page(request,'Initial vehicle registration',form,'Register vehicle')

# Actual stage-filtered work queues; empty or future functions are not mapped.
QUEUES={
 'manufacturer':('manufacturer',None), 'manufacturer_verify':('manufacturer',['submitted']),
 'manufacturer_technical':('manufacturer',['document_verified']), 'manufacturer_recommend':('manufacturer',['technical_pass']),
 'manufacturer_government':('manufacturer',['recommended']), 'manufacturer_issue':('manufacturer',['government_approved']),
 'manufacturer_issued':('manufacturer',['issued']), 'chassis':('chassis',None), 'chassis_approve':('chassis',['submitted']),
 'chassis_fee':('chassis',['fee_due','allocated']), 'registration':('license',None),
 'license_review':('license',['license_review','license_returned']), 'fitness':('license',['fitness_fee_due','fitness_paid','scheduled','reinspection','dmp_pending','fitness_certified']),
 'fitness_schedule':('license',['fitness_paid','reinspection']), 'fitness_inspect':('license',['scheduled']),
 'fitness_results':('license',['dmp_pending','reinspection','fitness_certified']), 'reinspection':('license',['reinspection']),
 'dmp':('license',['dmp_pending']), 'fitness_certified':('license',None),
 'plates':('license',['plate_requested','print_authorized','printed','qc_passed','dispatched','delivered','delivery_failed']),
 'print_queue':('license',['plate_requested','print_authorized']), 'print_qc':('license',['printed']), 'delivery':('license',['qc_passed','dispatched','delivery_failed','delivered']),
 'report_manufacturer':('manufacturer',None),'report_chassis':('chassis',None),'report_license':('license',None),'report_fitness':('license',['fitness_fee_due','fitness_paid','scheduled','reinspection','dmp_pending','fitness_certified']),
}
CHASSIS_PAGES={'chassis_registry':None,'chassis_unused':['allocated'],'production':['allocated','defective'],'produced':['produced','qc_passed','defective','sold'],'production_qc':['produced'],'inventory':['qc_passed'],'sales':['qc_passed'],'sold':['sold'],'report_production':['produced','qc_passed','defective','sold'],'report_sales':['sold']}


def paged(request,qs):
    return Paginator(qs,25).get_page(request.GET.get('page'))


def xlsx(request, title, columns, rows):
    from openpyxl import Workbook
    # Prefix formula-like text to prevent spreadsheet injection from applicant-supplied values.
    def safe(v):
        if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')): return "'"+v
        return v
    book=Workbook(write_only=True); sheet=book.create_sheet('UAT Report');sheet.append(columns)
    for row in rows: sheet.append([safe(v) for v in row])
    stream=BytesIO();book.save(stream);stream.seek(0)
    return FileResponse(stream,as_attachment=True,filename='dscc_uat_report.xlsx')


def master_menu(request,code):
    master_required(request)
    menu=get_object_or_404(Menu,code=code)
    if not menu_allowed(request.user,menu): raise PermissionDenied
    page=menu.page
    if page.startswith('report_') and not can(request.user,'reports.view'):
        raise PermissionDenied
    title=menu.bn if request.session.get('language')=='bn' else menu.en
    if page=='dashboard': return dashboard(request)
    if page in QUEUES or page in {'applications','tasks','report_all'}:
        qs=application_scope(request.user)
        if page in QUEUES:
            kind,states=QUEUES[page];qs=qs.filter(kind=kind)
            if states: qs=qs.filter(state__in=states)
            if page=='fitness_certified': qs=qs.filter(fitness_reference__isnull=False)
        q=request.GET.get('q','').strip()[:100]
        if q: qs=qs.filter(Q(title__icontains=q)|Q(state__icontains=q))
        qs=qs.order_by('-created')
        if page=='tasks': qs=[a for a in qs if available_actions(request.user,a)]
        if page.startswith('report_') and request.GET.get('export')=='xlsx':
            if not can(request.user,'reports.view'): raise PermissionDenied
            return xlsx(request,title,['Reference','Type','Title','Status'],[(str(a.reference),a.kind,a.title,a.state) for a in qs])
        return render(request,'applications.html',{'title':title,'records':paged(request,qs),'report':page.startswith('report_'),'q':q})
    if page=='new_chassis':
        if not can(request.user,'chassis.submit'): raise PermissionDenied
        form=forms.ChassisForm(request.POST or None)
        if request.method=='POST' and form.is_valid():
            return redirect('application_detail',reference=services.submit_chassis(request.user,form.cleaned_data['quantity']).reference)
        return form_page(request,title,form,'Submit chassis application')
    if page in CHASSIS_PAGES:
        qs=chassis_scope(request.user).select_related('organization','buyer')
        states=CHASSIS_PAGES[page]
        if states: qs=qs.filter(state__in=states)
        q=request.GET.get('q','').strip()[:100]
        if q: qs=qs.filter(number__icontains=q)
        if page.startswith('report_') and request.GET.get('export')=='xlsx':
            if not can(request.user,'reports.view'): raise PermissionDenied
            return xlsx(request,title,['Chassis','Organization','State'],[(c.number,c.organization.name,c.state) for c in qs])
        return render(request,'chassis.html',{'title':title,'records':paged(request,qs.order_by('-id')),'manage':can(request.user,'production.manage') and not page.startswith('report_'),'report':page.startswith('report_'),'q':q})
    if page in {'invoices','invoices_due','report_revenue'}:
        qs=Invoice.objects.filter(application__in=application_scope(request.user)).select_related('application')
        if page=='invoices_due': qs=qs.filter(paid=False)
        if page=='report_revenue' and request.GET.get('export')=='xlsx':
            if not can(request.user,'reports.view'): raise PermissionDenied
            return xlsx(request,title,['Invoice','Fee','BDT','Paid'],[(str(i.reference),i.fee,i.amount,i.paid) for i in qs])
        return render(request,'invoices.html',{'title':title,'records':paged(request,qs.order_by('-id')),'report':page=='report_revenue'})
    if page=='reconciliation':
        if not (can(request.user,'reconcile.prepare') or can(request.user,'reconcile.approve')): raise PermissionDenied
        return render(request,'reconciliation.html',{'title':title,'payments':paged(request,Payment.objects.select_related('invoice').order_by('-id')),'prepare':can(request.user,'reconcile.prepare'),'approve':can(request.user,'reconcile.approve')})
    if page=='profile':
        return render(request,'profile.html',{'title':title})
    if page=='password':
        form=PasswordChangeForm(request.user,request.POST or None)
        if request.method=='POST' and form.is_valid():
            user=form.save();update_session_auth_hash(request,user);messages.success(request,'Password updated.');return redirect('master_dashboard')
        return form_page(request,title,form)
    # Management screens are superuser-only in this release, independent of menu grants.
    admin_required(request)
    if page=='users':
        form=forms.InstitutionalForm(request.POST or None)
        if request.method=='POST' and form.is_valid():
            user=form.save(commit=False);user.portal='master';user.save();services.audit(request.user,'user.created',detail=user.username);messages.success(request,'Institutional account created.');return redirect('master_menu',code=code)
        return render(request,'users.html',{'title':title,'form':form,'records':paged(request,User.objects.select_related('role','organization').order_by('username'))})
    if page=='organizations': return render(request,'organizations.html',{'title':title,'records':paged(request,Organization.objects.order_by('name'))})
    if page=='roles': return render(request,'roles.html',{'title':title,'records':Role.objects.exclude(kind='citizen').order_by('name')})
    if page=='menus': return render(request,'menus.html',{'title':title,'records':paged(request,Menu.objects.all())})
    if page=='audit': return render(request,'audit.html',{'title':title,'records':paged(request,Audit.objects.select_related('actor').order_by('-id'))})
    if page=='fees': return render(request,'fees.html',{'title':title,'records':FeeRate.objects.order_by('code')})
    if page=='branding':
        brand,_=Branding.objects.get_or_create(pk=1)
        form=forms.BrandingForm(request.POST or None,request.FILES or None,instance=brand)
        if request.method=='POST' and form.is_valid():
            # Decode then re-encode to remove metadata and ensure actual PNG content.
            from PIL import Image
            from django.core.files.base import ContentFile
            obj=form.save(commit=False)
            if 'logo' in request.FILES:
                with Image.open(request.FILES['logo']) as image:
                    image=image.convert('RGBA');image.thumbnail((512,512));out=BytesIO();image.save(out,format='PNG')
                obj.logo.save(f'{uuid.uuid4().hex}.png',ContentFile(out.getvalue()),save=False)
            obj.save();services.audit(request.user,'branding.updated');messages.success(request,'Branding saved for both portals.');return redirect('master_menu',code=code)
        return form_page(request,title,form,'Save branding',upload=True)
    raise Http404


def application_detail(request,reference):
    app=get_object_or_404(application_scope(request.user),reference=reference)
    actions=[(a,label(a)) for a in available_actions(request.user,app)]
    return render(request,'detail.html',{'title':'Application details','app':app,'actions':actions,'history':Audit.objects.filter(application=app).exclude(action__in=['print','qc_pass','qc_fail'] if is_citizen(request.user) else []).order_by('id'),'invoices':app.invoices.all(),'show_security':is_master(request.user) and (request.user.is_superuser or request.user.role.kind in {'print','qc','dispatch'})})


def application_action(request,reference,action):
    app=get_object_or_404(application_scope(request.user),reference=reference)
    if action not in available_actions(request.user,app): raise PermissionDenied
    form=forms.TransitionForm(request.POST or None,action=action,kind=app.kind)
    if request.method=='POST' and form.is_valid():
        try:
            services.transition(request.user,reference,action,form.cleaned_data)
            messages.success(request,'UAT activity recorded.')
            return redirect('application_detail',reference=reference)
        except (ValidationError,IntegrityError,ObjectDoesNotExist) as exc: process_error(request,exc)
    return form_page(request,label(action),form,'Confirm action',app=app)

@require_POST
def chassis_action(request,pk,action):
    try: services.production_action(request.user,pk,action,request.POST.get('buyer','').strip())
    except (ValidationError,IntegrityError,ObjectDoesNotExist) as exc: process_error(request,exc)
    else: messages.success(request,'Production activity recorded.')
    return redirect('master_dashboard')


def reconcile_prepare(request,pk):
    if not can(request.user,'reconcile.prepare'): raise PermissionDenied
    payment=get_object_or_404(Payment,pk=pk)
    form=forms.ReconcileForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        try: services.prepare_reconciliation(request.user,pk,**form.cleaned_data)
        except (ValidationError,IntegrityError,ObjectDoesNotExist) as exc: process_error(request,exc)
        else: return redirect('master_menu',code='12.9')
    return form_page(request,'Prepare fictional settlement match',form,'Save match',payment=payment)

@require_POST
def reconcile_approve(request,pk):
    try: services.approve_reconciliation(request.user,pk)
    except (ValidationError,IntegrityError,ObjectDoesNotExist) as exc: process_error(request,exc)
    else: messages.success(request,'Reconciliation approved.')
    return redirect('master_menu',code='12.9')

@require_POST
def user_toggle(request,pk):
    admin_required(request)
    user=get_object_or_404(User,pk=pk,is_superuser=False)
    user.is_active=not user.is_active;user.save(update_fields=['is_active']);services.audit(request.user,'user.status',detail=user.username)
    return redirect('master_menu',code='16.2')


def edit_model(request,instance,form_class,title,code):
    admin_required(request)
    form=form_class(request.POST or None,instance=instance)
    if request.method=='POST' and form.is_valid():
        form.save();services.audit(request.user,'configuration.changed',detail=f'{instance.__class__.__name__} {instance.pk}');messages.success(request,'Saved.');return redirect('master_menu',code=code)
    return form_page(request,title,form)


def role_edit(request,pk):
    admin_required(request)
    return edit_model(request,get_object_or_404(Role.objects.exclude(kind='citizen'),pk=pk),forms.RoleForm,'Role permissions','16.6')


def menu_edit(request,pk):
    admin_required(request);return edit_model(request,get_object_or_404(Menu,pk=pk),forms.MenuForm,'Menu configuration','16.8')


def fee_edit(request,pk):
    admin_required(request);return edit_model(request,get_object_or_404(FeeRate,pk=pk),forms.FeeForm,'Fictional UAT fee rate','15.4')


def document(request,reference,kind):
    app=get_object_or_404(application_scope(request.user),reference=reference)
    if kind=='fitness' and app.fitness_reference: value=app.fitness_reference;title='Fitness reference'
    elif kind=='temporary' and app.plate_reference and app.state!='delivered': value=app.plate_reference;title='Temporary plate reference'
    elif kind=='permanent' and app.state=='delivered': value=app.plate_reference;title='Permanent plate record'
    else: raise Http404
    return render(request,'document.html',{'title':title,'value':value,'app':app})


def receipt(request,reference):
    invoice=get_object_or_404(Invoice,reference=reference,application__in=application_scope(request.user),paid=True)
    return render(request,'receipt.html',{'title':'UAT money receipt','invoice':invoice})


def qr_image(request,token):
    app=get_object_or_404(application_scope(request.user),qr_token=token,plate_reference__isnull=False)
    import qrcode
    # Verification only succeeds after recorded delivery. UAT URL is local, not an official plate.
    image=qrcode.make(request.build_absolute_uri(reverse('verify',args=[app.qr_token])))
    stream=BytesIO();image.save(stream,format='PNG');return HttpResponse(stream.getvalue(),content_type='image/png')


def citizen_services(request, section):
    if not is_citizen(request.user):
        raise PermissionDenied
    qs=application_scope(request.user).order_by('-created')
    if section=='applications':
        return render(request,'applications.html',{'title':'My applications','records':paged(request,qs)})
    if section=='vehicles':
        return render(request,'chassis.html',{'title':'My vehicles','records':paged(request,chassis_scope(request.user).order_by('-id'))})
    if section=='payments':
        return render(request,'invoices.html',{'title':'My payments','records':paged(request,Invoice.objects.filter(application__in=qs).select_related('application').order_by('-id'))})
    if section=='documents':
        return render(request,'documents.html',{'title':'My documents','records':paged(request,qs.filter(Q(fitness_reference__isnull=False)|Q(plate_reference__isnull=False)))})
    if section=='delivery':
        return render(request,'applications.html',{'title':'Plate delivery tracking','records':paged(request,qs.filter(plate_reference__isnull=False))})
    if section=='profile':
        return render(request,'profile.html',{'title':'My profile'})
    if section=='password':
        form=PasswordChangeForm(request.user,request.POST or None)
        if request.method=='POST' and form.is_valid():
            user=form.save();update_session_auth_hash(request,user);messages.success(request,'Password updated.');return redirect('citizen_dashboard')
        return form_page(request,'Change password',form)
    raise Http404


def verify_search(request):
    if request.method=='POST':
        try:
            token=uuid.UUID(request.POST.get('reference','').strip())
        except ValueError:
            return render(request,'tracking.html',{'title':'Public vehicle verification','error':'Enter the verification token from a UAT document.'})
        return redirect('verify',token=token)
    return render(request,'tracking.html',{'title':'Public vehicle verification'})
