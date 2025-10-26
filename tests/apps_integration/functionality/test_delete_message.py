import pytest
import asyncio
import json
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from asgiref.sync import sync_to_async
from channels.testing import WebsocketCommunicator
from apps.streams.models import StreamConfig
from apps.chat.models import ChatRoom, ChatMessage, ChatUser
from config.asgi import application
import os
from dotenv import load_dotenv
load_dotenv()
User = get_user_model()

@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
class TestChatDeleteMessage:
    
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

        self.cohost = await User.objects.acreate(username=os.getenv("TEST_COHOST_NAME"), email=os.getenv("TEST_COHOST_EMAIL"))
        self.cohost.set_password(os.getenv("TEST_COHOST_PASSWORD"))
        await sync_to_async(self.cohost.save)()

        print("🔹 Verificando existencia de Stream")
        self.stream = await sync_to_async(lambda: getattr(self.host, 'stream', None))()
        assert self.stream, "❌ Error: No se encontró un stream asociado al host."
        print(f"✅ Stream asociado al host -> ID: {self.stream.id}")

        print("🔹 Configurando stream")
        self.stream_config, created = await StreamConfig.objects.aget_or_create(stream=self.stream)
        self.stream_config.allow_chat = True
        await sync_to_async(self.stream_config.save)()
        print("✅ Configuración del stream actualizada correctamente")

        print("🔹 Iniciando el stream")
        await sync_to_async(self.stream.start_stream)()
        await asyncio.sleep(1)  
        
        print("🔹 Verificando creación de ChatRoom")
        self.chat_room, created = await ChatRoom.objects.aget_or_create(stream=self.stream)
        print(f"✅ ChatRoom obtenido/creado con ID: {self.chat_room.id}")

        self.chat_ws_url = f"ws/chat/{self.chat_room.id}/"
        print(f"🔗 URL WebSocket Chat: {self.chat_ws_url}")

        self.chat_host = await sync_to_async(ChatUser.objects.create)(chat_room=self.chat_room, user=self.host, role="host")
        self.chat_viewer = await sync_to_async(ChatUser.objects.create)(chat_room=self.chat_room, user=self.viewer, role="viewer")
        self.chat_cohost = await sync_to_async(ChatUser.objects.create)(chat_room=self.chat_room, user=self.cohost, role="cohost")

        print("🔹 Obteniendo tokens de autenticación para WebSockets")
        self.host_token = await self.get_auth_token(os.getenv("TEST_HOST_EMAIL"), os.getenv("TEST_HOST_PASSWORD"))
        self.viewer_token = await self.get_auth_token(os.getenv("TEST_LISTENER_EMAIL"), os.getenv("TEST_LISTENER_PASSWORD"))
        self.cohost_token = await self.get_auth_token(os.getenv("TEST_COHOST_EMAIL"), os.getenv("TEST_COHOST_PASSWORD"))

        assert self.host_token, "❌ No se pudo obtener el token del host"
        assert self.viewer_token, "❌ No se pudo obtener el token del viewer"
        assert self.cohost_token, "❌ No se pudo obtener el token del cohost"

    async def get_auth_token(self, email, password):
        response = await sync_to_async(self.client.post)("/api/token/", {"email": email, "password": password})
        return response.json().get("access") if response.status_code == 200 else None

    async def test_cohost_deletes_other_message(self):
        
        print("💬 Enviando mensaje desde el viewer...")
        message = await sync_to_async(ChatMessage.objects.create)(
            chat_room=self.chat_room, user=self.chat_viewer, content="Mensaje a eliminar"
        )
        print(f"✅ Mensaje guardado en BD -> ID: {message.id}")

        print("🗑️ Intentando eliminar el mensaje como cohost...")
        response = await sync_to_async(self.client.delete)(
            f"/api/chat/messages/{message.id}/delete/",
            HTTP_AUTHORIZATION=f"Bearer {self.cohost_token}",
        )

        print("📌 Respuesta de eliminación:", response.status_code)
        assert response.status_code == 200, "❌ Error: El cohost no pudo eliminar el mensaje"

       
        message_exists = await sync_to_async(ChatMessage.objects.filter)(id=message.id)
        assert not await sync_to_async(message_exists.exists)(), "❌ Error: El mensaje aún está en la base de datos después de la eliminación"

    async def test_viewer_cannot_delete_other_message(self):
        
        print("💬 Enviando mensaje desde el host...")
        message = await sync_to_async(ChatMessage.objects.create)(
            chat_room=self.chat_room, user=self.chat_host, content="Mensaje no eliminable"
        )
        print(f"✅ Mensaje guardado en BD -> ID: {message.id}")

        print("🚫 Intentando eliminar el mensaje como viewer (debe fallar)...")
        response = await sync_to_async(self.client.delete)(
            f"/api/chat/messages/{message.id}/delete/",
            HTTP_AUTHORIZATION=f"Bearer {self.viewer_token}",
        )

        print("📌 Respuesta de eliminación:", response.status_code)
        assert response.status_code == 403, "❌ Error: El viewer NO debería poder eliminar mensajes"

       
        message_exists = await sync_to_async(ChatMessage.objects.filter)(id=message.id)
        assert await sync_to_async(message_exists.exists)(), "❌ Error: El mensaje fue eliminado cuando no debería haberlo sido"


    async def test_message_disappears_for_viewers(self):
     
     print("💬 Enviando mensaje desde el host...")
     message = await sync_to_async(ChatMessage.objects.create)(
        chat_room=self.chat_room, user=self.chat_host, content="Mensaje a eliminar"
     )
     print(f"✅ Mensaje guardado en BD -> ID: {message.id}")

     print("🔌 Conectando WebSocket de chat (viewer)...")
     headers = [(b"authorization", f"Bearer {self.viewer_token}".encode())]
     viewer_ws = WebsocketCommunicator(application, self.chat_ws_url, headers=headers)
     connected, _ = await viewer_ws.connect()
     assert connected, "❌ Error: No se pudo conectar el WebSocket para el viewer"

     print("🗑️ Intentando eliminar el mensaje como cohost...")
     response = await sync_to_async(self.client.delete)(
        f"/api/chat/messages/{message.id}/delete/",
        HTTP_AUTHORIZATION=f"Bearer {self.cohost_token}",
     )

     print("📌 Respuesta de eliminación:", response.status_code)
     assert response.status_code == 200, "❌ Error: El cohost no pudo eliminar el mensaje"

     print("⌛ Esperando recibir el evento de eliminación en el WebSocket del viewer...")
     received_msg = await viewer_ws.receive_json_from(timeout=5)
     print(f"💬 Evento recibido en tiempo real: {received_msg}")

     assert received_msg["type"] == "chat.message_deleted", "❌ Error: No se recibió evento de eliminación"
     assert received_msg["message_id"] == str(message.id), "❌ Error: El ID del mensaje eliminado no coincide"

     print("✅ Viewer recibió la notificación de eliminación correctamente")

     print("🔌 Cerrando conexiones WebSocket")
     await viewer_ws.disconnect()
     print("✅ WebSockets cerrados correctamente.")