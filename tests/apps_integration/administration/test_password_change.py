import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from django.utils import timezone
from datetime import timedelta

from apps.users.models import PasswordResetToken
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db
class TestPasswordChange:
    
    def setup_method(self):
        
        self.client = APIClient()
        self.password_reset_confirm_url = "/api/users/reset-password/confirm/"

        
        self.user = User.objects.create_user(
            username=os.getenv("TEST_USER_NAME"),
            email=os.getenv("TEST_USER_EMAIL"),
            password=os.getenv("TEST_USER_PASSWORD")
        )

        
        self.token = "valid_token"
        self.reset_token = PasswordResetToken.objects.create(
            user=self.user,
            token=self.token,
            expires_at=timezone.now() + timedelta(hours=1)  
        )

    def test_successful_password_change(self):
        
        payload = {
            "token": self.token,
            "new_password": "NewSecurePass456!"
        }
        response = self.client.post(self.password_reset_confirm_url, payload, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["message"] == "Contraseña restablecida"

       
        self.user.refresh_from_db()
        assert self.user.check_password("NewSecurePass456!") is True

        
        with pytest.raises(PasswordResetToken.DoesNotExist):
            PasswordResetToken.objects.get(token=self.token)

    def test_password_change_with_invalid_token(self):
        
        payload = {
            "token": "invalid_token",
            "new_password": "NewSecurePass456!"
        }
        response = self.client.post(self.password_reset_confirm_url, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "non_field_errors" in response.data  

    def test_password_change_with_expired_token(self):
        
        expired_token = PasswordResetToken.objects.create(
            user=self.user,
            token="expired_token",
            expires_at=timezone.now() - timedelta(hours=1)  
        )

        payload = {
            "token": expired_token.token,
            "new_password": "NewSecurePass456!"
        }
        response = self.client.post(self.password_reset_confirm_url, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "non_field_errors" in response.data  

    def test_password_change_with_empty_password(self):
        
        payload = {
            "token": self.token,
            "new_password": ""
        }
        response = self.client.post(self.password_reset_confirm_url, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "new_password" in response.data  