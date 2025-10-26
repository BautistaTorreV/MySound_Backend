import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from apps.streams.models import Stream
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db(transaction=True)
class TestGetLiveStreams:
    
    @pytest.fixture(scope="function", autouse=True)
    def setup_method(self):
        self.client = APIClient()
        print("🔍 Creando usuario...")
        self.user = User.objects.create_user(
            username=os.getenv("TEST_HOST_NAME"),
            email=os.getenv("TEST_HOST_EMAIL"),
            password=os.getenv("TEST_HOST_PASSWORD")
        )

        self.stream = self.user.stream  
        self.stream.status = "live"  
        self.stream.save()
        print(f"✅ Stream creado automáticamente -> ID: {self.stream.id}, Estado: {self.stream.status}")

        self.list_streams_url = "/api/streams/live/"
        print(f"🔗 URL generada en test: {self.list_streams_url}")

    def test_get_live_streams(self):
        
        print("🔍 Enviando petición GET para obtener streams en vivo...")
        response = self.client.get(self.list_streams_url)

        print("📜 Headers de la respuesta:", response.headers)
        print("📌 Código de estado recibido:", response.status_code)

        
        content_type = response.headers.get("Content-Type", "")
        if "application/json" not in content_type:
            print("❌ ERROR: La respuesta no es JSON. Contenido recibido:")
            print(response.content.decode("utf-8"))  
            assert False, "Respuesta no es JSON. Verifica si hay errores en la vista."

        
        response_data = response.json()
        print("🔍 Respuesta recibida:", response_data)

        assert response.status_code == 200
        assert isinstance(response_data, list)
        assert len(response_data) == 1  
        assert response_data[0]["status"] == "live"
        assert response_data[0]["host"] == str(self.user.id)