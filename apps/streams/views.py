from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.shortcuts import get_object_or_404
from apps.streams.models import Stream, Participant, StreamConfig, StreamStats
from apps.streams.serializers import StreamSerializer, StreamConfigSerializer
from apps.streams.permissions import IsStreamHost, CanManageStream, CanJoinStream
import uuid
from django.utils import timezone
from channels.layers import get_channel_layer
import redis.asyncio as redis
from asgiref.sync import async_to_sync

# ------------------------------ #
#        STREAM VIEWSET          #
# ------------------------------ #
class StreamViewSet(viewsets.ModelViewSet):
    
    queryset = Stream.objects.all()
    serializer_class = StreamSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        
        serializer.save(host=self.request.user, session_id=str(uuid.uuid4()))

    def get_queryset(self):
        return Stream.objects.all()


# ------------------------------ #
#     UNIRSE A UN STREAM         #
# ------------------------------ #
class JoinWebRTCStreamView(APIView):
    
    permission_classes = [IsAuthenticated, CanJoinStream]

    def post(self, request, stream_id):
        stream = get_object_or_404(Stream, id=stream_id)

        if not stream.is_live():
            return Response({"error": "El stream no está activo."}, status=status.HTTP_400_BAD_REQUEST)

        participant = Participant.objects.get_or_create_participant(stream, request.user)
        stats, _ = StreamStats.objects.get_or_create(stream=stream)
        stats.increment_participants()

        return Response({"message": "Te has unido al stream.", "session_id": stream.session_id}, status=status.HTTP_200_OK)


# ------------------------------ #
#      SALIR DE UN STREAM        #
# ------------------------------ #
class LeaveWebRTCStreamView(APIView):
    permission_classes = [IsAuthenticated, CanJoinStream]
    def post(self, request, stream_id):
        stream = get_object_or_404(Stream, id=stream_id)

        
        participant = Participant.objects.filter(stream=stream, user=request.user).first()
        if not participant:
            return Response({"error": "No estás en este stream."}, status=status.HTTP_400_BAD_REQUEST)

        
        participant.delete()

        return Response({"message": "Has salido del stream."}, status=status.HTTP_200_OK)


# ------------------------------ #
#        CONFIGURAR STREAM       #
# ------------------------------ #
class StreamConfigUpdateView(APIView):
    
    permission_classes = [IsAuthenticated, CanManageStream]

    def patch(self, request, stream_id):
        stream = get_object_or_404(Stream, id=stream_id)
        self.check_object_permissions(request, stream)

        config = StreamConfig.objects.update_stream_config(stream, request.data)
        serializer = StreamConfigSerializer(config)

        return Response(serializer.data, status=status.HTTP_200_OK)


# ------------------------------ #
#       FINALIZAR STREAM         #
# ------------------------------ #
from django.http import JsonResponse

class EndStreamView(APIView):
    
    permission_classes = [IsAuthenticated, IsStreamHost]

    def post(self, request, stream_id):

        try:
            stream = get_object_or_404(Stream, id=stream_id)
            self.check_object_permissions(request, stream)

            if not stream.is_live():
                return JsonResponse({"error": "El stream no está activo."}, status=400)

            stream.end_stream()

            return JsonResponse({"message": "Stream finalizado."}, status=200)

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
    

# ------------------------------ #
#     INICIAR STREAM WEBRTC      #
# ------------------------------ #
class StartWebRTCStreamView(APIView):
    permission_classes = [IsAuthenticated, IsStreamHost]

    def post(self, request, stream_id):
        stream = get_object_or_404(Stream, id=stream_id)
        self.check_object_permissions(request, stream)

        if stream.is_live():
            return Response({"error": "El stream ya está en vivo."}, status=status.HTTP_400_BAD_REQUEST)

        
        stream.start_stream()
        stream.save()  
        stream.refresh_from_db()

        
        redis_client = redis.Redis(host="localhost", port=6379, decode_responses=True)
        existing_keys = redis_client.keys("signaling_channel:*")

        channel_name = async_to_sync(redis_client.get)(f"signaling_channel:{stream.id}")
        redis_client.close()

        if not channel_name:
            return Response({"error": "No se encontró el WebSocket de señalización."}, status=500)

        channel_layer = get_channel_layer()

        try:
            async_to_sync(channel_layer.send)(
                channel_name,  
                {
                    "type": "direct_webrtc_signal", 
                    "message": {"type": "stream_started", "stream_id": str(stream.id)}
                }
            )
        except Exception as e:
            return Response({"error": str(e)}, status=500)

        return Response({"message": "Stream WebRTC iniciado.", "session_id": stream.session_id}, status=status.HTTP_200_OK)


# ------------------------------ #
#      OBTENER PEER ID           #
# ------------------------------ #
class GetPeerIDView(APIView):
    
    permission_classes = [IsAuthenticated, CanJoinStream]

    def get(self, request, stream_id):
        stream = get_object_or_404(Stream, id=stream_id)
        self.check_object_permissions(request, stream)

        participant = Participant.objects.filter(stream=stream, user=request.user).first()

        if not participant:
            return Response({"error": "No estás participando en este stream."}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"peer_id": participant.peer_id}, status=status.HTTP_200_OK)
    

class GetSessionIDView(APIView):
    
    permission_classes = [IsAuthenticated, CanJoinStream]

    def get(self, request, stream_id):
        stream = get_object_or_404(Stream, id=stream_id)
        self.check_object_permissions(request, stream)

        if not stream.session_id:
            return Response({"error": "Este stream no tiene una sesión WebRTC activa."}, status=400)

        return Response({"session_id": stream.session_id}, status=200)
    
class GetLiveStreamsView(APIView):
    
    permission_classes = [AllowAny] 
    def get(self, request):
        live_streams = Stream.objects.filter(status="live")
        return Response([{
            "id": str(stream.id),
            "host": stream.host.id,
            "status": stream.status
        } for stream in live_streams], status=200)
    

class GetStreamParticipantsView(APIView):
    
    def get(self, request, stream_id):
        stream = get_object_or_404(Stream, id=stream_id)

        participants = Participant.objects.filter(stream=stream, is_active=True)

        return Response([
            {
                "id": str(p.user.id),
                "username": p.user.username
            } for p in participants
        ], status=status.HTTP_200_OK)