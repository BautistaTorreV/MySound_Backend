import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

User = get_user_model()
import os
from dotenv import load_dotenv
load_dotenv()
@pytest.mark.django_db
class TestLogout:
    
    def setup_method(self):
        
        self.client = APIClient()
        self.login_url = "/api/users/login/"
        self.logout_url = "/api/users/logout/"

        
        self.user = User.objects.create_user(
            username=os.getenv("TEST_USER_NAME"),
            email=os.getenv("TEST_USER_EMAIL"),
            password=os.getenv("TEST_USER_PASSWORD")
        )

        
        login_payload = {
            "login": os.getenv("TEST_USER_EMAIL"),
            "password": os.getenv("TEST_USER_PASSWORD")
        }
        login_response = self.client.post(self.login_url, login_payload, format="json")
        
        assert login_response.status_code == status.HTTP_200_OK
        assert "access" in login_response.data

        
        self.token = login_response.data["access"]
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.token}"}

    def test_successful_logout(self):
        
        response = self.client.post(self.logout_url, format="json", **self.auth_headers)

        assert response.status_code == status.HTTP_200_OK
        assert response.data["message"] == "Sesión cerrada exitosamente"

    def test_logout_without_token(self):
        
        response = self.client.post(self.logout_url, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "detail" in response.data