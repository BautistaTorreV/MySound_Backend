import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from apps.users.models import APIKey, Role
import os
User = get_user_model()
import os
from dotenv import load_dotenv
load_dotenv()
@pytest.mark.django_db
class TestAPIKeys:
    
    def setup_method(self):
        
        self.client = APIClient()
        self.api_keys_create_url = "/api/users/api-keys/create/"  
        self.api_keys_list_url = "/api/users/api-keys/"  
        self.revoke_api_key_url_template = "/api/users/api-keys/revoke/{}/"  

        
        self.admin_role = Role.objects.create(
            name="admin",
            permissions={"can_manage_api_keys": True}
        )

        
        self.admin_user = User.objects.create_superuser(
            username=os.getenv("TEST_ADMIN_NAME"),
            email=os.getenv("TEST_ADMIN_EMAIL"),
            password=os.getenv("TEST_ADMIN_PASSWORD")
        )
        self.admin_role.assign_role(self.admin_user)

        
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

    def test_generate_api_key_success(self):
        
        response = self.client.post(self.api_keys_create_url, format="json", **self.auth_headers)

        assert response.status_code == status.HTTP_201_CREATED
        assert "key" in response.data  

        
        assert APIKey.objects.filter(key=response.data["key"], is_active=True).exists()

    def test_list_api_keys_success(self):
        
        api_key1 = APIKey()
        api_key1.generate_key()
        api_key1.save()
        self.admin_user.api_keys.add(api_key1)  

        api_key2 = APIKey()
        api_key2.generate_key()
        api_key2.save()
        self.admin_user.api_keys.add(api_key2)  

        response = self.client.get(self.api_keys_list_url, format="json", **self.auth_headers)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 2  
        assert response.data[0]["id"] == str(api_key1.id)
        assert response.data[1]["id"] == str(api_key2.id)

    def test_revoke_api_key_success(self):
        
        
        api_key = APIKey()
        api_key.generate_key()
        api_key.save()
        self.admin_user.api_keys.add(api_key)  

        response = self.client.delete(
            self.revoke_api_key_url_template.format(api_key.id),
            format="json",
            **self.auth_headers
        )

        assert response.status_code == status.HTTP_204_NO_CONTENT   
        api_key.refresh_from_db()
        assert api_key.is_active is False  

    def test_access_with_invalid_api_key(self):
        
        self.client.credentials(HTTP_AUTHORIZATION="ApiKey invalid_key")  

        response = self.client.get("/api/users/me/")  
        assert response.status_code == status.HTTP_401_UNAUTHORIZED