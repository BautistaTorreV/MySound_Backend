import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db
class TestProtectedEndpoints:

    def setup_method(self):
        self.client = APIClient()
        self.protected_url = "/api/users/me/"
        self.user = User.objects.create_user(
            username=os.getenv("TEST_USER_NAME"),
            email=os.getenv("TEST_USER_EMAIL"),
            password=os.getenv("TEST_USER_PASSWORD")
        )
        response = self.client.post("/api/users/login/", {"login": os.getenv("TEST_USER_EMAIL"), "password": os.getenv("TEST_USER_PASSWORD")})
        assert response.status_code == status.HTTP_200_OK, "❌ Error al obtener el token JWT"
        self.token = response.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.token}"}

    def test_access_protected_endpoint_with_jwt(self):
        
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")  
        response = self.client.get(self.protected_url)

        assert response.status_code == status.HTTP_200_OK  

    def test_access_protected_endpoint_without_token(self):
        # Forzar usuario anónimo en el test client
        self.client.force_authenticate(user=None)
        response = self.client.get(self.protected_url)
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN, status.HTTP_400_BAD_REQUEST]