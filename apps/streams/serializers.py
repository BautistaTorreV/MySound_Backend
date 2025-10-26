from rest_framework import serializers
from .models import Stream, StreamStats, StreamConfig, StreamRecording, Participant



# -------------------------------------- #
# 🚀 SERIALIZADOR PARA STATS (WebRTC)   #
# -------------------------------------- #
class StreamStatsSerializer(serializers.ModelSerializer):
    class Meta:
        model = StreamStats
        fields = [
            "id", "stream", "current_participants", "peak_participants", "total_participants",
            "bitrate", "packet_loss", "latency", "updated_at"
        ]
        read_only_fields = ["id", "current_participants", "peak_participants", "total_participants", "updated_at"]

    def update(self, instance, validated_data):
        for field in self.Meta.read_only_fields:
            validated_data.pop(field, None)  
        return super().update(instance, validated_data)


# -------------------------------------- #
# 🚀 SERIALIZADOR PARA CONFIG (WebRTC)  #
# -------------------------------------- #
class StreamConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = StreamConfig
        fields = [
            "id", "stream", "privacy", "allow_recording", "max_duration",
            "video_codec", "audio_codec", "max_resolution"
        ]

    def update(self, instance, validated_data):
        instance.update_config(validated_data)
        return instance


# -------------------------------------- #
# 🚀 SERIALIZADOR PARA GRABACIONES      #
# -------------------------------------- #
class StreamRecordingSerializer(serializers.ModelSerializer):
    recording_type = serializers.ChoiceField(choices=StreamRecording.RECORDING_TYPE_CHOICES, default="cloud")  

    class Meta:
        model = StreamRecording
        fields = [
            "id", "stream", "storage_path", "format", "duration",
            "recording_type", "is_processing", "created_at"
        ]
        read_only_fields = ["id", "created_at"]

    def update(self, instance, validated_data):
        for field in self.Meta.read_only_fields:
            validated_data.pop(field, None)  
        return super().update(instance, validated_data)


# -------------------------------------- #
# 🚀 SERIALIZADOR PARA PARTICIPANTES    #
# -------------------------------------- #
class ParticipantSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    peer_id = serializers.CharField(read_only=True)  
    role = serializers.ChoiceField(choices=Participant.ROLE_CHOICES, default="viewer")

    class Meta:
        model = Participant
        fields = ["id", "stream", "user", "peer_id", "role", "joined_at", "is_active"]
        read_only_fields = ["id", "stream", "user", "peer_id", "joined_at"]

    def get_user(self, obj):
        return obj.user.username
    

# -------------------------------------- #
# 🚀 SERIALIZADOR PARA STREAM (WebRTC)  #
# -------------------------------------- #
class StreamSerializer(serializers.ModelSerializer):
    host = serializers.SerializerMethodField()
    session_id = serializers.CharField(read_only=True)  
    is_webrtc = serializers.BooleanField(default=False)  
    status = serializers.ChoiceField(choices=Stream.STATUS_CHOICES, default="scheduled")
    stats = StreamStatsSerializer(read_only=True)  
    config = StreamConfigSerializer(read_only=True)  

    class Meta:
        model = Stream
        fields = [
            "id", "host", "title", "description", "session_id", "is_webrtc",
            "status", "started_at", "ended_at", "stats", "config"
        ]
        read_only_fields = ["id", "host", "session_id", "started_at", "ended_at"]

    def get_host(self, obj):
        return obj.host.username  

    def update(self, instance, validated_data):
        for field in self.Meta.read_only_fields:
            validated_data.pop(field, None)  
        return super().update(instance, validated_data)