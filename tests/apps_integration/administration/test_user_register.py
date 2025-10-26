import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from apps.streams.models import Stream, StreamStats, StreamConfig
import os
from dotenv import load_dotenv

load_dotenv()
User = get_user_model()

@pytest.mark.django_db
class TestUserRegistration:

    def setup_method(self):
        self.client = APIClient()
        self.register_url = "/api/users/register/"

    def test_successful_registration(self):
        
        assert os.getenv("TEST_USER_EMAIL"), "❌ TEST_USER_EMAIL no está definido en el .env"
        assert os.getenv("TEST_USER_PASSWORD"), "❌ TEST_USER_PASSWORD no está definido en el .env"
    
        existing_user = User.objects.filter(email=os.getenv("TEST_USER_EMAIL")).first()
        if existing_user:
            existing_user.delete()
            print("🗑️ Usuario existente eliminado antes de la prueba")

        payload = {
            "username": os.getenv("TEST_USER_NAME"),
            "email": os.getenv("TEST_USER_EMAIL"),
            "password": os.getenv("TEST_USER_PASSWORD"),
            "confirm_password": os.getenv("TEST_USER_PASSWORD")
        }
        response = self.client.post(self.register_url, payload, format="json")

        if response.status_code != status.HTTP_201_CREATED:
            print(f"🚨 Error en el registro: {response.json()}")

        assert response.status_code == status.HTTP_201_CREATED, f"❌ Error en el registro: {response.json()}"
        assert "token" in response.data  
        assert response.data["user"]["username"] == payload["username"]
        assert response.data["user"]["email"] == payload["email"]

        
        user = User.objects.filter(email=payload["email"]).first()
        assert user is not None

        
        stream = Stream.objects.filter(host=user).first()
        assert stream is not None, "❌ No se creó el Stream automáticamente"
        assert stream.status == "offline", "❌ El estado inicial del Stream no es 'scheduled'"

        
        assert hasattr(stream, "config"), "❌ No se creó StreamConfig automáticamente"
        assert hasattr(stream, "stats"), "❌ No se creó StreamStats automáticamente"

        print(f"✅ Stream creado -> ID: {stream.id}, Estado: {stream.status}")
        print(f"✅ StreamConfig asociado: {stream.config.id}")
        print(f"✅ StreamStats asociado: {stream.stats.id}")

    def test_duplicate_email_fails(self):
       
        
        User.objects.create_user(username="existinguser", email="duplicate@example.com", password="TestPass123!")

        payload = {
            "username": "newuser",
            "email": "duplicate@example.com",
            "password": "AnotherPass123!",
            "confirm_password": "AnotherPass123!"
        }
        response = self.client.post(self.register_url, payload, format="json")

        
        if response.status_code != status.HTTP_400_BAD_REQUEST:
            print(f"🚨 Error en la validación de email duplicado: {response.json()}")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.json()  

    def test_duplicate_username_fails(self):
        
        
        User.objects.create_user(username="duplicateuser", email="user@example.com", password="TestPass123!")

        payload = {
            "username": "duplicateuser",
            "email": "unique@example.com",
            "password": "AnotherPass123!",
            "confirm_password": "AnotherPass123!"
        }
        response = self.client.post(self.register_url, payload, format="json")

        
        if response.status_code != status.HTTP_400_BAD_REQUEST:
            print(f"🚨 Error en la validación de username duplicado: {response.json()}")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "username" in response.json()  

    def test_weak_password_fails(self):
        
        
        payload = {
            "username": "weakpassuser",
            "email": "weakpass@example.com",
            "password": "123",
            "confirm_password": "123"
        }
        response = self.client.post(self.register_url, payload, format="json")

        #
        if response.status_code != status.HTTP_400_BAD_REQUEST:
            print(f"🚨 Error en la validación de contraseña débil: {response.json()}")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "password" in response.json()  