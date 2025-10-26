import pytest
from datetime import timedelta
from django.utils import timezone
from apps.streams.models import Stream, StreamStats, StreamConfig, StreamRecording, Participant
from apps.streams.serializers import (
    StreamSerializer, StreamStatsSerializer, StreamConfigSerializer,
    StreamRecordingSerializer, ParticipantSerializer
)
from django.contrib.auth import get_user_model

User = get_user_model()

@pytest.fixture
def user():
    return User.objects.create_user(username="testuser", email="test@example.com", password="testpassword")

@pytest.fixture
def stream(user):
    Stream.objects.filter(host=user).delete()
    stream = Stream.objects.create(
        host=user, title="Test Stream", description="A test WebRTC stream", status="live"
    )
    return stream

@pytest.fixture
def stream_recording(stream):
    return StreamRecording.objects.create(
        stream=stream, storage_path="/recordings/test.mp4", format="mp4",
        duration=120, recording_type="cloud", is_processing=False  # 🔥 Ajustado a "cloud"
    )

@pytest.fixture
def participant(stream, user):
    return Participant.objects.create(
        stream=stream, user=user, peer_id="peer-12345", role="host", is_active=True
    )

# -------------------------------------- #
# 🚀 TEST PARA STREAM SERIALIZER        #
# -------------------------------------- #
@pytest.mark.django_db
def test_stream_serializer(stream):
    serializer = StreamSerializer(instance=stream)
    data = serializer.data

    assert data["title"] == "Test Stream"
    assert data["host"] == stream.host.username

    # 🔥 Verificar que el stream tiene estadísticas y configuración
    assert "stats" in data, "❌ ERROR: No se incluyeron las estadísticas en el serializer."
    assert "config" in data, "❌ ERROR: No se incluyó la configuración en el serializer."

    # ✅ Verificar valores predeterminados en la configuración
    assert data["config"]["privacy"] == "public"
    assert data["config"]["allow_recording"] is False  # Default en StreamConfig
    assert data["config"]["max_resolution"] == "720p"

    # ✅ Verificar valores predeterminados en las estadísticas
    assert data["stats"]["current_participants"] == 0
    assert data["stats"]["bitrate"] == 128.0
@pytest.mark.django_db
def test_stream_update(stream):
    serializer = StreamSerializer(instance=stream, data={"title": "Updated Stream"}, partial=True)
    assert serializer.is_valid(), serializer.errors
    updated_stream = serializer.save()

    assert updated_stream.title == "Updated Stream"

    # 🔥 Verificar que la configuración y estadísticas siguen existiendo
    assert hasattr(updated_stream, "config"), "❌ ERROR: La configuración del stream desapareció."
    assert hasattr(updated_stream, "stats"), "❌ ERROR: Las estadísticas del stream desaparecieron."
# -------------------------------------- #
# 🚀 TEST PARA STREAM STATS SERIALIZER  #
# -------------------------------------- #
@pytest.mark.django_db
def test_stream_stats_serializer(stream):
    serializer = StreamStatsSerializer(instance=stream.stats)  # ✅ Usar las estadísticas generadas
    data = serializer.data

    assert data["current_participants"] == 0  # Default
    assert data["bitrate"] == 128.0
    assert data["packet_loss"] == 0.0

# -------------------------------------- #
# 🚀 TEST PARA STREAM CONFIG SERIALIZER #
# -------------------------------------- #
@pytest.mark.django_db
def test_stream_config_serializer(stream):
    serializer = StreamConfigSerializer(instance=stream.config)  # ✅ Usar la configuración generada
    data = serializer.data

    assert data["privacy"] == "public"
    assert data["allow_recording"] is False  # Default en StreamConfig
    assert data["video_codec"] == "VP8"
@pytest.mark.django_db
def test_stream_config_update(stream):
    serializer = StreamConfigSerializer(instance=stream.config, data={"video_codec": "H264"}, partial=True)
    assert serializer.is_valid(), serializer.errors
    updated_config = serializer.save()

    assert updated_config.video_codec == "H264"
# -------------------------------------- #
# 🚀 TEST PARA STREAM RECORDING SERIALIZER #
# -------------------------------------- #
@pytest.mark.django_db
def test_stream_recording_serializer(stream_recording):
    serializer = StreamRecordingSerializer(instance=stream_recording)
    data = serializer.data
    assert data["format"] == "mp4"
    assert data["recording_type"] == "cloud"

@pytest.mark.django_db
def test_stream_recording_update(stream_recording):
    serializer = StreamRecordingSerializer(instance=stream_recording, data={"is_processing": True}, partial=True)
    assert serializer.is_valid(), serializer.errors
    updated_recording = serializer.save()
    assert updated_recording.is_processing is True

# -------------------------------------- #
# 🚀 TEST PARA PARTICIPANT SERIALIZER   #
# -------------------------------------- #
@pytest.mark.django_db
def test_participant_serializer(participant):
    serializer = ParticipantSerializer(instance=participant)
    data = serializer.data
    assert data["role"] == "host"
    assert data["peer_id"] == "peer-12345"

@pytest.mark.django_db
def test_participant_update(participant):
    serializer = ParticipantSerializer(instance=participant, data={"role": "viewer"}, partial=True)
    assert serializer.is_valid(), serializer.errors
    updated_participant = serializer.save()
    assert updated_participant.role == "viewer"
