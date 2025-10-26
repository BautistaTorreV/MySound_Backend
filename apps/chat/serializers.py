from django.utils import timezone
from django.forms import ValidationError
from rest_framework import serializers
from apps.chat.models import ChatRoom, ChatUser, ChatMessage, ChatBan
from rest_framework.exceptions import PermissionDenied

# ----------------------------------- #
#          CHAT USER SERIALIZER       #
# ----------------------------------- #
class ChatUserSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source="user.username", read_only=True)  
    role = serializers.ChoiceField(choices=ChatUser.ROLE_CHOICES, default="viewer")

    class Meta:
        model = ChatUser
        fields = ["id", "chat_room", "user", "role", "bans"]
        read_only_fields = ["id", "chat_room", "user"]

    def validate(self, data):
        
        if self.instance and self.instance.bans.filter(is_active=True).exists():
            raise serializers.ValidationError("No puedes unirte al chat, estás baneado.")
        return data


# ----------------------------------- #
#         CHAT MESSAGE SERIALIZER     #
# ----------------------------------- #
class ChatMessageSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source="user.user.username", read_only=True)  
    timestamp = serializers.DateTimeField(read_only=True)

    class Meta:
        model = ChatMessage
        fields = ["id", "chat_room", "user", "content", "timestamp"]

    def validate(self, data):
        
        user = self.context["request"].user
        chat_user = ChatUser.objects.filter(user=user, chat_room=data["chat_room"]).first()

        if chat_user and chat_user.bans.filter(is_active=True).exists():
            raise PermissionDenied("No puedes enviar mensajes, estás baneado.")  
        return data


# ----------------------------------- #
#         CHAT BAN SERIALIZER         #
# ----------------------------------- #
class ChatBanSerializer(serializers.ModelSerializer):
    issued_by = serializers.CharField(source="issued_by.user.username", read_only=True)  

    class Meta:
        model = ChatBan
        fields = ["id", "issued_by", "reason", "duration", "created_at", "expires_at", "is_active"]
        read_only_fields = ["id", "issued_by", "created_at", "expires_at"]

    def create(self, validated_data):
        """ Crea un baneo y asigna la fecha de expiración automáticamente. """
        if "issued_by" not in validated_data:
            raise ValidationError("Debe especificarse quién emite el baneo.")
        
        validated_data["expires_at"] = timezone.now() + validated_data["duration"]
        return ChatBan.objects.create(**validated_data)
# ----------------------------------- #
#        CHAT ROOM SERIALIZER         #
# ----------------------------------- #
class ChatRoomSerializer(serializers.ModelSerializer):
    stream = serializers.StringRelatedField()  
    users = ChatUserSerializer(many=True, read_only=True)
    messages = ChatMessageSerializer(many=True, read_only=True)

    class Meta:
        model = ChatRoom
        fields = ["id", "stream", "created_at", "users", "messages"]
        read_only_fields = ["id", "created_at"]