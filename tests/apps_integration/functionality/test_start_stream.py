import pytest
import asyncio
import json
from django.utils import timezone
from channels.layers import get_channel_layer
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from apps.streams.models import Stream
from config.asgi import application  
import redis
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
class TestStartStream:
    
    @pytest.fixture(scope="function", autouse=True)
    async def setup_method(self):
        
        self.client = APIClient()
        self.user = await User.objects.acreate(
            username=os.getenv("TEST_HOST_NAME"),
            email=os.getenv("TEST_HOST_EMAIL")
        )
        
        self.user.set_password(os.getenv("TEST_HOST_PASSWORD"))
        await sync_to_async(self.user.save)()

    
        self.stream = await sync_to_async(lambda: self.user.stream)()
        assert self.stream is not None, "❌ El usuario no tiene un Stream asociado."
        
        self.start_stream_url = f"/api/streams/{self.stream.id}/webrtc/start/"
        self.audio_channel = f"audio_{self.stream.id}"
        print(f"🔗 URL generada en test: {self.start_stream_url}")

        
        print("🔹 Obteniendo token de autenticación")
        self.token = await self.get_auth_token(os.getenv("TEST_HOST_EMAIL"), os.getenv("TEST_HOST_PASSWORD"))
        assert self.token, "❌ No se pudo obtener el token JWT"

    async def get_auth_token(self, email, password):
    
        response = await sync_to_async(self.client.post)("/api/token/", {"email": email, "password": password})
        return response.json().get("access") if response.status_code == 200 else None

    async def check_redis_key(self, stream_id):
        
        redis_client = redis.Redis(host="localhost", port=6379, decode_responses=True)
        existing_keys = redis_client.keys(f"signaling_channel:{stream_id}")
        redis_client.close()
        return bool(existing_keys)

    async def test_start_stream_success(self):
        

        
        headers = [(b"authorization", f"Bearer {self.token}".encode())]

        
        print("🔌 Simulando conexión WebSocket de señalización...")
        signaling_ws = WebsocketCommunicator(application, f"ws/webrtc/{self.stream.id}/", headers=headers)
        connected, _ = await signaling_ws.connect()
        assert connected, "❌ Error: No se pudo conectar el WebSocket de señalización"
        print("✅ WebSocket de señalización conectado.")

        
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        print(f"🔍 Enviando petición a {self.start_stream_url} con token {self.token}")
        response = await sync_to_async(self.client.post)(self.start_stream_url)
        
        print(f"🔍 Respuesta de la vista: {response.status_code} - {response.json()}")
        assert response.status_code == 200, f"❌ Error en la vista: {response.json()}"
        assert response.json()["message"] == "Stream WebRTC iniciado."

        
        await asyncio.sleep(1)  
        await self.stream.arefresh_from_db()
        print(f"🔍 Estado del Stream después de iniciar: {self.stream.status}")
        assert self.stream.status == "live", "❌ El stream no cambió a 'live'"

        
        for _ in range(5):  
            if await self.check_redis_key(self.stream.id):
                print(f"✅ Clave de WebSocket encontrada en Redis para el stream {self.stream.id}")
                break
            print(f"⚠️ Esperando a que Redis almacene signaling_channel:{self.stream.id}...")
            await asyncio.sleep(0.5)
        else:
            assert False, f"❌ Error: La clave signaling_channel:{self.stream.id} nunca se almacenó en Redis"

        
        print("🔌 Simulando conexión WebSocket de audio...")
        audio_ws = WebsocketCommunicator(application, f"ws/webrtc/audio/{self.stream.id}/", headers=headers)
        connected, _ = await audio_ws.connect()
        assert connected, "❌ Error: No se pudo conectar el WebSocket de audio"
        print("✅ WebSocket de audio conectado.")

       
        first_message = await signaling_ws.receive_json_from(timeout=5)
        print(f"🔍 Primer mensaje recibido del WebSocket: {first_message}")

        if first_message["type"] == "chat_auto_connected":
            print("🔹 Ignorando mensaje 'chat_auto_connected' y esperando 'stream_started'...")
            stream_started = await signaling_ws.receive_json_from(timeout=5)
        else:
            stream_started = first_message

        print(f"🔍 Mensaje recibido del WebSocket: {stream_started}")
        assert stream_started["type"] == "stream_started"
        assert stream_started["stream_id"] == str(self.stream.id)

        
        await audio_ws.send_json_to({
            "type": "audio_stream",
            "chunk": "audio_data_chunk",
            "username": self.user.username
        })

        
        audio_response = await audio_ws.receive_json_from(timeout=5)
        print(f"🔉 Mensaje de audio recibido: {audio_response}")
        assert audio_response["type"] == "audio_chunk"
        assert audio_response["chunk"] == "audio_data_chunk"
        assert audio_response["username"] == self.user.username

        
        await signaling_ws.disconnect()
        await audio_ws.disconnect()
        print("✅ WebSockets cerrados correctamente.")