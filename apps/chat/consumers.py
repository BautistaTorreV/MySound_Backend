import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async, async_to_sync
from django.utils.timezone import now
from apps.chat.models import ChatRoom, ChatUser, ChatMessage, ChatBan

class ChatConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        
        self.room_id = self.scope["url_route"]["kwargs"]["room_id"]
        self.room_group_name = f"chat_{self.room_id}"
        self.user = self.scope["user"]

        if self.user.is_anonymous:
            await self.close()
            return

        self.chat_room = await sync_to_async(ChatRoom.objects.filter, thread_sensitive=True)(id=self.room_id)
        self.chat_room = await sync_to_async(lambda: self.chat_room.first(), thread_sensitive=True)()

        if not self.chat_room:
            await self.close()
            return

        allow_chat = await sync_to_async(lambda: self.chat_room.stream.config.allow_chat, thread_sensitive=True)()
        if not allow_chat:
            await self.close()
            return

        existing_chat_user = await sync_to_async(ChatUser.objects.filter, thread_sensitive=True)(
            chat_room=self.chat_room, user=self.user
        )
        existing_chat_user = await sync_to_async(lambda: existing_chat_user.first(), thread_sensitive=True)()

        if not existing_chat_user:
            self.chat_user = await sync_to_async(ChatUser.objects.create, thread_sensitive=True)(
                chat_room=self.chat_room, user=self.user, role="viewer"
            )
        else:
            self.chat_user = existing_chat_user

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        
        if not self.user.is_anonymous:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "chat.user_left",
                    "user": self.user.username,
                }
            )

        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
     
     if self.user.is_anonymous:
        return

     try:
        data = json.loads(text_data)
        message_content = data.get("message", "").strip()

        if not message_content:
            return await self.send_error("El mensaje no puede estar vacío.")

        if await self.is_user_banned():
            return await self.send_error("Estás baneado del chat.")

        chat_message = await self.save_message(message_content)
        if not chat_message:
            return await self.send_error("No se pudo guardar el mensaje.")

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat.message",
                "user": self.user.username,
                "message": chat_message.content,
                "timestamp": chat_message.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

     except json.JSONDecodeError:
        return await self.send_error("Formato de mensaje inválido.")

    async def send_error(self, message):
        
        await self.send(text_data=json.dumps({"error": message}))

    @sync_to_async
    def is_user_banned(self):
        
        chat_user = ChatUser.objects.filter(chat_room_id=self.room_id, user=self.user).first()
        return chat_user.bans.filter(is_active=True).exists() if chat_user else False

    @sync_to_async
    def save_message(self, message_content):
     
     try:
        
        if not self.chat_room:
            return None

        chat_user, created = ChatUser.objects.get_or_create(chat_room=self.chat_room, user=self.user)

        if not chat_user:
            return None

        chat_message = ChatMessage.objects.create(
            chat_room=self.chat_room,
            user=chat_user,  
            content=message_content
        )

        return chat_message

     except Exception as e:
        return None

    async def chat_user_join(self, event):
        
        if await self.is_user_banned():
            return

        await self.send(text_data=json.dumps({
            "type": "chat.user_join",
            "user": event["user"]
        }))

    async def chat_message(self, event):
        
        if await self.is_user_banned():
            return

        await self.send(text_data=json.dumps(event))

    async def chat_user_left(self, event):
        
        if await self.is_user_banned():
            return

        await self.send(text_data=json.dumps(event))

    async def delete_message(self, event):
     
     message_id = event["message_id"]

     await self.send(text_data=json.dumps({
        "type": "chat.message_deleted",
        "message_id": message_id,
     }))

    async def chat_message_deleted(self, event):
        
        await self.send(text_data=json.dumps({
            "type": "chat.message_deleted",
            "message_id": event["message_id"]
        }))

    async def chat_force_disconnect(self, event):
     
     if self.user.username == event["user"]:
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

