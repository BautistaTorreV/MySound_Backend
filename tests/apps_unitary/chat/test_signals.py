from django.test import TestCase
from django.utils.timezone import now, timedelta
from apps.chat.models import ChatRoom, ChatUser, ChatMessage, ChatBan
from apps.users.models import User
from apps.streams.models import Stream

class ChatSignalsTest(TestCase):

    def setUp(self):
        """ Configuración inicial de usuarios, stream y chat """
        self.user = User.objects.create_user(username="testuser", email="test@example.com", password="password")
        self.other_user = User.objects.create_user(username="otheruser", email="other@example.com", password="password")
        Stream.objects.filter(host=self.user).delete()
        Stream.objects.filter(host=self.other_user).delete()
        self.stream = Stream.objects.create(host=self.user, title="Test Stream", stream_key="testkey123", status="live")
        self.chat_room = ChatRoom.objects.create(stream=self.stream)

    def test_notify_user_joined(self):
        """ ✅ Verifica que se genera un mensaje cuando un usuario se une al chat """
        chat_user = ChatUser.objects.create(user=self.other_user, chat_room=self.chat_room, role="viewer")

        # Verificar que se creó un mensaje del sistema
        message = ChatMessage.objects.filter(chat_room=self.chat_room).last()
        self.assertIsNotNone(message)
        self.assertEqual(message.content, f"🔹 {chat_user.user.username} se ha unido al chat.")

    def test_notify_user_left(self):
     """ ✅ Verifica que se genera un mensaje cuando un usuario abandona el chat """
     chat_user = ChatUser.objects.create(user=self.other_user, chat_room=self.chat_room, role="viewer")
     chat_user.delete()  # Eliminar usuario para disparar el signal

     # 📌 Asegurar que se obtiene el mensaje correcto
     message = ChatMessage.objects.filter(chat_room=self.chat_room, is_system=True).order_by('-timestamp').first()
    
     self.assertIsNotNone(message)
     self.assertEqual(message.content, f"❌ {chat_user.user.username} ha salido del chat.")
    

    def test_notify_user_banned(self):
     """ ✅ Verifica que se genera un mensaje cuando un usuario es baneado """
     chat_user = ChatUser.objects.create(user=self.other_user, chat_room=self.chat_room, role="viewer")
     cohost_user = ChatUser.objects.create(user=self.user, chat_room=self.chat_room, role="cohost")

     # ✅ Crear y agregar el baneo correctamente
     ban = ChatBan.objects.create(
        issued_by=cohost_user,
        reason="Spam",
        duration=timedelta(days=1),
        expires_at=now() + timedelta(days=1),
        is_active=True
     )
     chat_user.bans.add(ban)  # 🔹 Asignamos el baneo al usuario en su lista de bans
     
     
     print(f"🔍 BAN CREADO: {ban}")
     print(f"🔍 Usuario {chat_user.user.username} tiene bans: {list(chat_user.bans.all())}")

     # 📌 Buscar el mensaje más reciente (el de baneo)
     message = ChatMessage.objects.filter(chat_room=self.chat_room, is_system=True).order_by('-timestamp').first()
    
     self.assertIsNotNone(message, "No se encontró el mensaje de baneo en la base de datos.")
     self.assertEqual(message.content, f"🚫 {chat_user.user.username} ha sido baneado del chat.")



    def test_notify_user_unbanned(self):
     """ ✅ Verifica que se genera un mensaje cuando un usuario es desbaneado """
     chat_user = ChatUser.objects.create(user=self.other_user, chat_room=self.chat_room, role="viewer")
     cohost_user = ChatUser.objects.create(user=self.user, chat_room=self.chat_room, role="cohost")

     # ✅ Crear y agregar el baneo correctamente
     ban = ChatBan.objects.create(
        issued_by=cohost_user,
        reason="Spam",
        duration=timedelta(days=1),
        expires_at=now() + timedelta(days=1),
        is_active=True
     )
     
     chat_user.bans.add(ban)  # 🔹 Asignamos el baneo al usuario en su lista de bans

     # 📌 Verificar si el baneo realmente se asignó antes de eliminarlo
     print(f"🔍 BAN CREADO: {ban}")
     print(f"🔍 Usuario {chat_user.user.username} tiene bans antes de desbanear: {list(chat_user.bans.all())}")

     # 🔹 Desbanear al usuario correctamente
     chat_user.bans.remove(ban)

     # 📌 Verificar si el baneo fue eliminado
     print(f"🔍 Usuario {chat_user.user.username} tiene bans después de desbanear: {list(chat_user.bans.all())}")

     # 📌 Buscar el mensaje más reciente (el de desbaneo)
     message = ChatMessage.objects.filter(chat_room=self.chat_room, is_system=True).order_by('-timestamp').first()
    
     self.assertIsNotNone(message, "No se encontró el mensaje de desbaneo en la base de datos.")
     self.assertEqual(message.content, f"✅ {chat_user.user.username} ha sido desbaneado y puede volver al chat.")