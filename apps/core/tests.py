"""Integration tests for a separate Django-generated test database.
Run locally after installing requirements. Do NOT point test settings to production.
"""
from django.core.management import call_command
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from .models import User, Role, Organization, Menu, Application, Chassis, Invoice, Payment
from . import services
from .permissions import application_scope


class PortalFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_dscc',verbosity=0)
        cls.admin=User.objects.create_superuser(username='admin',password='LocalTestOnly!12345')
        cls.citizen=User.objects.create_user(username='citizen_a',portal='citizen',password='LocalTestOnly!12345')
        cls.other=User.objects.create_user(username='citizen_b',portal='citizen',password='LocalTestOnly!12345')

    def institutional(self,role_name,username,organization=None):
        role=Role.objects.get(name=role_name)
        organization=organization or Organization.objects.get(name='UAT '+role.kind.title())
        return User.objects.create_user(username=username,password='LocalTestOnly!12345',portal='master',role=role,organization=organization)

    def test_login_boundaries_and_templates(self):
        client=Client()
        self.assertEqual(client.get(reverse('home')).status_code,200)
        self.assertEqual(client.get(reverse('master_login')).status_code,200)
        self.assertNotIn('Initial vehicle registration',client.get(reverse('home')).content.decode())
        response=client.post(reverse('master_login'),{'username':'citizen_a','password':'LocalTestOnly!12345'})
        self.assertEqual(response.status_code,200)
        client.force_login(self.citizen)
        self.assertEqual(client.get(reverse('master_dashboard')).status_code,403)
        self.assertEqual(client.get(reverse('citizen_dashboard')).status_code,200)
        client.force_login(self.admin)
        self.assertEqual(client.get(reverse('citizen_dashboard')).status_code,403)
        self.assertEqual(client.get(reverse('master_menu',args=['15.15'])).status_code,200)
        self.assertEqual(client.get(reverse('master_menu',args=['15.11'])).status_code,403)

    def test_full_transactional_lifecycle(self):
        corp=self.institutional('Corporation Officer','corp')
        tech=self.institutional('Technical Reviewer','tech')
        committee=self.institutional('Committee Member','committee')
        gov=self.institutional('Government Officer','gov')
        m=services.submit_manufacturer({'title':'Fictional Factory','contact':'UAT','address':'UAT address'})
        for actor,action in [(corp,'verify'),(tech,'technical'),(committee,'recommend'),(gov,'government'),(corp,'issue')]:
            m=services.transition(actor,m.reference,action,{})
        factory=self.institutional('Factory Operator','factory',m.organization)
        unrelated=self.institutional('Factory Operator','other_factory',Organization.objects.create(name='Other Factory',kind='factory'))
        c=services.submit_chassis(factory,2)
        self.assertFalse(application_scope(unrelated).filter(pk=c.pk).exists())
        self.assertFalse(Invoice.objects.filter(application=c).exists())
        with self.assertRaises(PermissionDenied): services.transition(factory,c.reference,'pay',{})
        c=services.transition(corp,c.reference,'approve',{})
        self.assertEqual(Chassis.objects.filter(application=c).count(),0)
        c=services.transition(factory,c.reference,'pay',{})
        self.assertEqual(Chassis.objects.filter(application=c).count(),2)
        with self.assertRaises(PermissionDenied): services.transition(factory,c.reference,'pay',{})
        ch=Chassis.objects.filter(application=c).first()
        for action in ('produce','pass','sell'):
            services.production_action(factory,ch.pk,action,self.citizen.username)
        a=services.register_vehicle(self.citizen,ch.pk,'Fictional address')
        self.assertFalse(application_scope(self.other).filter(pk=a.pk).exists())
        self.assertEqual(Client().get(reverse('application_detail',args=[a.reference])).status_code,404)
        with self.assertRaises(ValidationError): services.register_vehicle(self.citizen,ch.pk,'Duplicate')
        fit=self.institutional('Fitness Inspector','fit')
        dmp=self.institutional('DMP Officer','dmp')
        printer=self.institutional('Print Operator','print')
        qc=self.institutional('Quality Controller','qc')
        dispatch=self.institutional('Dispatch Officer','dispatch')
        for actor,action,data in [
          (self.citizen,'pay',{}),(self.citizen,'apply_fitness',{}),(self.citizen,'pay',{}),
          (fit,'schedule',{'inspection_date':timezone.localdate(),'inspection_center':'Test centre'}),
          (fit,'pass',{}),(dmp,'countersign',{}),(self.citizen,'apply_license',{}),
          (corp,'approve',{}),(self.citizen,'pay',{}),(printer,'authorize',{}),(printer,'print',{})]:
            a=services.transition(actor,a.reference,action,data)
        with self.assertRaises(ValidationError): services.transition(qc,a.reference,'qc_pass',{'qr_ok':True})
        a=services.transition(qc,a.reference,'qc_pass',{'qr_ok':True,'uv_ok':True,'microtext_ok':True})
        a=services.transition(dispatch,a.reference,'dispatch',{'tracking':'UAT-TRACK'})
        a=services.transition(dispatch,a.reference,'deliver',{})
        self.assertEqual(a.state,'delivered')
        self.assertEqual(Payment.objects.filter(invoice__application=a).count(),3)
        response=Client().get(reverse('verify',args=[a.qr_token]))
        self.assertEqual(response.status_code,200)
        self.assertNotContains(response,'Fictional address')
        preparer=self.institutional('Accounts Preparer','preparer')
        approver=self.institutional('Accounts Approver','approver')
        payment=Payment.objects.filter(invoice__application=a).first()
        services.prepare_reconciliation(preparer,payment.pk,'UAT-SETTLE',payment.amount)
        with self.assertRaises(PermissionDenied): services.approve_reconciliation(preparer,payment.reconciliation.pk)
        services.approve_reconciliation(approver,payment.reconciliation.pk)
        payment.reconciliation.refresh_from_db()
        self.assertEqual(payment.reconciliation.status,'approved')
