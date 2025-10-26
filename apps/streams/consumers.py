import json
import asyncio
from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.layers import get_channel_layer
import redis.asyncio as redis
from apps.streams.models import Stream


# ----------------------------------- #
#    📡 WebRTC Señalización Consumer  #
# ----------------------------------- #
class WebRTCSignalingConsumer(AsyncWebsocketConsumer):
    
    async def connect(self):
        self.stream_id = self.scope["url_route"]["kwargs"]["stream_id"]
        self.signaling_group_name = f"signaling_{self.stream_id}"
        self.user = self.scope["user"]

        self.stream = await sync_to_async(Stream.objects.filter, thread_sensitive=True)(id=self.stream_id)
        self.stream = await sync_to_async(lambda: self.stream.first(), thread_sensitive=True)()

        if not self.stream:
            await self.close()
            return

        if self.stream.status == "offline":
            if self.stream.host_id != self.user.id:
                await self.close()
                return

        await self.channel_layer.group_add(self.signaling_group_name, self.channel_name)
        await self.accept()

        redis_client = redis.Redis(host="localhost", port=6379, decode_responses=True)
        try:
            await redis_client.set(f"signaling_channel:{self.stream_id}", self.channel_name)
        except Exception as e:
            pass
        finally:
            await redis_client.aclose()

        await self.auto_connect_chat()

    async def auto_connect_chat(self):
        from apps.chat.models import ChatRoom
        from asgiref.sync import sync_to_async

        chat_room = await sync_to_async(ChatRoom.objects.filter, thread_sensitive=True)(stream_id=self.stream_id)
        chat_room = await sync_to_async(lambda: chat_room.first(), thread_sensitive=True)()

        if chat_room:
           allow_chat = await sync_to_async(lambda: chat_room.stream.config.allow_chat, thread_sensitive=True)()
           if allow_chat:
            await self.channel_layer.group_add(f"chat_{chat_room.id}", self.channel_name)

            await self.send(text_data=json.dumps({
                "type": "chat_auto_connected",
                "chat_room_id": str(chat_room.id),
            }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.signaling_group_name, self.channel_name)

        chat_group_name = f"chat_{self.stream_id}"
        await self.channel_layer.group_send(
            chat_group_name,
            {
                "type": "chat.force_disconnect",
                "user": self.user.username,
            }
        )

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            message_type = data.get("type")

            if message_type in ["offer", "answer", "candidate"]:
                await self.channel_layer.group_send(
                    self.signaling_group_name,
                    {
                        "type": "webrtc_signal",
                        "message": data
                    }
                )
        except json.JSONDecodeError:
            pass

    async def direct_webrtc_signal(self, event):
        await self.send(text_data=json.dumps(event["message"]))

    async def stream_started(self, event):
        await self.send(text_data=json.dumps({
            "type": "stream_started",
            "stream_id": self.stream_id
        }))

    async def chat_message(self, event):
        pass

    async def webrtc_stream_update(self, event):
        await self.send(text_data=json.dumps({
            "type": event["action"],  
            "stream_id": event["stream_id"],
            "status": event["status"]
        }))

    async def chat_user_left(self, event):
        pass

    async def webrtc_signal(self, event):
        await self.send(text_data=json.dumps(event["message"]))


# ----------------------------------- #
#    🔊 WebRTC Audio Consumer         #
# ----------------------------------- #
class WebRTCAudioConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.stream_id = self.scope["url_route"]["kwargs"]["stream_id"]
        self.audio_group_name = f"audio_{self.stream_id}"
        self.user = self.scope["user"]

        from apps.streams.models import Stream
        stream = await sync_to_async(Stream.objects.filter, thread_sensitive=True)(id=self.stream_id)
        stream = await sync_to_async(lambda: stream.first(), thread_sensitive=True)()
        if not stream:
            await self.close()
            return

        if not self.user or not self.user.is_authenticated:
            await self.close()
            return

        await self.channel_layer.group_add(self.audio_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.audio_group_name, self.channel_name)

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            if data.get("type") == "audio_stream":
                await self.channel_layer.group_send(
                    self.audio_group_name,
                    {
                        "type": "audio_chunk",
                        "chunk": data.get("chunk"),
                        "username": data.get("username", self.user.username),
                    }
                )
        except Exception as e:
            pass

    async def audio_chunk(self, event):
        await self.send(text_data=json.dumps({
            "type": "audio_chunk",
            "chunk": event["chunk"],
            "username": event["username"],
        }))

    async def audio_broadcast(self, event):
        await self.send(text_data=json.dumps({
            "type": "audio_chunk",
            "chunk": event.get("chunk"),
            "username": event.get("username", "")
        }))



