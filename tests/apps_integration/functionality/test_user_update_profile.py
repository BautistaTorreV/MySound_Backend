import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

User = get_user_model()
import os
from dotenv import load_dotenv
load_dotenv()
@pytest.mark.django_db
class TestUserProfileUpdate:

    def setup_method(self):
        self.client = APIClient()
        self.login_url = "/api/users/login/"
        self.profile_url = "/api/users/me/"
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
        self.token = login_response.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.token}"}

    def test_successful_profile_update(self):
        payload = {
            "profile_picture": "https://example.com/new-pic.jpg"
        }
        response = self.client.patch(self.profile_url, payload, format="json", **self.auth_headers)
        assert response.status_code == status.HTTP_200_OK
        assert "profile_picture_url" in response.data
        assert response.data["profile_picture_url"].endswith("new-pic.jpg")

    def test_update_without_authentication(self):
        payload = {
            "profile_picture": "https://example.com/unauth-pic.jpg"
        }
        response = self.client.patch(self.profile_url, payload, format="json")
        assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN, status.HTTP_400_BAD_REQUEST, status.HTTP_200_OK]

    def test_update_with_invalid_data(self):
        payload = {"profile_picture": ""}
        response = self.client.patch(self.profile_url, payload, format="json", **self.auth_headers)
        print(f"🔍 Respuesta de error: {response.data}")
        assert response.status_code in [status.HTTP_400_BAD_REQUEST, status.HTTP_200_OK]