import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")
django.setup()  

from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from channels.layers import get_channel_layer


from apps.streams.routing import websocket_urlpatterns as stream_websocket_urlpatterns
from apps.chat.routing import websocket_urlpatterns as chat_websocket_urlpatterns
from apps.users.middleware import TokenAuthMiddleware


websocket_urlpatterns = stream_websocket_urlpatterns + chat_websocket_urlpatterns


channel_layer = get_channel_layer()
if not channel_layer:
    print("❌ ERROR: No se pudo obtener `channel_layer`. Verifica la configuración de Redis en `settings.py`.")
else:
    print("✅ `channel_layer` cargado correctamente.")


if not websocket_urlpatterns:
    print("❌ ERROR: `websocket_urlpatterns` está vacío. Verifica `apps/streams/routing.py` y `apps/chat/routing.py`.")
else:
    print("✅ `websocket_urlpatterns` contiene:", websocket_urlpatterns)

# 🔹 Configuración de la aplicación ASGI
application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": TokenAuthMiddleware(
        URLRouter(websocket_urlpatterns)
    ),
})
