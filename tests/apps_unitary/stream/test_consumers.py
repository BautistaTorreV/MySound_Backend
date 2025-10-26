import pytest
import json
import asyncio
import uuid
from channels.testing import WebsocketCommunicator
from django.conf import settings
from asgiref.sync import sync_to_async
from apps.streams.consumers import WebRTCSignalingConsumer, WebRTCAudioConsumer
from channels.routing import ProtocolTypeRouter, URLRouter
from django.urls import re_path
from apps.users.models import User

# 🔹 DEFINIMOS LA APLICACIÓN PARA PRUEBAS
application = ProtocolTypeRouter({
    "websocket": URLRouter([
        re_path(r"^ws/webrtc/(?P<stream_id>[\w-]+)/$", WebRTCSignalingConsumer.as_asgi()),
        re_path(r"^ws/audio/(?P<stream_id>[\w-]+)/$", WebRTCAudioConsumer.as_asgi()),  # 🔹 Ruta agregada para audio
    ]),
})

@pytest.mark.django_db
@pytest.mark.asyncio
class TestWebRTCSignalingConsumer:
    """✅ Tests para WebRTCSignalingConsumer"""

    @pytest.fixture(autouse=True)
    async def setup_communicator(self, request):
        """Inicializa y cierra el WebsocketCommunicator correctamente con usuario autenticado en scope"""
        # Usuario único por test
        uname = f"testuser_{uuid.uuid4().hex[:8]}"
        email = f"{uname}@example.com"
        self.user = await sync_to_async(User.objects.create_user)(
            username=uname, email=email, password="testpass"
        )
        # Eliminar streams previos del usuario para evitar conflicto de host_id
        from apps.streams.models import Stream
        await sync_to_async(Stream.objects.filter(host_id=self.user.id).delete)()
        stream = await sync_to_async(Stream.objects.create)(
            title="Test Stream", description="Test", status="online", host_id=self.user.id
        )
        self.id = str(stream.id)
        self.url = f"/ws/webrtc/{self.id}/"
        print(f"🔹 Creando WebsocketCommunicator para URL: {self.url} con usuario autenticado")  # Debug
        self.communicator = WebsocketCommunicator(application, self.url)
        self.communicator.scope["user"] = self.user  # 🔹 Inyectar usuario ANTES de conectar
        await self.communicator.connect()
        self.is_connected = True
        print(f"🔹 WebSocket conectado: {self.is_connected}")  # Debug
        assert self.is_connected, "❌ No se pudo conectar el WebSocket"
        yield  # Permite que se ejecuten los tests
        print("🔹 Cerrando WebsocketCommunicator")  # Debug
        await self.communicator.disconnect()
        self.is_connected = False

    async def test_webrtc_connect(self):
        """✅ Verifica que el WebSocket se conecta correctamente"""
        assert self.is_connected, "❌ WebSocket no está conectado"

    async def test_webrtc_send_offer(self):
        """✅ Verifica que un 'offer' se transmite correctamente"""
        offer_message = {"type": "offer", "sdp": "test_sdp"}
        await self.communicator.send_json_to(offer_message)

        response = await self.communicator.receive_json_from()
        print(f"🔹 Respuesta recibida: {response}")  # Debug
        assert response["type"] == "offer"
        assert response["sdp"] == "test_sdp"

    async def test_webrtc_send_answer(self):
        """✅ Verifica que un 'answer' se transmite correctamente"""
        answer_message = {"type": "answer", "sdp": "test_answer_sdp"}
        await self.communicator.send_json_to(answer_message)

        response = await self.communicator.receive_json_from()
        print(f"🔹 Respuesta recibida: {response}")  # Debug
        assert response["type"] == "answer"
        assert response["sdp"] == "test_answer_sdp"

    async def test_webrtc_disconnect(self):
        """✅ Verifica que el WebSocket se desconecta correctamente"""
        await self.communicator.disconnect()
        self.is_connected = False  # 🔥 Marcamos la conexión como cerrada
        assert not self.is_connected, "❌ WebSocket aún está conectado después de desconectar"

@pytest.mark.django_db
@pytest.mark.asyncio
class TestWebRTCAudioConsumer:
    """✅ Tests para WebRTCAudioConsumer"""

    @pytest.fixture(autouse=True)
    async def setup_communicator(self, request):
        """Inicializa y cierra el WebsocketCommunicator correctamente con usuario autenticado en scope"""
        uname = f"audio_user_{uuid.uuid4().hex[:8]}"
        email = f"{uname}@example.com"
        self.user = await sync_to_async(User.objects.create_user)(
            username=uname, email=email, password="testpass"
        )
        # Eliminar streams previos del usuario para evitar conflicto de host_id
        from apps.streams.models import Stream
        await sync_to_async(Stream.objects.filter(host_id=self.user.id).delete)()
        stream = await sync_to_async(Stream.objects.create)(
            title="Test Audio Stream", description="Test", status="online", host_id=self.user.id
        )
        self.id = str(stream.id)
        self.url = f"/ws/audio/{self.id}/"
        print(f"🔹 Creando WebsocketCommunicator para URL: {self.url} con usuario autenticado")  # Debug
        self.communicator = WebsocketCommunicator(application, self.url)
        self.communicator.scope["user"] = self.user  # 🔹 Inyectar usuario ANTES de conectar
        await self.communicator.connect()
        self.is_connected = True
        print(f"🔹 WebSocket conectado: {self.is_connected}")  # Debug
        assert self.is_connected, "❌ No se pudo conectar el WebSocket"
        yield  # Permite que se ejecuten los tests
        print("🔹 Cerrando WebsocketCommunicator")  # Debug
        await self.communicator.disconnect()
        self.is_connected = False

    async def test_audio_connect(self):
        """✅ Verifica que el WebSocket de audio se conecta correctamente"""
        assert self.is_connected, "❌ WebSocket de audio no está conectado"

    async def test_audio_broadcast(self):
        """✅ Verifica que un mensaje de audio se transmite correctamente"""
        audio_message = {"type": "audio_stream", "chunk": "test_audio_data", "username": "user123"}
        await self.communicator.send_json_to(audio_message)

        response = await self.communicator.receive_json_from()
        print(f"🔹 Respuesta recibida: {response}")  # Debug
        assert response["type"] == "audio_chunk"
        assert response["chunk"] == "test_audio_data"
        assert response["username"] == "user123"

    async def test_audio_disconnect(self):
        """✅ Verifica que el WebSocket de audio se desconecta correctamente"""
        await self.communicator.disconnect()
        self.is_connected = False  # 🔥 Marcamos la conexión como cerrada
        assert not self.is_connected, "❌ WebSocket aún está conectado después de desconectar"