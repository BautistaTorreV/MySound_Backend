import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from django.utils import timezone
from datetime import timedelta
from apps.users.models import Ban, Role
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db
class TestUserBans:
    
    def setup_method(self):
        
        self.client = APIClient()
        self.ban_url_template = "/api/users/{}/ban/"
        self.user_bans_url_template = "/api/users/{}/bans/"
        self.unban_url_template = "/api/users/ban/{}/"

        
        self.admin_role = Role.objects.create(
            name="admin",
            permissions={"can_ban_users": True}
        )

        
        self.admin_user = User.objects.create_superuser(
            username=os.getenv("TEST_ADMIN_NAME"),
            email=os.getenv("TEST_ADMIN_EMAIL"),
            password=os.getenv("TEST_ADMIN_PASSWORD")
        )
        self.admin_role.assign_role(self.admin_user)  

        
        self.user = User.objects.create_user(
            username=os.getenv("TEST_USER_NAME"),
            email=os.getenv("TEST_USER_EMAIL"),
            password=os.getenv("TEST_USER_PASSWORD")
        )

        
        login_payload = {
            "login": os.getenv("TEST_ADMIN_EMAIL"),
            "password": os.getenv("TEST_ADMIN_PASSWORD")
        }
        login_response = self.client.post("/api/users/login/", login_payload, format="json")

        assert login_response.status_code == status.HTTP_200_OK
        self.auth_headers = {
            "HTTP_AUTHORIZATION": f"Bearer {login_response.data['access']}",
            "Content-Type": "application/json"
        }

    def test_ban_user_success(self):
        
        payload = {
            "reason": "Violación de normas de la comunidad",
            "end_date": (timezone.now() + timedelta(days=7)).isoformat(),  
            "is_permanent": False  
        }
        response = self.client.post(
            self.ban_url_template.format(self.user.id),
            payload,
            format="json",
            **self.auth_headers
        )

        assert response.status_code == status.HTTP_201_CREATED

        
        assert Ban.objects.filter(banned_by=self.admin_user).exists()  

       
        self.user.refresh_from_db()
        assert self.user.bans.exists()

    def test_list_user_bans(self):
        
        ban_record = Ban.objects.create(
            banned_by=self.admin_user,
            reason="Prueba de baneo",
            start_date=timezone.now(),
            end_date=timezone.now() + timedelta(days=7),
            is_permanent=False
        )
        self.user.bans.add(ban_record)  

        
        assert self.user.bans.filter(is_permanent=False, end_date__gt=timezone.now()).exists()

        
        self.client.force_authenticate(user=self.admin_user)

        response = self.client.get(
            self.user_bans_url_template.format(self.user.id),
            format="json"
        )

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) > 0  
        assert response.data[0]["id"] == str(ban_record.id)  

    def test_banned_user_cannot_access_protected_route(self):
        
        
        ban_record = Ban.objects.create(
            banned_by=self.admin_user,
            reason="Prueba de baneo",
            start_date=timezone.now(),
            end_date=timezone.now() + timedelta(days=7),
            is_permanent=False
        )
        self.user.bans.add(ban_record)  

        
        self.client.force_authenticate(user=self.user)
        response = self.client.get("/api/users/me/")  

        assert response.status_code == status.HTTP_403_FORBIDDEN  

    def test_unban_user_success(self):
        
        ban_record = Ban.objects.create(
            banned_by=self.admin_user,
            reason="Prueba de baneo",
            start_date=timezone.now(),
            end_date=timezone.now() + timedelta(days=7)
        )
        self.user.bans.add(ban_record)  

        response = self.client.delete(
            self.unban_url_template.format(ban_record.id),
            format="json",
            **self.auth_headers
        )

        assert response.status_code == status.HTTP_204_NO_CONTENT

        
        self.user.refresh_from_db()
        assert not self.user.bans.filter(id=ban_record.id).exists()