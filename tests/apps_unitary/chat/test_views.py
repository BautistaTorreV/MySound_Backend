from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from apps.chat.models import ChatRoom, ChatUser, ChatMessage, ChatBan
from apps.streams.models import Stream
from django.utils.timezone import now, timedelta
from rest_framework_simplejwt.tokens import AccessToken
import json

User = get_user_model()





class ChatRoomViewSetTest(APITestCase):
    def setUp(self):
        # Limpiar todos los objetos relacionados para aislamiento total
        ChatUser.objects.all().delete()
        ChatRoom.objects.all().delete()
        ChatMessage.objects.all().delete()
        ChatBan.objects.all().delete()
        Stream.objects.all().delete()
        User.objects.all().delete()
        self.user = User.objects.create_user(username="testuser", email="test@example.com", password="password")
        self.other_user = User.objects.create_user(username="otheruser", email="other@example.com", password="password")
        Stream.objects.filter(host=self.user).delete()
        Stream.objects.filter(host=self.other_user).delete()
        self.stream = Stream.objects.create(host=self.user, title="Test Stream", stream_key="testkey123", status="live")
        self.chat_room = ChatRoom.objects.create(stream=self.stream)
        self.token = str(AccessToken.for_user(self.user))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')

    def test_get_chat_rooms(self):
        response = self.client.get("/api/chat/rooms/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        print(f"DEBUG response.data: {response.data}")
        rooms = response.data["results"]
        filtered = [room for room in rooms if str(room.get("id")) == str(self.chat_room.id)]
        self.assertEqual(len(filtered), 1)

    def test_close_chat_room(self):
        response = self.client.post(f"/api/chat/rooms/{self.chat_room.id}/close/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], "Chat cerrado correctamente.")


class ChatUserViewSetTest(APITestCase):
    def setUp(self):
        # Limpiar todos los objetos relacionados para aislamiento total
        ChatUser.objects.all().delete()
        ChatRoom.objects.all().delete()
        ChatMessage.objects.all().delete()
        ChatBan.objects.all().delete()
        Stream.objects.all().delete()
        User.objects.all().delete()
        self.user = User.objects.create_user(username="testuser", email="test@example.com", password="password")
        self.other_user = User.objects.create_user(username="otheruser", email="other@example.com", password="password")
        Stream.objects.filter(host=self.user).delete()
        Stream.objects.filter(host=self.other_user).delete()
        self.stream = Stream.objects.create(host=self.user, title="Test Stream", stream_key="testkey123", status="live")
        self.chat_room = ChatRoom.objects.create(stream=self.stream)
        self.chat_user = ChatUser.objects.create(user=self.other_user, chat_room=self.chat_room, role="viewer")
        self.token = str(AccessToken.for_user(self.user))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')

    def test_get_chat_users(self):
        response = self.client.get("/api/chat/users/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        print(f"DEBUG response.data: {response.data}")
        users = response.data["results"]
        filtered = [user for user in users if str(user.get("id")) == str(self.chat_user.id)]
        self.assertEqual(len(filtered), 1)

    def test_promote_to_cohost(self):
        response = self.client.post(f"/api/chat/users/{self.chat_user.id}/promote/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], f"{self.chat_user.user.username} ahora es co-host.")

    def test_promote_to_cohost_no_permission(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(self.other_user)}')
        print(f"Usuario a promover: {self.chat_user.id}, {self.chat_user.user.username}, {self.chat_user.role}")
        response = self.client.post(f"/api/chat/users/{self.chat_user.id}/promote/")
        print(f"URL utilizada en test: /api/chat/users/{self.chat_user.id}/promote/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class ChatMessageViewSetTest(APITestCase):
    
    def setUp(self):
        # Limpiar todos los objetos relacionados para aislamiento total
        ChatUser.objects.all().delete()
        ChatRoom.objects.all().delete()
        ChatMessage.objects.all().delete()
        ChatBan.objects.all().delete()
        Stream.objects.all().delete()
        User.objects.all().delete()
        self.user = User.objects.create_user(username="testuser", email="test@example.com", password="password")
        self.other_user = User.objects.create_user(username="otheruser", email="other@example.com", password="password")
        Stream.objects.filter(host=self.user).delete()
        Stream.objects.filter(host=self.other_user).delete()
        self.stream = Stream.objects.create(host=self.user, title="Test Stream", stream_key="testkey123", status="live")
        self.chat_room = ChatRoom.objects.create(stream=self.stream)
        # Eliminar cualquier registro previo de ChatUser para evitar duplicados
        ChatUser.objects.filter(user=self.user, chat_room=self.chat_room).delete()
        ChatUser.objects.filter(user=self.other_user, chat_room=self.chat_room).delete()
        # Crear usuarios con los roles correctos
        self.chat_user = ChatUser.objects.create(user=self.user, chat_room=self.chat_room, role="cohost")
        self.other_chat_user = ChatUser.objects.create(user=self.other_user, chat_room=self.chat_room, role="viewer")
        self.token = str(AccessToken.for_user(self.user))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')


    def test_send_message_banned_user(self):
     """ Verifica que un usuario baneado no puede enviar mensajes """

     # 🔹 Baneo al usuario viewer (other_chat_user)
     ban = ChatBan.objects.create(
        issued_by=self.chat_user,  # El cohost emite el baneo
        reason="Spam",
        duration=timedelta(days=1),
        expires_at=now() + timedelta(days=1),
        is_active=True
     )

     # 🔹 Se agrega el baneo al usuario viewer
     self.other_chat_user.bans.add(ban)
     print(f"🔴 Baneo activo para {self.other_chat_user.user.username}: {ban.is_active}")

     # ✅ Verificar si el usuario realmente está baneado en la base de datos
     active_ban = ChatBan.objects.filter(
        banned_users=self.other_chat_user,
        is_active=True
     ).exists()
     print(f"⚠️ ¿Usuario aparece como baneado en DB? {active_ban}")

     # 🔹 Cambiar la autenticación al usuario baneado
     self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(self.other_chat_user.user)}')

     # 🔹 Intento de enviar mensaje por el usuario baneado
     data = {"chat_room": str(self.chat_room.id), "content": "No puedo enviar esto"}
     response = self.client.post("/api/chat/messages/", data)

     print(f"🔴 Respuesta al enviar mensaje baneado: {response.status_code} -> {response.data}")

     # 🚨 Asegurar que no es un error `400`, sino `403 Forbidden`
     if response.status_code == 400:
        print(f"⚠️ ERROR: El código 400 indica un fallo en el serializer en lugar de la lógica de permisos.")

     # 🔹 Asegurar que la respuesta sea un 403 (Forbidden)
     self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
     self.assertEqual(response.data["detail"], "No puedes enviar mensajes, estás baneado.")


    def test_delete_message_as_cohost(self):
     """ Verifica que un cohost pueda eliminar un mensaje """
     message = ChatMessage.objects.create(chat_room=self.chat_room, user=self.other_chat_user, content="Mensaje de otro usuario")
     print(f"🔵 Mensaje creado por: {message.user.user.username}")

     response = self.client.delete(f"/api/chat/messages/{message.id}/delete/")
     print(f"🔵 Respuesta al eliminar mensaje como cohost: {response.status_code} -> {response.data}")

     # 🚨 Verificar el estado de `ChatUser` en la DB antes de la validación
     chat_user = ChatUser.objects.get(user=self.user, chat_room=self.chat_room)
     print(f"🛠 Verificación en BD - Usuario: {chat_user.user.username}, Rol: {chat_user.role}")

     self.assertEqual(response.status_code, status.HTTP_200_OK)
     self.assertEqual(response.data["message"], "Mensaje eliminado correctamente.")


class ChatBanViewSetTest(APITestCase):
    def setUp(self):
        # Limpiar todos los objetos relacionados para aislamiento total
        ChatUser.objects.all().delete()
        ChatRoom.objects.all().delete()
        ChatMessage.objects.all().delete()
        ChatBan.objects.all().delete()
        Stream.objects.all().delete()
        User.objects.all().delete()
        self.user = User.objects.create_user(username="testuser", email="test@example.com", password="password")
        self.other_user = User.objects.create_user(username="otheruser", email="other@example.com", password="password")
        Stream.objects.filter(host=self.user).delete()
        Stream.objects.filter(host=self.other_user).delete()
        self.stream = Stream.objects.create(host=self.user, title="Test Stream", stream_key="testkey123", status="live")
        self.chat_room = ChatRoom.objects.create(stream=self.stream)
        self.cohost = ChatUser.objects.create(user=self.user, chat_room=self.chat_room, role="cohost")
        self.chat_user = ChatUser.objects.create(user=self.other_user, chat_room=self.chat_room, role="viewer")
        self.ban = ChatBan.objects.create(issued_by=self.cohost, reason="Spam", duration=timedelta(days=1), expires_at=now() + timedelta(days=1))
        self.chat_user.bans.add(self.ban)
        self.token = str(AccessToken.for_user(self.user))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')

    def test_get_chat_bans(self):
        response = self.client.get("/api/chat/bans/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        print(f"DEBUG response.data: {response.data}")
        bans = response.data["results"]
        filtered = [ban for ban in bans if str(ban.get("id")) == str(self.ban.id)]
        self.assertEqual(len(filtered), 1)

    def test_unban_user(self):
        response = self.client.post(f"/api/chat/bans/{self.ban.id}/unban/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], f"El usuario ha sido desbaneado de {self.ban.issued_by.chat_room}.")

    def test_unban_user_no_permission(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {AccessToken.for_user(self.other_user)}')
        response = self.client.post(f"/api/chat/bans/{self.ban.id}/unban/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)