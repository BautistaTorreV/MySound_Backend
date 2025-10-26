from django.test import TestCase
from django.utils import timezone
from apps.users.models import User, UserProfile, PasswordResetToken, Session, Ban, AuditLog, Role, UserPreferences, APIKey
import uuid
from datetime import timedelta
import os
from dotenv import load_dotenv

load_dotenv()

class TestUserModel(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_USER_EMAIL"), username=os.getenv("TEST_USER_NAME"), password=os.getenv("TEST_USER_PASSWORD"))

    def test_create_user(self):
        self.assertEqual(self.user.email, os.getenv("TEST_USER_EMAIL"))
        self.assertTrue(self.user.check_password(os.getenv("TEST_USER_PASSWORD")))

    def test_create_superuser(self):
        admin = User.objects.create_superuser(email=os.getenv("TEST_ADMIN_EMAIL"), username=os.getenv("TEST_ADMIN_NAME"), password=os.getenv("TEST_ADMIN_PASSWORD"))
        self.assertTrue(admin.is_superuser)
        self.assertEqual(admin.role.name, "admin") 
        self.assertTrue(admin.is_superuser)  


class TestUserProfile(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_PROFILE_EMAIL"), username=os.getenv("TEST_PROFILE_NAME"), password=os.getenv("TEST_PROFILE_PASSWORD"))

        self.profile, created = UserProfile.objects.get_or_create(
            user=self.user,
            defaults={"bio": "Test bio", "profile_picture": "http://example.com/pic.jpg"}
        )

    def test_update_profile(self):
        self.profile.update_profile({"bio": "Updated bio", "profile_picture": "http://example.com/newpic.jpg"})
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.bio, "Updated bio")
        self.assertEqual(self.profile.profile_picture, "http://example.com/newpic.jpg")

class TestPasswordReset(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_RESET_EMAIL"), username=os.getenv("TEST_RESET_NAME"), password=os.getenv("TEST_RESET_PASSWORD"))
        self.reset_token = PasswordResetToken.objects.create(user=self.user, token=str(uuid.uuid4()),
                                                              created_at=timezone.now(),
                                                              expires_at=timezone.now() + timedelta(hours=1))

    def test_generate_reset_token(self):
        token = self.reset_token.generate_reset_token()
        self.assertIsInstance(token, str)

    def test_validate_reset_token(self):
        self.assertTrue(self.reset_token.validate_reset_token())


class TestSessionManagement(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_SESSION_EMAIL"), username=os.getenv("TEST_SESSION_NAME"), password=os.getenv("TEST_SESSION_PASSWORD"))
        self.session = Session.objects.create(user=self.user, device_info="iPhone", ip_address="192.168.1.1", 
                                              created_at=timezone.now(), expires_at=timezone.now() + timedelta(days=1))

    def test_invalidate_session(self):
        self.session.invalidate_session()
        self.session.refresh_from_db()
        self.assertFalse(self.session.is_active)

class TestUserBans(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(email=os.getenv("TEST_ADMIN_EMAIL"), username=os.getenv("TEST_ADMIN_NAME"), password=os.getenv("TEST_ADMIN_PASSWORD"))
        self.user = User.objects.create_user(email=os.getenv("TEST_BANNED_EMAIL"), username=os.getenv("TEST_BANNED_NAME"), password=os.getenv("TEST_BANNED_PASSWORD"))
        self.ban = Ban.objects.create(banned_by=self.admin, reason="Violation of terms", start_date=timezone.now())
        self.user.bans.add(self.ban)  

    def test_ban_user(self):
        self.assertIn(self.ban, self.user.bans.all())  

    def test_unban_user(self):
        
        self.user.bans.remove(self.ban)  
        self.assertFalse(self.user.bans.exists())  



class TestRoleModel(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_ROLE_EMAIL"), username=os.getenv("TEST_ROLE_NAME"), password=os.getenv("TEST_ROLE_PASSWORD"))
        self.role = Role.objects.create(name="Admin", description="Administrador del sistema")

    def test_assign_role(self):
        self.role.assign_role(self.user)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, self.role)


class TestUserPreferences(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_PREFERENCES_EMAIL"), username=os.getenv("TEST_PREFERENCES_NAME"), password=os.getenv("TEST_PREFERENCES_PASSWORD"))
        self.preferences = UserPreferences.objects.create(user=self.user, language="en", theme="dark")

    def test_update_preferences(self):
        self.preferences.update_preferences(language="es", theme="light")
        self.preferences.refresh_from_db()
        self.assertEqual(self.preferences.language, "es")
        self.assertEqual(self.preferences.theme, "light")


class TestAPIKey(TestCase):
    def setUp(self):
        self.api_key = APIKey.objects.create()

    def test_generate_key(self):
        key = self.api_key.generate_key()
        self.assertIsInstance(key, str)
        self.assertTrue(self.api_key.is_active)

    def test_revoke_key(self):
        self.api_key.revoke_key()
        self.assertFalse(self.api_key.is_active)

    def test_validate_key(self):
        self.assertTrue(self.api_key.is_valid())
        self.api_key.revoke_key()
        self.assertFalse(self.api_key.is_valid())


class TestAuditLog(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_LOG_EMAIL"), username=os.getenv("TEST_LOG_NAME"), password=os.getenv("TEST_LOG_PASSWORD"))
        self.log = AuditLog.objects.create(
            user=self.user, action="Test Action", ip_address="192.168.1.1", user_agent="Mozilla"
        )

    def test_log_creation(self):
        self.assertEqual(self.log.user, self.user)
        self.assertEqual(self.log.action, "Test Action")

    def test_get_logs_for_user(self):
        logs = AuditLog.get_logs_for_user(self.user)
        self.assertIn(self.log, logs)

    def test_get_recent_logs(self):
        recent_logs = AuditLog.get_recent_logs(limit=5)
        self.assertIn(self.log, recent_logs)