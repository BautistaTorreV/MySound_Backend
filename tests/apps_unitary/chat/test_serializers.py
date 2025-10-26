from django.utils import timezone
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.test import APITestCase
from apps.chat.models import ChatRoom, ChatUser, ChatMessage, ChatBan
from apps.chat.serializers import ChatUserSerializer, ChatMessageSerializer, ChatBanSerializer, ChatRoomSerializer
from apps.users.models import User
import os
from dotenv import load_dotenv
from apps.streams.models import Stream

load_dotenv()


class ChatSerializerTest(APITestCase):

    def setUp(self):
        """ Configuración inicial para los tests """
        self.user = User.objects.create_user(
            email=os.getenv("TEST_USER_EMAIL"),
            username=os.getenv("TEST_USER_NAME"),
            password=os.getenv("TEST_USER_PASSWORD")
        )
        self.moderator = User.objects.create_user(
            email="mod@example.com",
            username="moderator",
            password="modpassword"
        )
        Stream.objects.filter(host=self.user).delete()
        Stream.objects.filter(host=self.moderator).delete()
        self.stream = Stream.objects.create(
            host=self.user,
            title="Test Stream",
            stream_key="testkey123",
            status="live"
        )

        self.chat_room = ChatRoom.objects.create(stream=self.stream)
        self.chat_user = ChatUser.objects.create(user=self.user, chat_room=self.chat_room, role="viewer")
        self.moderator_chat_user = ChatUser.objects.create(user=self.moderator, chat_room=self.chat_room, role="moderator")

       
        self.request = self.client
        self.request.user = self.user  

    # ----------------------------- #
    #   CHAT USER SERIALIZER TESTS  #
    # ----------------------------- #

    def test_chat_user_serializer_valid(self):
        """ Verifica que se serializa correctamente un usuario de chat """
        serializer = ChatUserSerializer(instance=self.chat_user)
        data = serializer.data

        self.assertEqual(data["user"], self.user.username)  
        self.assertEqual(data["role"], "viewer")

    def test_chat_user_serializer_banned_user(self):
        """ Un usuario baneado no debe ser validado """
        ban = ChatBan.objects.create(
            issued_by=self.moderator_chat_user,
            reason="Spam",
            duration=timezone.timedelta(days=1),
            expires_at=timezone.now() + timezone.timedelta(days=1),
        )
        self.chat_user.bans.add(ban)

        serializer = ChatUserSerializer(instance=self.chat_user)

        with self.assertRaises(ValidationError) as e:
            serializer.validate({})

        self.assertIn("No puedes unirte al chat, estás baneado.", str(e.exception))

    # ----------------------------- #
    #  CHAT MESSAGE SERIALIZER TESTS #
    # ----------------------------- #

    def test_chat_message_serializer_valid(self):
       
        message = ChatMessage.objects.create(chat_room=self.chat_room, user=self.chat_user, content="Hola!")
        serializer = ChatMessageSerializer(instance=message)
        data = serializer.data

        self.assertEqual(data["user"], self.user.username)  
        self.assertEqual(data["content"], "Hola!")

    def test_chat_message_serializer_banned_user(self):
        
        ban = ChatBan.objects.create(
            issued_by=self.moderator_chat_user,
            reason="Spam",
            duration=timezone.timedelta(days=1),
            expires_at=timezone.now() + timezone.timedelta(days=1),
        )
        self.chat_user.bans.add(ban)

        data = {"chat_room": self.chat_room.id, "user": self.user.id, "content": "Mensaje bloqueado"}

        serializer = ChatMessageSerializer(data=data, context={"request": self.request})  

        with self.assertRaises(PermissionDenied) as e:  
             serializer.is_valid(raise_exception=True)

        self.assertIn("No puedes enviar mensajes, estás baneado.", str(e.exception))

    # ----------------------------- #
    #   CHAT BAN SERIALIZER TESTS   #
    # ----------------------------- #

    def test_chat_ban_serializer_valid(self):
        
        ban = ChatBan.objects.create(
            issued_by=self.moderator_chat_user,
            reason="Spam",
            duration=timezone.timedelta(days=1),
            expires_at=timezone.now() + timezone.timedelta(days=1),
        )

        serializer = ChatBanSerializer(instance=ban)
        data = serializer.data

        self.assertEqual(data["issued_by"], self.moderator.username)  
        self.assertEqual(data["reason"], "Spam")
        self.assertTrue(data["is_active"])

    def test_chat_ban_serializer_expired(self):
       
        ban = ChatBan.objects.create(
            issued_by=self.moderator_chat_user,
            reason="Spam",
            duration=timezone.timedelta(days=1),
            expires_at=timezone.now() - timezone.timedelta(days=1),
        )

        serializer = ChatBanSerializer(instance=ban)
        data = serializer.data

        self.assertFalse(data["is_active"])

    # ----------------------------- #
    #   CHAT ROOM SERIALIZER TESTS  #
    # ----------------------------- #

    def test_chat_room_serializer(self):
     
     ChatMessage.objects.all().delete()

     
     message = ChatMessage.objects.create(chat_room=self.chat_room, user=self.chat_user, content="¡Bienvenidos!")

     serializer = ChatRoomSerializer(instance=self.chat_room)
     data = serializer.data

     self.assertEqual(data["stream"], str(self.chat_room.stream))
     self.assertEqual(len(data["users"]), 2)  
     self.assertEqual(len(data["messages"]), 1)
     self.assertEqual(data["messages"][0]["content"], "¡Bienvenidos!")
