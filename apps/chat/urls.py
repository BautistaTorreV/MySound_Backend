from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.chat.views import (
    ChatRoomViewSet,
    ChatUserViewSet,
    ChatMessageViewSet,
    ChatBanViewSet,
)


router = DefaultRouter()
router.register(r"rooms", ChatRoomViewSet, basename="chat-room")
router.register(r"users", ChatUserViewSet, basename="chat-user")
router.register(r"messages", ChatMessageViewSet, basename="chat-message")
router.register(r"bans", ChatBanViewSet, basename="chat-ban")

urlpatterns = [
    path("", include(router.urls)),  
]