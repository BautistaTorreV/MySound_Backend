import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from apps.users.models import UserPreferences

User = get_user_model()
import os
from dotenv import load_dotenv
load_dotenv()
@pytest.mark.django_db
class TestUserPreferences:
    
    def setup_method(self):
        
        self.client = APIClient()
        self.preferences_url = "/api/users/preferences/"

    
        self.user = User.objects.create_user(
            username=os.getenv("TEST_USER_NAME"),
            email=os.getenv("TEST_USER_EMAIL"),
            password=os.getenv("TEST_USER_PASSWORD")
        )

        
        login_payload = {
            "login": os.getenv("TEST_USER_EMAIL"),
            "password": os.getenv("TEST_USER_PASSWORD")
        }
        login_response = self.client.post("/api/users/login/", login_payload, format="json")
        assert login_response.status_code == status.HTTP_200_OK
        self.token = login_response.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        self.auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {self.token}"}

    def test_get_preferences_success(self):
        
        response = self.client.get(self.preferences_url, format="json", **self.auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        assert "language" in response.data  
        assert "theme" in response.data  
        assert "notifications_enabled" in response.data  
        assert "privacy_level" in response.data  

    def test_update_preferences_success(self):
        
        payload = {
            "language": "en",
            "theme": "dark",
            "notifications_enabled": False,
            "privacy_level": "private"
        }
        response = self.client.patch(self.preferences_url, payload, format="json", **self.auth_headers)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data["language"] == "en"
        assert response.data["theme"] == "dark"
        assert response.data["notifications_enabled"] is False
        assert response.data["privacy_level"] == "private"

        
        self.user.refresh_from_db()
        preferences = UserPreferences.objects.get(user=self.user)
        assert preferences.language == "en"
        assert preferences.theme == "dark"
        assert preferences.notifications_enabled is False
        assert preferences.privacy_level == "private"
