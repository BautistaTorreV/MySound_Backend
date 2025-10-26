from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from apps.users.models import User, Ban, APIKey, PasswordResetToken, UserProfile, Role
import uuid
import os
from dotenv import load_dotenv

load_dotenv()


class TestRegisterLogin(APITestCase):

    def setUp(self):
        self.admin_role, _ = Role.objects.get_or_create(name="admin", defaults={"description": "Administrador"})
        self.user_role, _ = Role.objects.get_or_create(name="user", defaults={"description": "Usuario normal"})

    def test_register_user(self):
        url = reverse("user-register")  
        data = {
            "email": "uniqueuser@example.com",  
            "username": "uniqueuser",
            "password": "securepassword123",
            "confirm_password": "securepassword123"  
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)  

    def test_login_user(self):
        email = os.getenv("TEST_USER_EMAIL") or "test@example.com"
        username = os.getenv("TEST_USER_NAME") or "testuser"
        password = os.getenv("TEST_USER_PASSWORD") or "password123"
        user = User.objects.create_user(email=email, username=username, password=password)
        user.role = self.user_role
        user.save()

        url = reverse("user-login")
        data = {"login": email, "password": password}
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)


class TestUserProfile(APITestCase):

    def setUp(self):
        self.user_role, _ = Role.objects.get_or_create(name="user")
        self.user = User.objects.create_user(email=os.getenv("TEST_PROFILE_EMAIL"), username=os.getenv("TEST_PROFILE_NAME"), password=os.getenv("TEST_PROFILE_PASSWORD"))
        self.user.role = self.user_role
        self.user.save()

        
        UserProfile.objects.filter(user=self.user).delete()

        
        self.profile = UserProfile.objects.create(
            user=self.user,
            bio="Test bio",
            profile_picture="http://example.com/pic.jpg"
        )

        self.client.force_authenticate(user=self.user)  

    def test_get_profile(self):
        url = reverse("user-profile")  
        response = self.client.get(url)
        print("Response data:", response.data)  
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data.get("bio"), "Test bio")  
        self.client.force_authenticate(user=self.user)
        url = reverse("user-profile")  
        data = {"bio": "Updated bio"}
        response = self.client.patch(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["bio"], "Updated bio")



class TestUserManagement(APITestCase):

    def setUp(self):
        self.admin_role, _ = Role.objects.get_or_create(name="admin")
        self.user_role, _ = Role.objects.get_or_create(name="user")

        self.admin = User.objects.create_superuser(email=os.getenv("TEST_ADMIN_EMAIL"), username=os.getenv("TEST_ADMIN_NAME"), password=os.getenv("TEST_ADMIN_PASSWORD"))
        self.admin.role = self.admin_role
        self.admin.save()

        self.user = User.objects.create_user(email=os.getenv("TEST_USER_EMAIL"), username=os.getenv("TEST_USER_NAME"), password=os.getenv("TEST_USER_PASSWORD"))
        self.user.role = self.user_role
        self.user.save()

        self.client.force_authenticate(user=self.admin)

    def test_list_users(self):
        url = reverse("user-list")  
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)


    def test_get_user_detail(self):
        url = reverse("user-detail", args=[self.user.id])  
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], "test@example.com")

class TestUserBan(APITestCase):

    def setUp(self):
        self.admin_role, _ = Role.objects.get_or_create(name="admin", defaults={"permissions": {"can_ban_users": True}})
        self.user_role, _ = Role.objects.get_or_create(name="user")

        self.admin = User.objects.create_superuser(email=os.getenv("TEST_ADMIN_EMAIL"), username=os.getenv("TEST_ADMIN_NAME"), password=os.getenv("TEST_ADMIN_PASSWORD"))
        self.admin.role = self.admin_role
        self.admin.save()

        self.user = User.objects.create_user(email=os.getenv("TEST_BANNED_EMAIL"), username=os.getenv("TEST_BANNED_NAME"), password=os.getenv("TEST_BANNED_PASSWORD"))
        self.user.role = self.user_role
        self.user.save()

        self.client.force_authenticate(user=self.admin)  

    def test_ban_user(self):
        url = reverse("user-ban", args=[self.user.id])  
        data = {"reason": "Violation of terms"}
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)  

   
    def test_list_user_bans(self):
        url = reverse("user-ban-list", args=[self.user.id])  
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_remove_ban(self):
        ban = Ban.objects.create(banned_by=self.admin, reason="Violation of terms")
        self.user.bans.add(ban)
        url = reverse("user-unban", args=[ban.id])   
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class TestAPIKey(TestCase):
    def setUp(self):
        self.api_key = APIKey()
        self.api_key.generate_key()  

    def test_generate_key(self):
        self.assertIsInstance(self.api_key.key, str)
        self.assertTrue(self.api_key.is_active)
        self.assertIsNotNone(self.api_key.key)

    def test_revoke_key(self):
        self.api_key.revoke_key()
        self.assertFalse(self.api_key.is_active)

    def test_validate_key(self):
        self.assertTrue(self.api_key.is_valid()) 
        self.api_key.revoke_key()
        self.assertFalse(self.api_key.is_valid()) 
class TestPasswordReset(APITestCase):
    def setUp(self):
        self.user_role, _ = Role.objects.get_or_create(name="user")
        self.user = User.objects.create_user(email=os.getenv("TEST_RESET_EMAIL"), username=os.getenv("TEST_RESET_NAME"), password=os.getenv("TEST_RESET_PASSWORD"))
        self.user.role = self.user_role
        self.user.save()

        self.token = PasswordResetToken.objects.create(
            user=self.user,
            token=uuid.uuid4().hex,
            expires_at=timezone.now() + timedelta(hours=1)  
        )

    def test_request_password_reset(self):
        url = reverse("password-reset-request")  
        data = {"email": self.user.email}
        response = self.client.post(url, data)
        print("Response data:", response.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_confirm_password_reset(self):
        url = reverse("password-reset-confirm")
        data = {"token": self.token.token, "new_password": "newpassword123"}  
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)