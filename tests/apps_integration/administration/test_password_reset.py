import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from rest_framework.test import APIClient
from rest_framework import status
from unittest.mock import patch
from django.utils import timezone
from datetime import timedelta
from apps.users.views import PasswordResetConfirmView
from apps.users.models import PasswordResetToken
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db
class TestPasswordReset:
    
    def setup_method(self):
        
        self.client = APIClient()
        self.password_reset_url = "/api/users/reset-password/"
        self.password_reset_confirm_url = "/api/users/reset-password/confirm/"

        
        self.user = User.objects.create_user(
            username=os.getenv("TEST_USER_NAME"),
            email=os.getenv("TEST_USER_EMAIL"),
            password=os.getenv("TEST_USER_PASSWORD")
        )

    
    @patch("apps.users.views.send_mail", autospec=True)   
    def test_request_password_reset_success(self, mock_send_mail):
     
     payload = {"email": os.getenv("TEST_USER_EMAIL")}
     response = self.client.post(self.password_reset_url, payload, format="json")

     assert response.status_code == status.HTTP_201_CREATED
     assert response.data["message"] == "Se ha enviado un correo para restablecer la contraseña."

     
     mock_send_mail.assert_called_once()

    def test_request_password_reset_invalid_email(self):
        
        payload = {"email": "noexiste@example.com"}
        response = self.client.post(self.password_reset_url, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.data  

    def test_confirm_password_reset_success(self):
     
     reset_token = PasswordResetToken.objects.create(
        user=self.user,
        token="valid_token",
        expires_at=timezone.now() + timedelta(hours=1)  
     )

     payload = {
        "token": reset_token.token, 
        "new_password": "NewSecurePass123!"
     }
     response = self.client.post(self.password_reset_confirm_url, payload, format="json")

     assert response.status_code == status.HTTP_200_OK
     assert response.data["message"] == "Contraseña restablecida"

     
     self.user.refresh_from_db()
     assert self.user.check_password("NewSecurePass123!") is True 