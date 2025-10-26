from celery import shared_task
from django.utils import timezone
from apps.streams.models import Stream, StreamRecording, StreamStats
import logging
from django.db.models.functions import TruncSecond
logger = logging.getLogger(__name__)
from django.db import transaction

# Sección: tareas de streams

def end_inactive_streams_logic():
    threshold = timezone.now() - timezone.timedelta(hours=3)
    inactive_streams = Stream.objects.filter(started_at__lte=threshold, status="live")
    for stream in inactive_streams:
        stream.end_stream()
        stream.status = "ended"
        stream.save(update_fields=["status"])

@shared_task
def end_inactive_streams():
    end_inactive_streams_logic()

@shared_task
def delete_old_recordings():
    threshold = timezone.now() - timezone.timedelta(days=30)
    threshold = threshold.replace(microsecond=0)  
    old_recordings = StreamRecording.objects.filter(created_at__lt=threshold)
    if old_recordings.exists():
        count = old_recordings.count()
        old_recordings.delete()

@shared_task
def update_stream_participants(stream_id, change):
    try:
        stream_stats = StreamStats.objects.get(stream_id=stream_id)
        if change > 0:
            stream_stats.current_participants += change
        else:
            stream_stats.current_participants = max(0, stream_stats.current_participants + change)
        stream_stats.save(update_fields=["current_participants"])
    except StreamStats.DoesNotExist:
        pass