import uuid
import pytest
from django.utils import timezone
from django.db.utils import IntegrityError
from django.core.exceptions import ValidationError, PermissionDenied
from django.test import TestCase
from apps.users.models import User
from apps.streams.models import Stream
from apps.chat.models import ChatRoom, ChatUser, ChatMessage, ChatBan

from django.db.models.signals import post_save, post_delete, m2m_changed
from apps.chat.models import ChatUser, ChatBan
from apps.chat.signals import notify_user_joined, notify_user_left, notify_user_banned, notify_user_unbanned


import os
from dotenv import load_dotenv
load_dotenv()
@pytest.mark.django_db
class ChatModelsTest(TestCase):

    def setUp(self):
        
        post_save.disconnect(receiver=notify_user_joined, sender=ChatUser)
        post_delete.disconnect(receiver=notify_user_left, sender=ChatUser)
        m2m_changed.disconnect(receiver=notify_user_banned, sender=ChatUser.bans.through)
        m2m_changed.disconnect(receiver=notify_user_unbanned, sender=ChatUser.bans.through)

        self.host = User.objects.create_user(username="hostuser", email="host@example.com", password="password123")
        self.viewer = User.objects.create_user(username="vieweruser", email="viewer@example.com", password="password123")
        self.cohost = User.objects.create_user(username="cohostuser", email="cohost@example.com", password="password123")

        for user in [self.host, self.viewer, self.cohost]:
            Stream.objects.filter(host=user).delete()

        self.stream = Stream.objects.create(host=self.host, title="Test Stream", stream_key="test_key", status="live")
        self.chat_room = ChatRoom.objects.create(stream=self.stream)

        
        self.host_chat_user = ChatUser.objects.create(chat_room=self.chat_room, user=self.host, role="host")
        self.viewer_chat_user = ChatUser.objects.create(chat_room=self.chat_room, user=self.viewer, role="viewer")
        self.cohost_chat_user = ChatUser.objects.create(chat_room=self.chat_room, user=self.cohost, role="cohost")

        
        post_save.connect(receiver=notify_user_joined, sender=ChatUser)
        post_delete.connect(receiver=notify_user_left, sender=ChatUser)
        m2m_changed.connect(receiver=notify_user_banned, sender=ChatUser.bans.through)
        m2m_changed.connect(receiver=notify_user_unbanned, sender=ChatUser.bans.through)
    # ------------------------- #
    #   TEST: CHAT ROOM         #
    # ------------------------- #

    def test_chat_room_creation(self):
        
        self.assertEqual(self.chat_room.stream, self.stream)

    def test_chat_room_get_messages_empty(self):
        
        self.assertEqual(self.chat_room.get_messages().count(), 0)

    def test_chat_room_close_room(self):
        
        ChatMessage.objects.create(chat_room=self.chat_room, user=self.viewer_chat_user, content="Mensaje de prueba")
        self.assertEqual(self.chat_room.get_messages().count(), 1)
        self.chat_room.close_room()
        self.assertEqual(self.chat_room.get_messages().count(), 0)

    # ------------------------- #
    #   TEST: CHAT USER         #
    # ------------------------- #

    def test_chat_user_creation(self):
       
        self.assertEqual(self.viewer_chat_user.chat_room, self.chat_room)
        self.assertEqual(self.viewer_chat_user.user, self.viewer)
        self.assertEqual(self.viewer_chat_user.role, "viewer")

    def test_join_chat_user_banned(self):
        
        ban = ChatBan.objects.create(issued_by=self.cohost_chat_user, reason="Spam", duration=timezone.timedelta(days=1))
        self.viewer_chat_user.bans.add(ban)
        with self.assertRaises(ValueError):
            self.viewer_chat_user.join_chat()

    def test_leave_chat(self):
        
        self.viewer_chat_user.leave_chat()
        self.assertFalse(ChatUser.objects.filter(id=self.viewer_chat_user.id).exists())

    def test_ban_user_by_cohost(self):
        
        self.cohost_chat_user.ban_user(target_user=self.viewer_chat_user, reason="Spam", duration=timezone.timedelta(hours=1))
        self.assertTrue(self.viewer_chat_user.bans.filter(is_active=True).exists())

    def test_unban_user_by_cohost(self):
        
        ban = ChatBan.objects.create(issued_by=self.cohost_chat_user, reason="Spam", duration=timezone.timedelta(days=1))
        self.viewer_chat_user.bans.add(ban)
        self.assertTrue(self.viewer_chat_user.bans.filter(is_active=True).exists())

        self.cohost_chat_user.unban_user(self.viewer_chat_user)
        self.assertFalse(self.viewer_chat_user.bans.filter(is_active=True).exists())

    def test_ban_user_permission_denied(self):
        
        with self.assertRaises(PermissionError):
            self.viewer_chat_user.ban_user(target_user=self.cohost_chat_user, reason="Spam", duration=timezone.timedelta(days=1))

    def test_unban_user_permission_denied(self):
        
        with self.assertRaises(PermissionError):
            self.viewer_chat_user.unban_user(self.cohost_chat_user)

    def test_chat_ban_expiration(self):
        
        ban = ChatBan.objects.create(
            issued_by=self.cohost_chat_user,  
            reason="Flood",
            duration=timezone.timedelta(seconds=1),
            expires_at=timezone.now() + timezone.timedelta(seconds=1),
        )
        self.assertTrue(ban.is_active)  

        
        ban.expires_at = timezone.now() - timezone.timedelta(seconds=1)
        ban.save()
        ban.refresh_from_db()
        self.assertFalse(ban.is_active)