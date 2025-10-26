from rest_framework import viewsets, permissions, status
from rest_framework.exceptions import PermissionDenied, NotFound
from rest_framework.response import Response
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from django.core.exceptions import ObjectDoesNotExist
from apps.chat.models import ChatRoom, ChatMessage, ChatUser, ChatBan
from apps.chat.serializers import ChatRoomSerializer, ChatMessageSerializer, ChatUserSerializer, ChatBanSerializer
from django.utils.timezone import now
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

class ChatRoomViewSet(viewsets.ModelViewSet):
    
    queryset = ChatRoom.objects.all()
    serializer_class = ChatRoomSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        
        return ChatRoom.objects.filter(stream__host=self.request.user)

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        
        chat_room = self.get_object()
        chat_room.close_room()
        return Response({"message": "Chat cerrado correctamente."})
    
    @action(detail=True, methods=["get"], url_path="messages")
    def get_messages(self, request, pk=None):
        
        chat_room = self.get_object()

        
        if not chat_room.stream.config.allow_chat:
            raise PermissionDenied("El chat está deshabilitado para este stream.")

        messages = chat_room.messages.order_by("timestamp")
        return Response(ChatMessageSerializer(messages, many=True).data, status=status.HTTP_200_OK)


class ChatUserViewSet(viewsets.ModelViewSet):
    
    queryset = ChatUser.objects.all()
    serializer_class = ChatUserSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=True, methods=["post"], url_path="promote")
    def promote_to_cohost(self, request, pk=None):
        
        chat_user = self.get_object()
    
        if chat_user.user == request.user:
            return Response({"error": "No puedes promoverte a ti mismo a co-host."}, status=status.HTTP_403_FORBIDDEN)

        if chat_user.chat_room.stream.host_id != request.user.id:
         return Response({"error": "No tienes permisos para hacer esto."}, status=status.HTTP_403_FORBIDDEN)
        if chat_user.role == "cohost":
            return Response({"error": "Este usuario ya es co-host."}, status=status.HTTP_400_BAD_REQUEST)

        if chat_user.bans.filter(is_active=True).exists():
            return Response({"error": "No puedes promover a un usuario que está baneado."}, status=status.HTTP_403_FORBIDDEN)

        chat_user.role = "cohost"
        chat_user.save()
    
        return Response({"message": f"{chat_user.user.username} ahora es co-host."})

class ChatMessageViewSet(viewsets.ModelViewSet):
    
    queryset = ChatMessage.objects.all()
    serializer_class = ChatMessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    
    
    def perform_create(self, serializer):
     
     chat_room = serializer.validated_data.get("chat_room")

     
     if not chat_room.stream.config.allow_chat:
        raise PermissionDenied("El chat está deshabilitado para este stream.")

    
     chat_user = ChatUser.objects.filter(user=self.request.user, chat_room=chat_room).first()
     if not chat_user:
        raise PermissionDenied("No puedes enviar mensajes en esta sala de chat.")

     
     if chat_user.bans.filter(is_active=True).exists():
        raise PermissionDenied("No puedes enviar mensajes, estás baneado.")

     serializer.save(user=chat_user)

    @action(detail=True, methods=["delete"], url_path="delete")
    def delete(self, request, pk=None):
        
        try:
            message = self.get_object()
            chat_room = message.chat_room
        except ObjectDoesNotExist:
            return Response({"error": "El mensaje no existe."}, status=status.HTTP_404_NOT_FOUND)

        
        try:
            chat_user = ChatUser.objects.get(user=request.user, chat_room=chat_room)
        except ChatUser.DoesNotExist:
            return Response({"error": "No perteneces a esta sala de chat."}, status=status.HTTP_403_FORBIDDEN)
        except ChatUser.MultipleObjectsReturned:
            return Response({"error": "Error interno: múltiples registros de usuario en la sala."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        is_author = message.user.user == request.user
        is_cohost_or_host = chat_user.role in ["cohost", "host"]

        if not is_author and not is_cohost_or_host:
            return Response({"error": "No tienes permiso para eliminar este mensaje."}, status=status.HTTP_403_FORBIDDEN)

        
        message_id = str(message.id)  
        message.delete()

        
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f"chat_{chat_room.id}",
            {
                "type": "chat.message_deleted",
                "message_id": message_id,  
            }
        )

        return Response({"message": "Mensaje eliminado correctamente."}, status=status.HTTP_200_OK)
    
class ChatBanViewSet(viewsets.ModelViewSet):
    
    queryset = ChatBan.objects.all()
    serializer_class = ChatBanSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        
        return ChatBan.objects.filter(issued_by__user=self.request.user)
    @action(detail=True, methods=["post"], url_path="unban")
    def unban(self, request, pk=None):
        
        chat_ban = get_object_or_404(ChatBan, id=pk)

        
        chat_room = chat_ban.issued_by.chat_room
        chat_user = ChatUser.objects.filter(user=request.user, chat_room=chat_room).first()

        if not chat_user:
            return Response({"error": "No perteneces a esta sala de chat."}, status=status.HTTP_403_FORBIDDEN)

        
        if chat_room.stream.host_id != request.user.id and chat_user.role != "cohost":
            return Response({"error": "No tienes permisos para desbanear a este usuario."}, status=status.HTTP_403_FORBIDDEN)

        
        if not chat_ban.is_active:
            return Response({"error": "Este usuario ya ha sido desbaneado."}, status=status.HTTP_400_BAD_REQUEST)

        
        chat_ban.is_active = False
        chat_ban.expires_at = now()  
        chat_ban.save()

        return Response({"message": f"El usuario ha sido desbaneado de {chat_room}."}, status=status.HTTP_200_OK)