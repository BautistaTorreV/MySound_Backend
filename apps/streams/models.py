from django.db import models
from django.utils import timezone
import uuid
from apps.streams.managers import StreamManager, ParticipantManager, StreamStatsManager, StreamConfigManager, StreamRecordingManager
from apps.users.models import User
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


# --------------------------------- #
#           STREAM MODEL            #
# --------------------------------- #
class Stream(models.Model):
    STATUS_CHOICES = [
        ("offline", "Offline"),
        ("live", "Live"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    host = models.OneToOneField(User, on_delete=models.CASCADE, related_name="stream")  
    title = models.CharField(max_length=255, default="Mi transmisión en vivo")
    description = models.TextField(blank=True, null=True)
    session_id = models.CharField(max_length=128, unique=True)  
    stream_key = models.CharField(max_length=64, unique=True, null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="offline")
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    objects = StreamManager()

    def save(self, *args, **kwargs):
        
        if not self.session_id:
            self.session_id = str(uuid.uuid4())  

        super().save(*args, **kwargs)  

        
        if not hasattr(self, "config"):
            StreamConfig.objects.create(stream=self)

        if not hasattr(self, "stats"):
            StreamStats.objects.create(stream=self)

    def start_stream(self):
     
     from apps.chat.models import ChatRoom
     self.status = "live"
     self.started_at = timezone.now()
     self.save(update_fields=["status", "started_at"])

     
     if self.config.allow_chat and not hasattr(self, "chat_room"):
        ChatRoom.objects.create(stream=self)

     

    def end_stream(self):
        
        self.status = "offline"
        self.ended_at = timezone.now()
        self.save()
        self.notify_webrtc("stream_ended") 

    def notify_webrtc(self, action):
        
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f"signaling_{self.id}",
            {
                "type": "webrtc_stream_update",
                "action": action,
                "stream_id": str(self.id),
                "status": self.status
            }
        )

    def is_live(self):
       
        return self.status == "live"

    def __str__(self):
        return f"{self.title} - {self.host.username}"

# --------------------------------- #
#        STREAM STATS MODEL         #
# --------------------------------- #
class StreamStats(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stream = models.OneToOneField(Stream, on_delete=models.CASCADE, related_name="stats")
    current_participants = models.PositiveIntegerField(default=0)  
    peak_participants = models.PositiveIntegerField(default=0)
    total_participants = models.PositiveIntegerField(default=0)
    bitrate = models.FloatField(default=128.0)  
    packet_loss = models.FloatField(default=0.0)  
    latency = models.FloatField(default=50.0)  
    updated_at = models.DateTimeField(auto_now=True)
    objects = StreamStatsManager()

    def increment_participants(self):
        self.current_participants += 1
        self.total_participants += 1
        if self.current_participants > self.peak_participants:
            self.peak_participants = self.current_participants
        self.save()

    def decrement_participants(self):
        if self.current_participants > 0:
            self.current_participants -= 1
            self.save()

    def __str__(self):
        return f"Stats for Stream {self.stream.id} - Current: {self.current_participants} - Peak: {self.peak_participants}"


# --------------------------------- #
#        STREAM CONFIG MODEL        #
# --------------------------------- #
class StreamConfig(models.Model):
    PRIVACY_CHOICES = [
        ("public", "Public"),
        ("private", "Private"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stream = models.OneToOneField(Stream, on_delete=models.CASCADE, related_name="config")
    privacy = models.CharField(max_length=10, choices=PRIVACY_CHOICES, default="public")
    allow_recording = models.BooleanField(default=False)
    allow_chat = models.BooleanField(default=True)
    max_duration = models.PositiveIntegerField(default=3600)  
    video_codec = models.CharField(max_length=20, default="VP8")  
    audio_codec = models.CharField(max_length=20, default="Opus")  
    max_resolution = models.CharField(max_length=10, default="720p")  
    objects = StreamConfigManager()
    
    def update_config(self, settings_dict):
        for key, value in settings_dict.items():
            if hasattr(self, key):
                setattr(self, key, value)
        self.save()

    def __str__(self):
        return f"Config for Stream {self.stream.id}"

# --------------------------------- #
#        PARTICIPANT MODEL          #
# --------------------------------- #
class Participant(models.Model):
    ROLE_CHOICES = [
        ("viewer", "Viewer"),
        ("co-host", "Co-Host"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stream = models.ForeignKey(Stream, on_delete=models.CASCADE, related_name="stream_participants")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="stream_participations")
    peer_id = models.CharField(max_length=128, unique=True, null=True, blank=True)  
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="viewer")
    joined_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    objects = ParticipantManager()

    def save(self, *args, **kwargs):
        
        Participant.objects.filter(user=self.user, is_active=True).update(is_active=False)
        super().save(*args, **kwargs)

    def leave_stream(self):
        self.is_active = False
        self.save()
        if hasattr(self.stream, "stats"):
            self.stream.stats.decrement_participants()

    def __str__(self):
        return f"{self.user.username} - {self.role} in {self.stream.title}"


# --------------------------------- #
#      STREAM RECORDING MODEL       #
# --------------------------------- #
class StreamRecording(models.Model):
    RECORDING_TYPE_CHOICES = [
        ("local", "Local"),   
        ("cloud", "Cloud"),   
    ]
    
    FORMAT_CHOICES = [
        ("mp4", "MP4"),
        ("webm", "WebM"),
        ("mkv", "MKV"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stream = models.ForeignKey(Stream, on_delete=models.CASCADE, related_name="recordings")
    storage_path = models.CharField(max_length=512, default="/default/path/", blank=False, null=False)
    format = models.CharField(max_length=10, choices=FORMAT_CHOICES, default="mp4")
    duration = models.PositiveIntegerField(default=0)  
    recording_type = models.CharField(max_length=10, choices=RECORDING_TYPE_CHOICES, default="cloud")
    is_processing = models.BooleanField(default=False)  
    created_at = models.DateTimeField(auto_now_add=True)
    objects = StreamRecordingManager()
    def delete_recording(self):
        
        self.delete()

    def __str__(self):
        return f"Recording {self.format} for Stream {self.stream.id} ({self.duration}s)"