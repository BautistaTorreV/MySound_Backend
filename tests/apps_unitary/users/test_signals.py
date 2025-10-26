import time
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils.timezone import now, timedelta
from apps.users.models import User, UserProfile, AuditLog, Ban, APIKey, Session
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.test.client import RequestFactory
import os
from dotenv import load_dotenv

load_dotenv()

class TestUserSignals(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_USER_EMAIL"), username=os.getenv("TEST_USER_NAME"), password=os.getenv("TEST_USER_PASSWORD"))
        self.admin = User.objects.create_superuser(email=os.getenv("TEST_ADMIN_EMAIL"), username=os.getenv("TEST_ADMIN_NAME"), password=os.getenv("TEST_ADMIN_PASSWORD"))
        self.factory = RequestFactory()

    def test_create_user_profile_signal(self):
        
        new_user = User.objects.create_user(username=os.getenv("TEST_STRANGER_NAME"), email=os.getenv("TEST_STRANGER_EMAIL"), password=os.getenv("TEST_STRANGER_PASSWORD"))
        new_user.save()  
        
        profile_exists = UserProfile.objects.filter(user=new_user).exists()
        self.assertTrue(profile_exists, "El perfil de usuario no fue creado automáticamente.")

        audit_entry = AuditLog.objects.filter(user=new_user, action="Perfil creado automáticamente").exists()
        self.assertTrue(audit_entry, "No se registró la creación del perfil en AuditLog.")

    def test_update_user_profile_signal(self):
        
        self.user.username = "updateduser"
        self.user.save()

        audit_entry = AuditLog.objects.filter(user=self.user, action="Perfil actualizado").exists()
        self.assertTrue(audit_entry, "No se registró la actualización del perfil en AuditLog.")

    def test_log_user_login_signal(self):
        
        request = self.factory.post("/login/")
        request.META["HTTP_USER_AGENT"] = "TestAgent"
        request.META["REMOTE_ADDR"] = "192.168.1.100"

        user_logged_in.send(sender=self.user.__class__, request=request, user=self.user)

        audit_entry = AuditLog.objects.filter(user=self.user, action="Inicio de sesión exitoso").first()
        self.assertIsNotNone(audit_entry, "No se registró el inicio de sesión en AuditLog.")
        self.assertEqual(audit_entry.ip_address, "192.168.1.100")
        self.assertEqual(audit_entry.user_agent, "TestAgent")

    def test_log_user_logout_signal(self):
        
        request = self.factory.post("/logout/")
        request.META["HTTP_USER_AGENT"] = "TestAgent"
        request.META["REMOTE_ADDR"] = "192.168.1.100"

        user_logged_out.send(sender=self.user.__class__, request=request, user=self.user)

        audit_entry = AuditLog.objects.filter(user=self.user, action="Cierre de sesión exitoso").first()
        self.assertIsNotNone(audit_entry, "No se registró el cierre de sesión en AuditLog.")
        self.assertEqual(audit_entry.ip_address, "192.168.1.100")
        self.assertEqual(audit_entry.user_agent, "TestAgent")

    def test_deactivate_banned_user_signal(self):
     
     ban = Ban.objects.create(banned_by=self.admin, reason="Misconduct", is_permanent=True)  
     self.user.bans.add(ban) 

     self.user.refresh_from_db()  
     self.assertFalse(self.user.is_active, "El usuario no fue desactivado después del baneo.")

     audit_entry = AuditLog.objects.filter(user=self.user, action__icontains="Usuario baneado").exists()
     self.assertTrue(audit_entry, "No se registró el baneo en AuditLog.")

    def test_reactivate_unbanned_user_signal(self):
     
     ban = Ban.objects.create(banned_by=self.admin, reason="Misconduct", is_permanent=True)
     self.user.bans.add(ban) 
     self.user.save()

     print(f"🔍 Usuario {self.user.id} antes de eliminar baneo: is_active={self.user.is_active}")

     self.user.bans.remove(ban)  

     time.sleep(0.2)  
     self.user.refresh_from_db()  

     print(f"✅ Usuario {self.user.id} después de eliminar baneo: is_active={self.user.is_active}")

     self.assertTrue(self.user.is_active, "El usuario no fue reactivado después de eliminar su baneo.")

     
     all_logs = AuditLog.objects.all()
     print("📌 Todos los AuditLog registrados después del desbaneo:")
     for log in all_logs:
        print(f" - {log.action} - user_id: {log.user_id}")

     audit_entry = AuditLog.objects.filter(
        user=self.user, action="Usuario desbaneado"
     ).exists()

     print(f"🔍 AuditLog registrado para desbaneo: {audit_entry}")
     self.assertTrue(audit_entry, "No se registró el desbaneo en AuditLog.")

    def test_delete_user_sessions_signal(self):
     
     session = Session.objects.create(
        user=self.user,
        device_info="iPhone",
        ip_address="192.168.1.100",
        created_at=now(),
        expires_at=now() + timedelta(days=1)
     )
     session.save()

     
     user_id = self.user.id  
     self.user.delete()
     

     time.sleep(0.2) 


     audit_entry_correct_user = AuditLog.objects.filter(
        stored_user_id=user_id, action__icontains="Sesiones eliminadas"
     ).exists()
     

   
     self.assertTrue(audit_entry_correct_user, "No se registró la eliminación de sesiones en AuditLog.")


    
    def test_revoke_user_api_keys_signal(self):
     
     api_key = APIKey.objects.create()
     api_key.save()

     self.user.api_keys.add(api_key) 
     self.user.save()

     print(f"🔍 API Key {api_key.id} asignada a usuario {self.user.id} (Estado actual: {api_key.is_active})")

     user_id = self.user.id  
     self.user.delete()

     time.sleep(0.2)  

     api_key.refresh_from_db()  
     print(f"🔍 API Key {api_key.id} después de eliminar usuario: Estado actual {api_key.is_active}")

     
     all_logs = AuditLog.objects.all()
     print("📌 Todos los AuditLog registrados después de la eliminación:")
     for log in all_logs:
        print(f" - {log.action} - stored_user_id: {log.stored_user_id}")

     audit_entry = AuditLog.objects.filter(
        stored_user_id=user_id, action="API Keys revocadas tras la eliminación del usuario"
     ).exists()

     print(f"🔍 AuditLog registrado: {audit_entry}")
     self.assertTrue(audit_entry, "No se registró la revocación de API Keys en AuditLog.")


    def test_log_password_change_signal(self):
     
     self.user.set_password("newpassword123")  
     self.user.save()

     self.user.refresh_from_db()  

     audit_entry = AuditLog.objects.filter(user=self.user, action="Cambio de contraseña").exists()
     self.assertTrue(audit_entry, "No se registró el cambio de contraseña en AuditLog.")