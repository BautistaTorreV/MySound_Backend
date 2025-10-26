import pytest
import asyncio
import json
from channels.layers import get_channel_layer
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from apps.streams.models import Stream, Participant
from config.asgi import application  
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
class TestJoinAndLeaveLiveStream:
    
    @pytest.fixture(scope="function", autouse=True)
    async def setup_method(self):
        
        self.client = APIClient()

        
        # Crear usuarios de forma asíncrona y asegurar que estén activos
        self.streamer = await User.objects.acreate(
            username=os.getenv("TEST_HOST_NAME"),
            email=os.getenv("TEST_HOST_EMAIL"),
            password="dummy"
        )
        self.streamer.set_password(os.getenv("TEST_HOST_PASSWORD"))
        self.streamer.is_active = True
        self.streamer.is_verified = True
        await sync_to_async(self.streamer.save)()
        self.viewer = await User.objects.acreate(
            username=os.getenv("TEST_LISTENER_NAME"),
            email=os.getenv("TEST_LISTENER_EMAIL"),
            password="dummy"
        )
        self.viewer.set_password(os.getenv("TEST_LISTENER_PASSWORD"))
        self.viewer.is_active = True
        self.viewer.is_verified = True
        await sync_to_async(self.viewer.save)()
        await sync_to_async(lambda: None)()  # Espera para sincronizar la BD
        self.stream = await sync_to_async(lambda: self.streamer.stream)()
        self.audio_channel = f"audio_{self.stream.id}"
        self.join_stream_url = f"/api/streams/{self.stream.id}/join/"
        self.leave_stream_url = f"/api/streams/{self.stream.id}/leave/"

        
        self.stream.status = "live"
        await sync_to_async(self.stream.save)()

        print(f"🔗 URL para unirse: {self.join_stream_url}")
        print(f"🔗 URL para salir: {self.leave_stream_url}")

    async def test_join_and_leave_stream(self):
        

        
        print("🔌 Simulando conexión WebSocket de señalización (viewer)...")
        signaling_ws = WebsocketCommunicator(application, f"ws/webrtc/{self.stream.id}/")
        connected, _ = await signaling_ws.connect()
        assert connected
        print("✅ WebSocket de señalización conectado.")

       
        print("🔌 Simulando conexión WebSocket de audio (viewer)...")
        # Obtener token JWT para el viewer
        # Intentar login con email primero, luego con username si falla
        login_response = await sync_to_async(self.client.post)(
            "/api/users/login/", {"login": self.viewer.email, "password": os.getenv("TEST_LISTENER_PASSWORD")}
        )
        token = login_response.data.get("access") if hasattr(login_response, "data") else login_response.json().get("access")
        if not token:
            login_response = await sync_to_async(self.client.post)(
                "/api/users/login/", {"login": self.viewer.username, "password": os.getenv("TEST_LISTENER_PASSWORD")}
            )
            token = login_response.data.get("access") if hasattr(login_response, "data") else login_response.json().get("access")
        headers = [(b"authorization", f"Bearer {token}".encode())] if token else []
        audio_ws = WebsocketCommunicator(application, f"ws/webrtc/audio/{self.stream.id}/", headers=headers)
        connected, _ = await audio_ws.connect()
        assert connected
        print("✅ WebSocket de audio conectado.")

        
        self.client.force_authenticate(user=self.viewer)
        print("🔍 Enviando petición para unirse al stream...")
        response = await sync_to_async(self.client.post)(self.join_stream_url)
        print(f"🔍 Respuesta recibida: {response.status_code} - {response.json()}")
        assert response.status_code == 200
        assert response.json()["message"] == "Te has unido al stream."

        
        await sync_to_async(self.stream.refresh_from_db)()
        participants = await sync_to_async(lambda: list(Participant.objects.filter(stream=self.stream)))()
        assert any(p.user_id == self.viewer.id for p in participants), "El usuario no fue agregado a la lista de participantes."

        
        print("🎙️ Simulando transmisión de audio del streamer...")
        channel_layer = get_channel_layer()
        await channel_layer.group_send(self.audio_channel, {
            "type": "audio_broadcast",
            "chunk": "audio_data_chunk",
            "username": self.streamer.username
        })

        
        audio_response = await audio_ws.receive_json_from(timeout=5)
        print(f"🔉 Mensaje de audio recibido: {audio_response}")
        assert audio_response["type"] == "audio_chunk"
        assert audio_response["chunk"] == "audio_data_chunk"
        assert audio_response["username"] == self.streamer.username

        
        print("🚪 Enviando petición para abandonar el stream...")
        response = await sync_to_async(self.client.post)(self.leave_stream_url)
        print(f"🔍 Respuesta recibida: {response.status_code} - {response.json()}")
        assert response.status_code == 200
        assert response.json()["message"] == "Has salido del stream."

        
        await sync_to_async(self.stream.refresh_from_db)()
        participants = await sync_to_async(lambda: list(Participant.objects.filter(stream=self.stream)))()
        assert not any(p.user_id == self.viewer.id for p in participants), "El usuario aún está en la lista de participantes."

        
        try:
            audio_response = await audio_ws.receive_json_from(timeout=5)
            print(f"⚠️ ERROR: Usuario aún recibe audio después de salir: {audio_response}")
            assert False, "El usuario aún recibe audio tras salir del stream."
        except asyncio.TimeoutError:
            print("✅ El usuario ya no recibe audio después de salir.")

        
        await signaling_ws.disconnect()
        await audio_ws.disconnect()
        print("✅ WebSockets cerrados correctamente.")