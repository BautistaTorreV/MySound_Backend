from rest_framework.permissions import BasePermission
from apps.streams.models import Stream, Participant, StreamConfig

# ---------------------------------- #
# 🚀 PERMISO: ES EL HOST DEL STREAM #
# ---------------------------------- #
class IsStreamHost(BasePermission):
    
    def has_object_permission(self, request, view, obj: Stream):
        return request.user == obj.host


# ---------------------------------- #
# 🚀 PERMISO: ES CO-HOST DEL STREAM #
# ---------------------------------- #
class IsCoHost(BasePermission):
    
    def has_permission(self, request, view):
        stream_id = view.kwargs.get("stream_id")
        if not stream_id:
            return False

        try:
            stream = Stream.objects.get(id=stream_id)
            participant = Participant.objects.filter(stream=stream, user=request.user).first()
            return participant and participant.role in ["co-host", "host"]
        except Stream.DoesNotExist:
            return False


# ---------------------------------- #
# 🚀 PERMISO: PUEDE ADMINISTRAR STREAM #
# ---------------------------------- #
class CanManageStream(BasePermission):
    
    def has_permission(self, request, view):
        stream_id = view.kwargs.get("stream_id")
        if not stream_id:
            return False  

        try:
            stream = Stream.objects.get(id=stream_id)

            
            if request.user == stream.host:
                return True

           
            participant = Participant.objects.filter(stream=stream, user=request.user).first()
            return participant and participant.role in ["co-host", "host"]
        except Stream.DoesNotExist:
            return False  
# ---------------------------------- #
# 🚀 PERMISO: PUEDE UNIRSE AL STREAM #
# ---------------------------------- #
class CanJoinStream(BasePermission):
    
    def has_permission(self, request, view):
        stream_id = view.kwargs.get("stream_id")
        if not stream_id:
            return False

        try:
            stream = Stream.objects.get(id=stream_id)
            config = StreamConfig.objects.filter(stream=stream).first()
            if config and config.privacy == "public":
                return True
            return Participant.objects.filter(stream=stream, user=request.user, is_active=True).exists()
        except Stream.DoesNotExist:
            return False


# ---------------------------------- #
# 🚀 PERMISO: PUEDE TRANSMITIR AUDIO/VIDEO #
# ---------------------------------- #
class CanStreamMedia(BasePermission):
    
    def has_permission(self, request, view):
        stream_id = view.kwargs.get("stream_id")
        if not stream_id:
            return False

        try:
            stream = Stream.objects.get(id=stream_id)

            
            if request.user == stream.host:
                return True

            participant = Participant.objects.filter(stream=stream, user=request.user).first()
            return participant and participant.role in ["co-host", "host"]
        except Stream.DoesNotExist:
            return False

# ---------------------------------- #
# 🚀 PERMISO: PUEDE USAR DATA CHANNELS #
# ---------------------------------- #
class CanUseDataChannels(BasePermission):
    
    def has_permission(self, request, view):
        stream_id = view.kwargs.get("stream_id")
        if not stream_id:
            return False

        try:
            stream = Stream.objects.get(id=stream_id)
            participant = Participant.objects.filter(stream=stream, user=request.user).first()
            return participant and participant.is_active
        except Stream.DoesNotExist:
            return False