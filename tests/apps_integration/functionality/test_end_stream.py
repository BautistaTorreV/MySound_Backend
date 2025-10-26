import pytest
import asyncio
import json
from django.utils import timezone
from channels.layers import get_channel_layer
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from channels.testing import WebsocketCommunicator
from apps.streams.models import Stream
from config.asgi import application  
import os
from dotenv import load_dotenv
from asgiref.sync import sync_to_async
load_dotenv()
User = get_user_model()

@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
class TestStartAndEndStream:
    
    @pytest.fixture(scope="function", autouse=True)
    async def setup_method(self):
        self.client = APIClient()
        # Crear usuario de forma asíncrona y asegurar que esté activo
        self.user = await User.objects.acreate(
            username=os.getenv("TEST_HOST_NAME"),
            email=os.getenv("TEST_HOST_EMAIL"),
            password="dummy"
        )
        self.user.set_password(os.getenv("TEST_HOST_PASSWORD"))
        self.user.is_active = True
        await self.user.asave()  # Guardar el usuario de forma asíncrona
        await asyncio.sleep(0.1)  # Espera breve para sincronizar la BD
        self.stream = await Stream.objects.aget(host=self.user)
        self.start_stream_url = f"/api/streams/{self.stream.id}/webrtc/start/"
        self.end_stream_url = f"/api/streams/{self.stream.id}/webrtc/end/"
        print(f"🔗 URL generada en test: {self.start_stream_url}")
        print(f"🔗 URL generada en test: {self.end_stream_url}")

        print("🔹 Obteniendo token de autenticación")
        self.token = await self.get_auth_token(self.user.email, os.getenv("TEST_HOST_PASSWORD"))
        if not self.token:
            self.token = await self.get_auth_token(self.user.username, os.getenv("TEST_HOST_PASSWORD"))
        assert self.token, "❌ No se pudo obtener el token JWT"

    async def get_auth_token(self, login, password):
        # Intentar login con email primero, luego con username si falla
        response = await sync_to_async(self.client.post)("/api/users/login/", {"login": self.user.email, "password": password})
        if response.status_code == 200:
            return response.json().get("access")
        response = await sync_to_async(self.client.post)("/api/users/login/", {"login": self.user.username, "password": password})
        return response.json().get("access") if response.status_code == 200 else None

    async def test_start_and_end_stream(self):
        

        headers = [(b"authorization", f"Bearer {self.token}".encode())]

        print("🔌 Simulando conexión WebSocket de señalización...")
        signaling_ws = WebsocketCommunicator(application, f"ws/webrtc/{self.stream.id}/", headers=headers)
        connected, _ = await signaling_ws.connect()
        assert connected, "❌ Error: No se pudo conectar al WebSocket de señalización"
        print("✅ WebSocket de señalización conectado.")

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        print("🔍 Enviando petición para iniciar el stream...")
        response = await sync_to_async(self.client.post)(self.start_stream_url)
        print(f"🔍 Respuesta en crudo: {response.content.decode()}")
        print(f"🔍 Respuesta recibida: {response.status_code} - {response.json()}")
        assert response.status_code == 200
        assert response.json()["message"] == "Stream WebRTC iniciado."

        
        await asyncio.sleep(1)  
        await self.stream.arefresh_from_db()
        assert self.stream.status == "live"
        assert self.stream.started_at is not None

       
        first_message = await signaling_ws.receive_json_from(timeout=5)
        print(f"🔍 Primer mensaje recibido del WebSocket: {first_message}")

        if first_message["type"] == "chat_auto_connected":
            print("ℹ️ Ignorando mensaje de chat_auto_connected, esperando stream_started...")
            stream_started = await signaling_ws.receive_json_from(timeout=5)
        else:
            stream_started = first_message  

        print(f"🔍 Mensaje de inicio recibido del WebSocket: {stream_started}")
        assert stream_started["type"] == "stream_started"
        assert stream_started["stream_id"] == str(self.stream.id)

        print("🔍 Enviando petición para finalizar el stream...")
        response = await sync_to_async(self.client.post)(self.end_stream_url)
        print(f"🔍 Respuesta en crudo: {response.content.decode()}")
        print(f"🔍 Respuesta recibida: {response.status_code} - {response.json()}")
        assert response.status_code == 200
        assert response.json()["message"] == "Stream finalizado."

        
        await asyncio.sleep(1)
        await self.stream.arefresh_from_db()
        assert self.stream.status == "offline"
        assert self.stream.ended_at is not None

        
        stream_ended = await signaling_ws.receive_json_from(timeout=5)
        print(f"🔍 Mensaje de finalización recibido del WebSocket: {stream_ended}")
        assert stream_ended["type"] == "stream_ended"
        assert stream_ended["stream_id"] == str(self.stream.id)

        await signaling_ws.disconnect()
        print("✅ WebSocket cerrado correctamente.")