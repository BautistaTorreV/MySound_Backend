import pytest
import asyncio
import json
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from asgiref.sync import sync_to_async
from apps.streams.models import Stream, Participant
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
class TestGetStreamParticipants:
    
    @pytest.fixture(scope="function", autouse=True)
    async def setup_method(self):
        
        self.client = APIClient()

        
        self.streamer = await User.objects.acreate(
            username=os.getenv("TEST_HOST_NAME"),
            email=os.getenv("TEST_HOST_EMAIL"),
            password=os.getenv("TEST_HOST_PASSWORD")
        )
        self.viewer = await User.objects.acreate(
            username=os.getenv("TEST_LISTENER_NAME"),
            email=os.getenv("TEST_LISTENER_EMAIL"),
            password=os.getenv("TEST_LISTENER_PASSWORD")
        )

       
        self.stream = await sync_to_async(lambda: self.streamer.stream)()
        
        
        self.stream.status = "live"
        await sync_to_async(self.stream.save)()

        
        self.participants_url = f"/api/streams/{self.stream.id}/participants/"
        self.join_stream_url = f"/api/streams/{self.stream.id}/join/"

        print(f"🔗 URL generada en test: {self.participants_url}")

    async def test_get_participants_success(self):

        
        self.client.force_authenticate(user=self.viewer)
        print("🔍 Enviando petición para unirse al stream...")
        response = await sync_to_async(self.client.post)(self.join_stream_url)
        print(f"🔍 Respuesta recibida: {response.status_code} - {response.json()}")
        assert response.status_code == 200
        assert response.json()["message"] == "Te has unido al stream."

        
        print("🔍 Consultando la lista de participantes...")
        response = await sync_to_async(self.client.get)(self.participants_url)
        print(f"🔍 Respuesta recibida: {response.status_code} - {response.json()}")
        assert response.status_code == 200

        
        response_data = response.json()
        assert isinstance(response_data, list)
        assert len(response_data) == 1 
        assert response_data[0]["id"] == str(self.viewer.id)
        assert response_data[0]["username"] == self.viewer.username

        print("✅ Lista de participantes validada correctamente.")