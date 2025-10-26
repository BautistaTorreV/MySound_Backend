import pytest
import asyncio
import json
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from apps.streams.models import StreamConfig
from apps.chat.models import ChatRoom
from config.asgi import application
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
class TestJoinEndedStream:
    
    @pytest.fixture(scope="function", autouse=True)
    async def setup_method(self):
        
        self.client = APIClient()

        print("🔹 Creando usuarios para la prueba")
        self.host = await User.objects.acreate(username=os.getenv("TEST_HOST_NAME"), email=os.getenv("TEST_HOST_EMAIL"))
        self.host.set_password(os.getenv("TEST_HOST_PASSWORD"))
        await sync_to_async(self.host.save)()

        self.viewer = await User.objects.acreate(username=os.getenv("TEST_LISTENER_NAME"), email=os.getenv("TEST_LISTENER_EMAIL"))
        self.viewer.set_password(os.getenv("TEST_LISTENER_PASSWORD"))
        await sync_to_async(self.viewer.save)()

        
        self.stream = await sync_to_async(lambda: self.host.stream)()
        print(f"✅ Stream asociado al host -> ID: {self.stream.id}")

        print("🔹 Configurando stream")
        self.stream_config, created = await StreamConfig.objects.aget_or_create(stream=self.stream)
        self.stream_config.allow_chat = True
        await sync_to_async(self.stream_config.save)()
        print("✅ Configuración del stream actualizada correctamente")

        print("🔹 Iniciando el stream y creando chatroom si es necesario")
        await sync_to_async(self.stream.start_stream)()

        try:
            self.chat_room = await ChatRoom.objects.aget(stream=self.stream)
            print(f"✅ ChatRoom creado con ID: {self.chat_room.id}")
        except ChatRoom.DoesNotExist:
            pytest.fail("❌ Error: No se creó el ChatRoom a pesar de que allow_chat está activado.")

        
        print("🔴 Finalizando el stream...")
        await sync_to_async(self.stream.end_stream)()
        print(f"✅ Stream finalizado -> Estado: {self.stream.status}")

        
        print("🔹 Obteniendo tokens de autenticación para WebSockets")
        self.viewer_token = await self.get_auth_token(os.getenv("TEST_LISTENER_EMAIL"), os.getenv("TEST_LISTENER_PASSWORD"))
        assert self.viewer_token, "❌ No se pudo obtener el token del viewer"

    async def get_auth_token(self, email, password):
        
        response = await sync_to_async(self.client.post)("/api/token/", {"email": email, "password": password})
        return response.json().get("access") if response.status_code == 200 else None

    async def test_viewer_cannot_join_ended_stream(self):
        
        print("🔌 Intentando conectar WebSocket de stream (viewer) a un stream finalizado...")

        headers = [(b"authorization", f"Bearer {self.viewer_token}".encode())]
        viewer_ws = WebsocketCommunicator(application, f"ws/webrtc/{self.stream.id}/", headers=headers)

        connected, _ = await viewer_ws.connect()
        assert not connected, "❌ Error: El viewer NO debería poder conectarse a un stream finalizado"

        print("✅ Viewer recibió error y no pudo unirse al stream finalizado.")

        print("🔌 Cerrando conexión WebSocket")
        await viewer_ws.disconnect()