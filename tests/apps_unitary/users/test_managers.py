from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.users.models import UserProfile, Role, Ban, Session, AuditLog, PasswordResetToken
import os
from dotenv import load_dotenv

load_dotenv()
User = get_user_model()

class UserManagerTest(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_USER_EMAIL"), username=os.getenv("TEST_USER_NAME"), password=os.getenv("TEST_USER_PASSWORD"))
        self.superuser = User.objects.create_superuser(email=os.getenv("TEST_ADMIN_EMAIL"), username=os.getenv("TEST_ADMIN_NAME"), password=os.getenv("TEST_ADMIN_PASSWORD"))
        
    def test_create_user(self):
        self.assertEqual(self.user.email, os.getenv("TEST_USER_EMAIL"))
        self.assertFalse(self.user.is_superuser)

    def test_create_superuser(self):
     self.assertEqual(self.superuser.role.name, os.getenv("TEST_ADMIN_NAME"))
     self.assertTrue(self.superuser.is_superuser)

    def test_get_active_users(self):
        active_users = User.objects.get_active_users()
        self.assertIn(self.user, active_users)

class UserProfileManagerTest(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_PROFILE_EMAIL"), username=os.getenv("TEST_PROFILE_NAME"), password=os.getenv("TEST_PROFILE_PASSWORD"))
        self.profile = UserProfile.objects.filter(user=self.user).first()
        if not self.profile:
           self.profile = UserProfile.objects.create(user=self.user, bio="Hello World")
    
    def test_get_profile_by_user(self):
        profile = UserProfile.objects.get_profile_by_user(self.user)
        self.assertEqual(profile, self.profile)

class RoleManagerTest(TestCase):
    
    def setUp(self):
        self.role = Role.objects.create(name="Moderator")

    def test_get_role_by_name(self):
        role = Role.objects.get_role_by_name("Moderator")
        self.assertEqual(role, self.role)

class BanManagerTest(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_BANNED_EMAIL"), username=os.getenv("TEST_BANNED_NAME"), password=os.getenv("TEST_BANNED_PASSWORD"))
        self.ban = Ban.objects.create(user=self.user, is_permanent=True, start_date=timezone.now())
        self.user.bans.add(self.ban)
    def test_is_user_banned(self):
        self.assertTrue(Ban.objects.is_user_banned(self.user))

class SessionManagerTest(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_SESSION_EMAIL"), username=os.getenv("TEST_SESSION_NAME"), password=os.getenv("TEST_SESSION_PASSWORD"))
        self.session = Session.objects.create(
        user=self.user, ip_address="127.0.0.1",
        expires_at=timezone.now() + timezone.timedelta(hours=1)
        )
    
    def test_invalidate_all_sessions(self):
        Session.objects.invalidate_all_sessions(self.user)
        self.session.refresh_from_db()
        self.assertLessEqual(self.session.expires_at, timezone.now())

class AuditLogManagerTest(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_AUDIT_EMAIL"), username=os.getenv("TEST_AUDIT_NAME"), password=os.getenv("TEST_AUDIT_PASSWORD"))
    
    def test_log_action(self):
        log = AuditLog.objects.log_action(user=self.user, action="LOGIN", ip_address="127.0.0.1", user_agent="TestAgent")
        self.assertEqual(log.action, "LOGIN")


class PasswordResetTokenManagerTest(TestCase):
    
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_RESET_EMAIL"), username=os.getenv("TEST_RESET_NAME"), password=os.getenv("TEST_RESET_PASSWORD"))
        self.token = PasswordResetToken.objects.create(user=self.user, expires_at=timezone.now() + timezone.timedelta(hours=1))
    
    def test_invalidate_reset_token(self):
        PasswordResetToken.objects.invalidate_reset_token(self.token)
        self.token.refresh_from_db()
        self.assertLessEqual(self.token.expires_at, timezone.now())
