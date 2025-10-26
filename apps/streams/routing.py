from django.urls import re_path

def get_websocket_routes():
    from apps.streams.consumers import WebRTCSignalingConsumer, WebRTCAudioConsumer
    return [
        re_path(r"ws/webrtc/(?P<stream_id>[0-9a-f-]+)/$", WebRTCSignalingConsumer.as_asgi()),
        re_path(r"ws/webrtc/audio/(?P<stream_id>[0-9a-f-]+)/$", WebRTCAudioConsumer.as_asgi()),
    ]

websocket_urlpatterns = get_websocket_routes()