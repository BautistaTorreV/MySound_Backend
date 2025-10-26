import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
import jwt
from datetime import datetime, timedelta
from django.conf import settings
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db
class TestInvalidOrExpiredToken:

    def setup_method(self):
        
        self.client = APIClient()
        self.protected_url = "/api/users/me/"
        self.user = User.objects.create_user(username=os.getenv("TEST_USER_NAME"), email=os.getenv("TEST_USER_EMAIL"), password=os.getenv("TEST_USER_PASSWORD"))

    def test_access_with_invalid_token(self):
        
        invalid_token = "Bearer invalidtoken123456"
        response = self.client.get(self.protected_url, HTTP_AUTHORIZATION=invalid_token)

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "detail" in response.data  

    def test_access_with_expired_token(self):
        
        expired_token = jwt.encode(
            {"user_id": str(self.user.id), "exp": datetime.utcnow() - timedelta(days=1)}, 
            settings.SECRET_KEY,
            algorithm="HS256"
        )
        response = self.client.get(self.protected_url, HTTP_AUTHORIZATION=f"Bearer {expired_token}")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "detail" in response.data  