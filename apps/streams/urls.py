from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.streams.views import (
    GetLiveStreamsView,
    StreamViewSet,
    StreamConfigUpdateView,
    EndStreamView,
    JoinWebRTCStreamView,
    LeaveWebRTCStreamView,
    StartWebRTCStreamView,
    GetSessionIDView,
    GetPeerIDView,
    GetStreamParticipantsView,
)


router = DefaultRouter()
router.register(r"streams", StreamViewSet, basename="stream")

urlpatterns = [
    path("", include(router.urls)),  

    # ✅ Rutas existentes (modificadas para WebRTC)
    path("<uuid:stream_id>/config/", StreamConfigUpdateView.as_view(), name="update-stream-config"),
    path("<uuid:stream_id>/webrtc/end/", EndStreamView.as_view(), name="end-stream"),
    path("<uuid:stream_id>/join/", JoinWebRTCStreamView.as_view(), name="join-stream"),
    path("<uuid:stream_id>/leave/", LeaveWebRTCStreamView.as_view(), name="leave-stream"),
    path("<uuid:stream_id>/participants/", GetStreamParticipantsView.as_view(), name="get-stream-participants"),
    # ✅ NUEVAS RUTAS PARA WEBRTC
    path("<uuid:stream_id>/webrtc/start/", StartWebRTCStreamView.as_view(), name="start-webrtc-stream"),
    path("<uuid:stream_id>/webrtc/session/", GetSessionIDView.as_view(), name="get-webrtc-session"),
    path("<uuid:stream_id>/webrtc/peer/", GetPeerIDView.as_view(), name="get-webrtc-peer"),
    path("live/", GetLiveStreamsView.as_view(), name="get_live_streams"),
]
