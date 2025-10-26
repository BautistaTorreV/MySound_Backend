import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

User = get_user_model()
import os
from dotenv import load_dotenv
load_dotenv()
@pytest.mark.django_db
class TestUserLogin:

    def setup_method(self):
        
        self.client = APIClient()
        self.login_url = "/api/token/"  
        self.user = User.objects.create_user(
            username=os.getenv("TEST_USER_NAME"),
            email=os.getenv("TEST_USER_EMAIL"),
            password=os.getenv("TEST_USER_PASSWORD")
        )

    def test_successful_login(self):
        
        payload = {
            "email": os.getenv("TEST_USER_EMAIL"),
            "password": os.getenv("TEST_USER_PASSWORD")
        }
        response = self.client.post(self.login_url, payload, format="json")

        
        assert response.status_code == status.HTTP_200_OK
        assert "access" in response.data, "❌ No se devolvió un access token"
        assert "refresh" in response.data, "❌ No se devolvió un refresh token"

    def test_invalid_password_fails(self):
        
        payload = {
            "email": os.getenv("TEST_USER_EMAIL"),
            "password": "WrongPassword!"
        }
        response = self.client.post(self.login_url, payload, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "detail" in response.data  

    def test_non_existing_user_fails(self):
        
        payload = {
            "email": "doesnotexist@example.com",
            "password": "AnyPassword123!"
        }
        response = self.client.post(self.login_url, payload, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "detail" in response.data 

    def test_missing_email_fails(self):
        
        payload = {
            "password": os.getenv("TEST_USER_PASSWORD")
        }
        response = self.client.post(self.login_url, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.data  

    def test_missing_password_fails(self):
       
        payload = {
            "email": os.getenv("TEST_USER_EMAIL")
        }
        response = self.client.post(self.login_url, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "password" in response.data  