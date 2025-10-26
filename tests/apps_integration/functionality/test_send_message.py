import pytest
import asyncio
import json
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from apps.streams.models import Stream, StreamConfig
from apps.chat.models import ChatRoom, ChatMessage
from config.asgi import application  
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
class TestAutoChatConnection:
    
    @pytest.fixture(scope="function", autouse=True)
    async def setup_method(self):
        
        self.client = APIClient()

        print("🔹 Creando usuarios para la prueba")
        self.host = await User.objects.acreate(
            username=os.getenv("TEST_HOST_NAME"),
            email=os.getenv("TEST_HOST_EMAIL")
        )
        self.host.set_password(os.getenv("TEST_HOST_PASSWORD"))  
        await sync_to_async(self.host.save)()

        self.viewer = await User.objects.acreate(
            username=os.getenv("TEST_LISTENER_NAME"),
            email=os.getenv("TEST_LISTENER_EMAIL")
        )
        self.viewer.set_password(os.getenv("TEST_LISTENER_PASSWORD"))
        await sync_to_async(self.viewer.save)()

        print("🔹 Creando stream asociado al host")
        self.stream = await Stream.objects.aget(host=self.host)
        print(f"✅ Stream creado automáticamente para host -> ID: {self.stream.id}")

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

        self.chat_ws_url = f"ws/chat/{self.chat_room.id}/"
        self.webrtc_ws_url = f"ws/webrtc/{self.stream.id}/"
        print(f"🔗 URL WebSocket Chat: {self.chat_ws_url}")
        print(f"🔗 URL WebSocket WebRTC: {self.webrtc_ws_url}")

        print("🔹 Obteniendo tokens de autenticación")
        self.host_token = await self.get_auth_token(os.getenv("TEST_HOST_EMAIL"), os.getenv("TEST_HOST_PASSWORD"))
        assert self.host_token, "❌ No se pudo obtener el token del host"

        self.viewer_token = await self.get_auth_token(os.getenv("TEST_LISTENER_EMAIL"), os.getenv("TEST_LISTENER_PASSWORD"))
        assert self.viewer_token, "❌ No se pudo obtener el token del viewer"

    async def get_auth_token(self, email, password):
        
        response = await sync_to_async(self.client.post)("/api/token/", {"email": email, "password": password})
        return response.json().get("access") if response.status_code == 200 else None

    async def test_auto_connect_chat_and_receive_messages(self):
        

        print("🔌 Conectando WebSocket de WebRTC (viewer)...")
        headers = [(b"authorization", f"Bearer {self.viewer_token}".encode())]
        viewer_webrtc_ws = WebsocketCommunicator(application, self.webrtc_ws_url, headers=headers)
        connected, _ = await viewer_webrtc_ws.connect()
        assert connected, "❌ Error: No se pudo conectar el WebSocket de WebRTC"
        print("✅ WebSocket de WebRTC conectado correctamente.")

        print("⌛ Esperando confirmación de conexión al chat...")
        received_msg = await viewer_webrtc_ws.receive_json_from(timeout=5)
        print(f"💬 Evento recibido en WebRTC: {received_msg}")

        assert received_msg["type"] == "chat_auto_connected", "❌ Error: No se recibió confirmación de conexión al chat"
        assert received_msg["chat_room_id"] == str(self.chat_room.id), "❌ Error: El chat conectado no es el correcto"
        print("✅ Confirmación de conexión al chat recibida correctamente.")

        print("🔌 Conectando WebSocket de chat (viewer)...")
        viewer_chat_ws = WebsocketCommunicator(application, self.chat_ws_url, headers=headers)
        connected, _ = await viewer_chat_ws.connect()
        assert connected, "❌ Error: No se pudo conectar el WebSocket del chat"
        print("✅ WebSocket de chat conectado correctamente.")

        print("💬 Enviando mensaje en el chat desde el viewer...")
        message_data = {"message": "¡Hola a todos en el chat!"}
        await viewer_chat_ws.send_json_to(message_data)
        print("✅ Mensaje enviado correctamente")

        print("⌛ Esperando a que el mensaje se almacene en la BD...")
        await asyncio.sleep(1)

        messages = await sync_to_async(lambda: list(ChatMessage.objects.filter(chat_room=self.chat_room)))()
        print(f"📌 Mensajes encontrados en la BD: {len(messages)}")

        for msg in messages:
            print(f"📝 Mensaje en BD ->Contenido: '{msg.content}', Timestamp: {msg.timestamp}")

        assert len(messages) == 2, "❌ Error: El mensaje no se almacenó en la BD correctamente"
        assert messages[1].content == "¡Hola a todos en el chat!", "❌ Error: El mensaje almacenado no coincide"

        print("⌛ Esperando recibir el mensaje en el WebSocket del chat...")
        received_msg_chat = await viewer_chat_ws.receive_json_from(timeout=5)
        print(f"💬 Mensaje recibido en WebSocket del chat: {received_msg_chat}")

        assert received_msg_chat["message"] == "¡Hola a todos en el chat!", "❌ Error: El mensaje recibido en el chat no coincide"

        print("✅ Mensaje almacenado y recibido correctamente en WebRTC y Chat")

        print("🔌 Cerrando conexiones WebSocket")
        await viewer_chat_ws.disconnect()
        await viewer_webrtc_ws.disconnect()
        print("✅ WebSockets cerrados correctamente.")