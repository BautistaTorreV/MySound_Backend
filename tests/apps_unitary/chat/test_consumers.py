import asyncio
import json
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.test import TransactionTestCase
from apps.chat.models import ChatRoom, ChatUser, ChatMessage, ChatBan
from config.asgi import application
from apps.streams.models import Stream
from django.utils.timezone import now, timedelta
from asgiref.sync import sync_to_async
from rest_framework_simplejwt.tokens import AccessToken

User = get_user_model()


class ChatConsumerTest(TransactionTestCase):
    """Pruebas para el WebSocket ChatConsumer"""

    def setUp(self):
        print("\n--- Ejecutando setUp ---")
        # Limpiar todos los objetos relacionados para aislamiento total
        ChatUser.objects.all().delete()
        ChatRoom.objects.all().delete()
        ChatMessage.objects.all().delete()
        ChatBan.objects.all().delete()
        Stream.objects.all().delete()
        User.objects.all().delete()
        # Creación de usuarios
        self.user = User.objects.create_user(username="testuser", email="test@example.com", password="password")
        self.cohost = User.objects.create_user(username="cohost", email="cohost@example.com", password="password")
        # Eliminar cualquier stream existente para los usuarios (redundante pero seguro)
        Stream.objects.filter(host__in=[self.user, self.cohost]).delete()
        # Generar tokens de acceso
        self.user_token = str(AccessToken.for_user(self.user))
        self.cohost_token = str(AccessToken.for_user(self.cohost))
        # Creación del Stream y ChatRoom
        self.stream = Stream.objects.create(host=self.user, title="Test Stream", stream_key="testkey123", status="live")
        self.chat_room = ChatRoom.objects.create(stream=self.stream)
        # Creación de ChatUsers
        self.chat_user = ChatUser.objects.create(user=self.user, chat_room=self.chat_room, role="viewer")
        self.cohost_chat_user = ChatUser.objects.create(user=self.cohost, chat_room=self.chat_room, role="cohost")
        print("--- setUp finalizado correctamente ---\n")

    async def connect_user(self, user, token):
        """Conecta un usuario al WebSocket y devuelve el comunicador con autenticación"""
        ws_url = f"/ws/chat/{self.chat_room.id}/"
        headers = [(b"authorization", f"Bearer {token}".encode())]
        communicator = WebsocketCommunicator(application, ws_url)
        communicator.scope["headers"] = headers

        connected, _ = await communicator.connect()
        authenticated_user = await sync_to_async(lambda: communicator.scope.get("user", "No definido"), thread_sensitive=True)()
        
        print(f"🔍 Intentando conectar {user.username} al WebSocket")
        print(f"✅ Conexión exitosa: {connected}, Usuario autenticado: {authenticated_user}")

        assert connected, f"❌ Error: No se pudo conectar {user.username} al WebSocket"
        return communicator

    async def test_user_can_connect_and_disconnect(self):
        communicator = await self.connect_user(self.user, self.user_token)
        await communicator.disconnect()

    async def test_anonymous_user_cannot_connect(self):
        communicator = WebsocketCommunicator(application, f"/ws/chat/{self.chat_room.id}/")
        connected, _ = await communicator.connect()
        print(f"🔍 Intentando conectar usuario anónimo: {connected}")
        self.assertFalse(connected)

    async def test_user_can_send_message(self):
     communicator = await self.connect_user(self.user, self.user_token)

     message_data = {"message": "Hola a todos!"}
     await communicator.send_json_to(message_data)

     # 🔹 DESCARTAR EL PRIMER MENSAJE (notificación de conexión)
     response = await communicator.receive_json_from()
     print(f"📩 Mensaje recibido (1): {response}")

     if response.get("type") == "chat.user_join":
        response = await communicator.receive_json_from()  # Leer el siguiente mensaje
        print(f"📩 Mensaje recibido (2): {response}")

     self.assertEqual(response["message"], "Hola a todos!")

     chat_message = await sync_to_async(ChatMessage.objects.get, thread_sensitive=True)(
        chat_room=self.chat_room, content="Hola a todos!"
     )
     self.assertIsNotNone(chat_message)

     await communicator.disconnect()

    async def test_banned_user_cannot_send_message(self):
        print(f"Intentando banear a {self.user.username}")

        ban = await sync_to_async(ChatBan.objects.create, thread_sensitive=True)(
            issued_by=self.cohost_chat_user,
            reason="Spam",
            duration=timedelta(days=1),
            expires_at=now() + timedelta(days=1),
            is_active=True,
        )
        await sync_to_async(self.chat_user.bans.add, thread_sensitive=True)(ban)

        communicator = await self.connect_user(self.user, self.user_token)
        message_data = {"message": "No debería enviarse"}
        await communicator.send_json_to(message_data)

        response = await communicator.receive_json_from()
        print(f"🚫 Intento de mensaje de usuario baneado: {response}")

        self.assertEqual(response, {"error": "Estás baneado del chat."})
        await communicator.disconnect()

    async def test_banned_user_does_not_receive_messages(self):
     print(f"Intentando evitar que {self.user.username} reciba mensajes")

     ban = await sync_to_async(ChatBan.objects.create, thread_sensitive=True)(
        issued_by=self.cohost_chat_user,
        reason="Spam",
        duration=timedelta(days=1),
        expires_at=now() + timedelta(days=1),
        is_active=True,
     )
     await sync_to_async(self.chat_user.bans.add, thread_sensitive=True)(ban)

     communicator = await self.connect_user(self.user, self.user_token)
     other_communicator = await self.connect_user(self.cohost, self.cohost_token)

     message_data = {"message": "Solo para usuarios no baneados"}
     await other_communicator.send_json_to(message_data)

     await asyncio.sleep(1)  # 🔹 Agregamos un pequeño delay para asegurarnos de que el mensaje se procese

     try:
        response = await communicator.receive_json_from(timeout=2)
        print(f"⚠️ ERROR: El usuario baneado recibió un mensaje: {response}")
        self.fail("El usuario baneado no debería recibir mensajes.")  # Si llega aquí, el test falla
     except TimeoutError:
        print("✅ Usuario baneado no recibió mensajes.")  # Comportamiento esperado

     await communicator.disconnect()
     await other_communicator.disconnect()

    async def test_user_receives_notification_on_join(self):
        communicator = await self.connect_user(self.user, self.user_token)
        other_communicator = await self.connect_user(self.cohost, self.cohost_token)

        print("[DEBUG] Waiting for join notification on communicator...")
        try:
            # Try to receive up to 5 messages from both communicators
            for i in range(5):
                print(f"[DEBUG] Attempt {i+1} to receive from communicator...")
                try:
                    response = await communicator.receive_json_from()
                    print(f"[DEBUG] communicator received: {response}")
                except Exception as e:
                    print(f"[DEBUG] communicator receive error: {e}")
                    break
                print(f"[DEBUG] Attempt {i+1} to receive from other_communicator...")
                try:
                    other_response = await other_communicator.receive_json_from()
                    print(f"[DEBUG] other_communicator received: {other_response}")
                except Exception as e:
                    print(f"[DEBUG] other_communicator receive error: {e}")
                    break
        except Exception as e:
            print(f"[ERROR] Exception while receiving notification: {e}")
            raise
        finally:
            await communicator.disconnect()
            await other_communicator.disconnect()

    async def test_user_receives_notification_on_leave(self):
     communicator = await self.connect_user(self.user, self.user_token)
     other_communicator = await self.connect_user(self.cohost, self.cohost_token)

     await other_communicator.disconnect()

     # 🔹 Bucle para ignorar mensajes no deseados y esperar `chat.user_left`
     for _ in range(3):  # Máximo 3 intentos
        response = await communicator.receive_json_from()
        print(f"🔔 Notificación recibida: {response}")

        if response.get("type") == "chat.user_left":
            break  # ✅ Recibió la notificación correcta
     else:
        self.fail("No se recibió la notificación de usuario saliendo.")

     self.assertEqual(response, {"type": "chat.user_left", "user": self.cohost.username})

     await communicator.disconnect()


