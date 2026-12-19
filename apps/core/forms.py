"""Validated inputs; never allow clients to supply workflow state or payment amounts."""
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from PIL import Image
from .models import User, Role, Organization, Branding, Menu, FeeRate
from .workflow import ALL_ACTIONS
from .catalog import PAGES

class CitizenForm(UserCreationForm):
    first_name = forms.CharField(label='Full name',max_length=150)
    mobile = forms.RegexField(regex=r'^01[0-9]{9}$',label='Mobile number')
    class Meta:
        model = User
        fields = ['username','first_name','mobile']

class InstitutionalForm(UserCreationForm):
    first_name = forms.CharField(label='Full name',max_length=150)
    organization = forms.ModelChoiceField(queryset=Organization.objects.filter(active=True))
    role = forms.ModelChoiceField(queryset=Role.objects.exclude(kind='citizen'))
    class Meta:
        model = User
        fields = ['username','first_name','designation','organization','role']
    def clean(self):
        data = super().clean()
        org, role = data.get('organization'), data.get('role')
        if org and role and org.kind != role.kind:
            raise ValidationError('Organization type and role type must match.')
        return data

class ManufacturerForm(forms.Form):
    title = forms.CharField(label='Manufacturer name',max_length=200)
    contact = forms.CharField(label='Representative / contact (fictional UAT data)',max_length=100)
    address = forms.CharField(widget=forms.Textarea(attrs={'rows':3}),max_length=500)

class ChassisForm(forms.Form):
    quantity = forms.IntegerField(min_value=1,max_value=500)

class RegistrationForm(forms.Form):
    chassis = forms.ModelChoiceField(queryset=None)
    address = forms.CharField(label='Delivery address (fictional UAT)',max_length=500,widget=forms.Textarea(attrs={'rows':3}))
    def __init__(self,*args,user,**kwargs):
        from .permissions import chassis_scope
        super().__init__(*args,**kwargs)
        self.fields['chassis'].queryset = chassis_scope(user).filter(state='sold')

class TransitionForm(forms.Form):
    remarks = forms.CharField(required=False,max_length=1000,widget=forms.Textarea(attrs={'rows':2}))
    inspection_center = forms.CharField(required=False,max_length=100,label='UAT inspection centre')
    quantity = forms.IntegerField(required=False,min_value=1,max_value=500)
    address = forms.CharField(required=False,max_length=500,widget=forms.Textarea(attrs={'rows':3}),label='Corrected delivery address (optional)')
    inspection_date = forms.DateField(required=False,widget=forms.DateInput(attrs={'type':'date'}))
    tracking = forms.CharField(required=False,max_length=100,label='Tracking reference')
    qr_ok = forms.BooleanField(required=False,label='QR verification recorded')
    uv_ok = forms.BooleanField(required=False,label='UV mark and unique number checked')
    microtext_ok = forms.BooleanField(required=False,label='Microtext DSCC mark checked')
    def __init__(self,*args,action,kind=None,**kwargs):
        super().__init__(*args,**kwargs)
        extra = {'schedule':['inspection_date','inspection_center'], 'resubmit':['quantity'] if kind=='chassis' else ['address'],'dispatch':['tracking'],'qc_pass':['qr_ok','uv_ok','microtext_ok']}.get(action,[])
        for key in list(self.fields):
            if key not in ['remarks']+extra:
                self.fields.pop(key)

class BrandingForm(forms.ModelForm):
    class Meta:
        model = Branding
        fields = ['name_en','name_bn','theme','logo']
        widgets = {'logo': forms.FileInput(attrs={'accept':'image/png,image/jpeg,image/webp'})}
    def clean_logo(self):
        file = self.cleaned_data.get('logo')
        if file and hasattr(file,'content_type'):
            if file.size > 5*1024*1024:
                raise ValidationError('Logo must be 5 MB or smaller.')
            try:
                with Image.open(file) as image:
                    if image.format not in {'PNG','JPEG','WEBP'} or image.width * image.height > 16000000:
                        raise ValidationError('Use PNG, JPEG or WebP up to 16 megapixels.')
                    image.verify()
            except (OSError, Image.DecompressionBombError) as exc:
                raise ValidationError('Invalid image.') from exc
            file.seek(0)
        return file

class RoleForm(forms.ModelForm):
    actions = forms.MultipleChoiceField(choices=[(a,a) for a in ALL_ACTIONS],required=False,widget=forms.CheckboxSelectMultiple)
    menus = forms.MultipleChoiceField(required=False,widget=forms.CheckboxSelectMultiple)
    class Meta:
        model = Role
        fields = ['actions','menus']
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        from .permissions import KIND_ACTIONS
        self.fields['actions'].choices = [(a,a) for a in sorted(KIND_ACTIONS.get(self.instance.kind,set()))]
        from .catalog import ROLE_SPECS, COMMON
        permitted = set(COMMON)
        for kind, _, codes in ROLE_SPECS.values():
            if kind == self.instance.kind:
                permitted.update(codes)
        self.fields['menus'].choices = [(m.code,str(m)) for m in Menu.objects.filter(code__in=permitted).exclude(page='')]
        # Keep the built-in role kind stable; action grants cannot change portal membership.

class MenuForm(forms.ModelForm):
    class Meta:
        model = Menu
        fields = ['en','bn','position','active']

    def clean_active(self):
        active=self.cleaned_data['active']
        if self.instance.code in {'16.8','16.6','16.1','15.15'} and not active:
            raise ValidationError('Keep essential recovery and branding menus available.')
        return active

class FeeForm(forms.ModelForm):
    class Meta:
        model = FeeRate
        fields = ['amount']

class ReconcileForm(forms.Form):
    bank_reference = forms.CharField(max_length=100,label='Fictional bank statement reference')
    amount = forms.DecimalField(max_digits=12,decimal_places=2,min_value=0)
