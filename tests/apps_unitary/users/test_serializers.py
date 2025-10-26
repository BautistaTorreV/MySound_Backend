from django.test import TestCase
from apps.users.models import (
    User, UserProfile, PasswordResetToken,
    Session, AuditLog, Role, Ban, APIKey, UserPreferences
)
from apps.users.serializers import (
    UserProfileSerializer, UserPreferencesSerializer, BanSerializer,
    APIKeySerializer, SessionSerializer, AuditLogSerializer, RoleSerializer
)
from django.utils import timezone
import os
from dotenv import load_dotenv

load_dotenv()


class UserProfileSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_PROFILE_EMAIL"), username=os.getenv("TEST_PROFILE_NAME"), password=os.getenv("TEST_PROFILE_PASSWORD"))
        
        
        UserProfile.objects.filter(user=self.user).delete()
        
        
        self.profile = UserProfile.objects.create(user=self.user, bio="Test bio", profile_picture="http://example.com/pic.jpg")

    def test_serialization(self):
        serializer = UserProfileSerializer(self.profile)
        self.assertEqual(serializer.data['bio'], "Test bio")
        self.assertEqual(serializer.data['profile_picture'], "http://example.com/pic.jpg")

class UserPreferencesSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_PREFERENCES_EMAIL"), username=os.getenv("TEST_PREFERENCES_NAME"), password=os.getenv("TEST_PREFERENCES_PASSWORD"))
        self.preferences = UserPreferences.objects.create(user=self.user, language="en", theme="dark")

    def test_serialization(self):
        serializer = UserPreferencesSerializer(self.preferences)
        self.assertEqual(serializer.data['language'], "en")
        self.assertEqual(serializer.data['theme'], "dark")


class BanSerializerTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(email=os.getenv("TEST_ADMIN_EMAIL"), username=os.getenv("TEST_ADMIN_NAME"), password=os.getenv("TEST_ADMIN_PASSWORD"))
        self.user = User.objects.create_user(email=os.getenv("TEST_BANNED_EMAIL"), username=os.getenv("TEST_BANNED_NAME"), password=os.getenv("TEST_BANNED_PASSWORD"))
        self.ban = Ban.objects.create(banned_by=self.admin, reason="Violation", is_permanent=True)

    def test_serialization(self):
        serializer = BanSerializer(self.ban)
        self.assertEqual(serializer.data['reason'], "Violation")
        self.assertTrue(serializer.data['is_permanent'])


class APIKeySerializerTest(TestCase):
    def setUp(self):
        self.api_key = APIKey.objects.create()

    def test_serialization(self):
        serializer = APIKeySerializer(self.api_key)
        self.assertTrue(serializer.data['is_active'])


class SessionSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_SESSION_EMAIL"), username=os.getenv("TEST_SESSION_NAME"), password=os.getenv("TEST_SESSION_PASSWORD"))
        self.session = Session.objects.create(user=self.user, device_info="iPhone", ip_address="192.168.1.1",
                                              created_at=timezone.now(), expires_at=timezone.now() + timezone.timedelta(days=1))

    def test_serialization(self):
        serializer = SessionSerializer(self.session)
        self.assertEqual(serializer.data['device_info'], "iPhone")
        self.assertEqual(serializer.data['ip_address'], "192.168.1.1")


class AuditLogSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email=os.getenv("TEST_AUDIT_EMAIL"), username=os.getenv("TEST_AUDIT_NAME"), password=os.getenv("TEST_AUDIT_PASSWORD"))
        self.log = AuditLog.objects.create(user=self.user, action="Login", ip_address="127.0.0.1", user_agent="Mozilla")

    def test_serialization(self):
        serializer = AuditLogSerializer(self.log)
        self.assertEqual(serializer.data['action'], "Login")
        self.assertEqual(serializer.data['ip_address'], "127.0.0.1")


class RoleSerializerTest(TestCase):
    def setUp(self):
        self.role = Role.objects.create(name="Admin", description="Admin role")

    def test_serialization(self):
        serializer = RoleSerializer(self.role)
        self.assertEqual(serializer.data['name'], "Admin")
        self.assertEqual(serializer.data['description'], "Admin role")