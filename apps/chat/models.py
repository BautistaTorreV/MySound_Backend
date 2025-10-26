from django.db import models
from django.forms import ValidationError
from django.utils import timezone
import uuid
from apps.users.models import User
from apps.streams.models import Stream

# ----------------------------------- #
#            CHAT ROOM                #
# ----------------------------------- #
class ChatRoom(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stream = models.OneToOneField(Stream, on_delete=models.CASCADE, related_name="chat_room")
    created_at = models.DateTimeField(auto_now_add=True)

    def get_messages(self):
        
        return self.messages.all().order_by("timestamp")

    def close_room(self):
        
        self.messages.all().delete()

    def __str__(self):
        return f"Chat for Stream {self.stream.title}"


# ----------------------------------- #
#            CHAT USER                #
# ----------------------------------- #
class ChatUser(models.Model):
    ROLE_CHOICES = [
        ("viewer", "Viewer"),
        ("cohost", "Co-Host"),
        ("host", "Host"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    chat_room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name="users")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="chat_users")
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="viewer")
    bans = models.ManyToManyField("ChatBan", blank=True, related_name="banned_users")
    class Meta:
        unique_together = ('chat_room', 'user')

    @property
    def is_moderator(self):
        
        return self.role == "cohost"

    def join_chat(self):
        
        if self.bans.filter(is_active=True).exists():
            raise ValueError("Usuario baneado, no puede unirse al chat.")
        return True

    def leave_chat(self):
        
        self.delete()

    def promote_to_moderator(self):
        
        if self.role == "viewer":
            self.role = "moderator"
            self.save()

    def ban_user(self, target_user, reason, duration):
     
     if self.role not in ["cohost", "host"]:
        raise PermissionError("No tienes permiso para banear usuarios.")

     # Verifica si el usuario ya está baneado
     if ChatBan.objects.filter(banned_users=target_user, is_active=True).exists():
        raise ValueError("El usuario ya está baneado.")

     # Crea el baneo
     ban = ChatBan.objects.create(
        issued_by=self,
        reason=reason,
        duration=duration,
        expires_at=timezone.now() + duration,
        is_active=True
     )
    
     # Asigna el baneo al usuario objetivo
     target_user.bans.add(ban)

    def unban_user(self, target_user):
     
     if self.role not in ["cohost", "host"]:
        raise PermissionError("No tienes permiso para desbanear usuarios.")

     # Verifica si el usuario está realmente baneado
     if not ChatBan.objects.filter(banned_users=target_user, is_active=True).exists():
        raise ValueError("El usuario no está baneado o ya ha sido desbaneado.")

     # Revoca el baneo
     ChatBan.objects.filter(banned_users=target_user, is_active=True).update(is_active=False, expires_at=timezone.now())
    def __str__(self):
        return f"{self.user.username} in {self.chat_room}"


# ----------------------------------- #
#          CHAT MESSAGE               #
# ----------------------------------- #
class ChatMessage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    chat_room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name="messages")
    user = models.ForeignKey(ChatUser, on_delete=models.CASCADE, related_name="messages", null=True, blank=True)
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_system = models.BooleanField(default=False)
    def save(self, *args, **kwargs):
        
        if self.user and self.user.bans.filter(is_active=True).exists():
            raise ValueError("Usuario baneado no puede enviar mensajes.")
        super().save(*args, **kwargs)

    def send_message(self):
        
        if ChatBan.objects.filter(banned_users=self.user, is_active=True).exists():
             raise ValueError("Usuario baneado no puede enviar mensajes.")
    def delete_message(self):
        
        self.delete()

    def __str__(self):
        return f"Message from {self.user.user.username} in {self.chat_room.id}"


# ----------------------------------- #
#           CHAT BAN                  #
# ----------------------------------- #
class ChatBan(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    issued_by = models.ForeignKey(ChatUser, on_delete=models.CASCADE, related_name="bans_issued", null=True)
    reason = models.TextField()
    duration = models.DurationField()
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        
        if self.expires_at and self.expires_at < timezone.now():
            self.is_active = False  
        super().save(*args, **kwargs)

    def clean(self):
        
        if self.issued_by.role != "cohost":
          raise ValidationError("Solo los co-hosts pueden banear usuarios.")
    def __str__(self):
        return f"Ban issued by {self.issued_by.user.username} until {self.expires_at}"
    