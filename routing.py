from django.urls import re_path
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from apps.streams.consumers import StreamConsumer
from apps.chat.consumers import ChatConsumer  # ✅ Importar el consumidor del chat
from apps.streams.routing import websocket_urlpatterns

application = ProtocolTypeRouter({
    "websocket": AuthMiddlewareStack(  # ✅ Asegurar autenticación
        URLRouter([
            re_path(r"ws/stream/(?P<stream_id>\w+)/$", StreamConsumer.as_asgi()),
            re_path(r"ws/chat/(?P<room_id>\w+)/$", ChatConsumer.as_asgi()),  # ✅ Agregar ChatConsumer
            *websocket_urlpatterns,  # Agrega las rutas de streams (incluye audio)
        ])
    ),
})