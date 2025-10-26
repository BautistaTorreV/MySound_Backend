import pytest
import json
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from django.urls import reverse
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db(transaction=True)
class TestModifyOtherUserStream:
    
    @pytest.fixture(scope="function", autouse=True)
    def setup_method(self):
        
        self.client = APIClient()

        
        print("🔍 Creando usuarios...")
        self.owner = User.objects.create_user(username=os.getenv("TEST_HOST_NAME"), email=os.getenv("TEST_HOST_EMAIL"), password=os.getenv("TEST_HOST_PASSWORD"))
        self.attacker = User.objects.create_user(username=os.getenv("TEST_STRANGER_NAME"), email=os.getenv("TEST_STRANGER_EMAIL"), password=os.getenv("TEST_STRANGER_PASSWORD"))

       
        self.stream = self.owner.stream 
        self.stream.status = "live"  
        self.stream.save()
        print(f"✅ Stream creado automáticamente -> ID: {self.stream.id}, Estado: {self.stream.status}")

        self.modify_stream_url = reverse("update-stream-config", kwargs={"stream_id": self.stream.id})
        print(f"🔗 URL generada en test: {self.modify_stream_url}")

    def test_modify_stream_forbidden(self):

        self.client.force_authenticate(user=self.attacker)

        
        print("🔍 Enviando petición PATCH para modificar un stream ajeno...")
        response = self.client.patch(self.modify_stream_url, {"status": "ended"}, format="json")

        
        print(f"📌 Código de estado recibido: {response.status_code}")
        print(f"🔍 Respuesta recibida: {response.json()}")

        assert response.status_code == 403
        assert response.json() == {"detail": "Usted no tiene permiso para realizar esta acción."}