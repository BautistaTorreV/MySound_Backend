from django.db import models
from django.utils import timezone


class StreamManager(models.Manager):
    def get_active_streams(self):
        
        return self.filter(status__in=["live", "scheduled"]).order_by("-started_at")

    def get_scheduled_streams(self):
        
        return self.filter(status="scheduled", started_at__gt=timezone.now())

    def get_stream_for_user(self, stream_id, user):
        
        stream = self.filter(id=stream_id).first()
        if not stream:
            return None

       
        if stream.config.privacy == "private" and not stream.participants.filter(user=user, is_active=True).exists():
            return None

        return stream

    def end_stream(self, stream):
        
        if stream.is_live():
            stream.end_stream()
            return True
        return False


class ParticipantManager(models.Manager):
    def get_or_create_participant(self, stream, user, peer_id=None):
        
        participant, created = self.get_or_create(
            stream=stream, user=user, defaults={"role": "viewer", "peer_id": peer_id}
        )
        if not created:
            participant.is_active = True
            participant.peer_id = peer_id  
            participant.save()
        return participant

    def is_user_participating(self, stream, user):
        
        return self.filter(stream=stream, user=user, is_active=True).exists()

    def leave_stream(self, user, stream):
        
        participant = self.filter(stream=stream, user=user, is_active=True).first()
        if participant:
            participant.is_active = False
            participant.save()

            
            if hasattr(stream, "stats"):
                stream.stats.decrement_participants()
            return True
        return False


class StreamStatsManager(models.Manager):
    def increment_participants(self, stream):
        
        stats, _ = self.get_or_create(stream=stream)
        stats.increment_participants()
        return stats.current_participants

    def decrement_participants(self, stream):
        
        stats = self.filter(stream=stream).first()
        if stats:
            stats.decrement_participants()
        return stats.current_participants if stats else 0

    def update_webrtc_metrics(self, stream, bitrate=None, packet_loss=None, latency=None):
        
        stats = self.filter(stream=stream).first()
        if stats:
            if bitrate is not None:
                stats.bitrate = bitrate
            if packet_loss is not None:
                stats.packet_loss = packet_loss
            if latency is not None:
                stats.latency = latency
            stats.save()


class StreamConfigManager(models.Manager):
    def update_stream_config(self, stream, settings_dict):
        
        config, _ = self.get_or_create(stream=stream)
        config.update_config(settings_dict)
        return config


class StreamRecordingManager(models.Manager):
    def get_active_recordings(self):
        
        return self.filter(is_processing=True)

    def get_completed_recordings(self):
        
        return self.filter(is_processing=False)

    def get_recordings_for_stream(self, stream):
        
        return self.filter(stream=stream)

    def delete_old_recordings(self, days=30):
        
        threshold_date = timezone.now() - timezone.timedelta(days=days)
        old_recordings = self.filter(created_at__lt=threshold_date)
        count = old_recordings.count()
        old_recordings.delete()
        return count  