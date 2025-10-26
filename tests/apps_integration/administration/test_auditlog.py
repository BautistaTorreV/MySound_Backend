import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from django.utils import timezone
from apps.users.models import AuditLog, Role
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db
class TestAuditLog:
    
    def setup_method(self):
        
        self.client = APIClient()
        self.create_audit_log_url = "/api/users/audit/log/"  
        self.list_audit_logs_url = "/api/users/audit/logs/"  
        self.user_audit_logs_url_template = "/api/users/audit/logs/{}/"  

       
        self.admin_role = Role.objects.create(
            name="admin",
            permissions={"can_view_audit_logs": True}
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

    def test_create_audit_log_success(self):
    
        payload = {
            "user_id": str(self.admin_user.id),
            "action": "Inicio de sesión",
            "ip_address": "192.168.1.1",
            "user_agent": "Mozilla/5.0"
        }
        response = self.client.post(self.create_audit_log_url, payload, format="json", **self.auth_headers)

        assert response.status_code == status.HTTP_201_CREATED
        assert AuditLog.objects.filter(user=self.admin_user, action="Inicio de sesión").exists()

    def test_list_recent_audit_logs_success(self):
        
        AuditLog.objects.create(user=self.admin_user, action="Acción 1", timestamp=timezone.now())
        AuditLog.objects.create(user=self.admin_user, action="Acción 2", timestamp=timezone.now())

        response = self.client.get(self.list_audit_logs_url, format="json", **self.auth_headers)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 2  

    def test_list_user_audit_logs_success(self):
        
        AuditLog.objects.create(user=self.user, action="Edición de perfil", timestamp=timezone.now())
        AuditLog.objects.create(user=self.user, action="Cambio de contraseña", timestamp=timezone.now())

        response = self.client.get(self.user_audit_logs_url_template.format(self.user.id), format="json", **self.auth_headers)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 2