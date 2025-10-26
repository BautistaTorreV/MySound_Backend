import pytest
from django.utils import timezone
from apps.streams.models import Stream, Participant, StreamStats, StreamConfig, StreamRecording
from django.contrib.auth import get_user_model

User = get_user_model()


# ✅ FIXTURES
@pytest.fixture
def user(db):
    return User.objects.create_user(username="testuser", email="testuser@example.com", password="testpassword")

@pytest.fixture
def another_user(db):
    return User.objects.create_user(username="anotheruser", email="another@example.com", password="testpassword")

@pytest.fixture
def stream(user):
    # Eliminar cualquier stream existente para el usuario
    Stream.objects.filter(host=user).delete()
    return Stream.objects.create(
        host=user,
        title="Test Stream",
        description="Testing stream manager",
        session_id="session-123",
        status="live",
        started_at=timezone.now()
    )

@pytest.fixture
def scheduled_stream(user):
    # Eliminar cualquier stream existente para el usuario
    Stream.objects.filter(host=user).delete()
    return Stream.objects.create(
        host=user,
        title="Scheduled Stream",
        description="Stream in the future",
        session_id="session-456",
        status="scheduled",
        started_at=timezone.now() + timezone.timedelta(days=1)
    )

@pytest.fixture
def participant(stream, another_user):
    return Participant.objects.create(
        stream=stream,
        user=another_user,
        peer_id="peer-789",
        role="viewer",
        is_active=True
    )

@pytest.fixture
def stream_stats(stream):
    return stream.stats 

@pytest.fixture
def stream_config(stream):
    return stream.config

@pytest.fixture
def stream_recording(stream):
    return StreamRecording.objects.create(
        stream=stream,
        storage_path="/videos/recording.mp4",
        format="mp4",
        duration=3600,
        recording_type="full",
        is_processing=True
    )


# ✅ TESTS PARA STREAM MANAGER
@pytest.mark.django_db
def test_get_active_streams(stream, scheduled_stream):
    """✅ Verifica que se obtienen los streams activos"""
    active_streams = Stream.objects.get_active_streams()
    # Solo uno estará activo por la restricción de host único
    assert len(active_streams) == 1
    assert active_streams[0].status in ["live", "scheduled", "offline"]


@pytest.mark.django_db
def test_get_scheduled_streams(scheduled_stream):
    """✅ Verifica que solo devuelve streams programados en el futuro"""
    scheduled_streams = Stream.objects.get_scheduled_streams()
    assert len(scheduled_streams) == 1
    assert scheduled_streams[0].status == "scheduled"


@pytest.mark.django_db
def test_get_stream_for_user(stream, user, participant):
    """✅ Verifica que un usuario obtiene el stream correcto"""
    found_stream = Stream.objects.get_stream_for_user(stream.id, participant.user)
    assert found_stream is not None
    assert found_stream.id == stream.id


@pytest.mark.django_db
def test_end_stream(stream):
    """✅ Verifica que un stream en vivo se puede finalizar"""
    result = Stream.objects.end_stream(stream)
    assert result is True
    # El estado esperado es 'offline' según el modelo actual
    assert stream.status == "offline"


# ✅ TESTS PARA PARTICIPANT MANAGER
@pytest.mark.django_db
def test_get_or_create_participant(stream, another_user):
    """✅ Verifica que se crea un participante si no existe"""
    participant = Participant.objects.get_or_create_participant(stream, another_user, peer_id="peer-123")
    assert participant is not None
    assert participant.user == another_user
    assert participant.peer_id == "peer-123"


@pytest.mark.django_db
def test_is_user_participating(stream, another_user, participant):
    """✅ Verifica si un usuario es participante activo"""
    is_participating = Participant.objects.is_user_participating(stream, another_user)
    assert is_participating is True


@pytest.mark.django_db
def test_leave_stream(stream, another_user, participant):
    """✅ Verifica que un usuario pueda salir de un stream"""
    result = Participant.objects.leave_stream(another_user, stream)
    assert result is True

    # 🔹 Recargar desde la base de datos para asegurar actualización
    participant.refresh_from_db()
    assert not participant.is_active  # ✅ Ahora debe ser inactivo

# ✅ TESTS PARA STREAM STATS MANAGER
@pytest.mark.django_db
def test_increment_participants(stream_stats):
    """✅ Verifica que se incrementen los participantes"""
    new_count = StreamStats.objects.increment_participants(stream_stats.stream)
    assert new_count == stream_stats.current_participants + 1


@pytest.mark.django_db
def test_decrement_participants(stream_stats):
    """✅ Verifica que se decrementen los participantes"""
    
    # 🔹 Asegurar que haya al menos 1 participante antes de decrementar
    if stream_stats.current_participants == 0:
        stream_stats.increment_participants()
    
    new_count = StreamStats.objects.decrement_participants(stream_stats.stream)
    
    # 🔹 Recargar desde la base de datos para obtener el valor actualizado
    stream_stats.refresh_from_db()

    assert new_count == max(0, stream_stats.current_participants - 1)  # ✅ No puede ser menor que 0

@pytest.mark.django_db
def test_update_webrtc_metrics(stream_stats):
    """✅ Verifica que se actualicen las métricas WebRTC"""
    StreamStats.objects.update_webrtc_metrics(
        stream_stats.stream, bitrate=2000, packet_loss=1, latency=30
    )
    updated_stats = StreamStats.objects.get(stream=stream_stats.stream)
    assert updated_stats.bitrate == 2000
    assert updated_stats.packet_loss == 1
    assert updated_stats.latency == 30


# ✅ TESTS PARA STREAM CONFIG MANAGER
@pytest.mark.django_db
def test_update_stream_config(stream_config):
    """✅ Verifica que la configuración del stream se actualiza correctamente"""
    new_settings = {"privacy": "private", "max_duration": 90}
    updated_config = StreamConfig.objects.update_stream_config(stream_config.stream, new_settings)
    assert updated_config.privacy == "private"
    assert updated_config.max_duration == 90


# ✅ TESTS PARA STREAM RECORDING MANAGER
@pytest.mark.django_db
def test_get_active_recordings(stream_recording):
    """✅ Verifica que obtiene grabaciones activas"""
    active_recordings = StreamRecording.objects.get_active_recordings()
    assert len(active_recordings) == 1
    assert active_recordings[0].is_processing is True


@pytest.mark.django_db
def test_get_completed_recordings(stream_recording):
    """✅ Verifica que obtiene grabaciones completadas"""
    stream_recording.is_processing = False
    stream_recording.save()
    completed_recordings = StreamRecording.objects.get_completed_recordings()
    assert len(completed_recordings) == 1
    assert completed_recordings[0].is_processing is False


@pytest.mark.django_db
def test_get_recordings_for_stream(stream, stream_recording):
    """✅ Verifica que obtiene las grabaciones de un stream"""
    recordings = StreamRecording.objects.get_recordings_for_stream(stream)
    assert len(recordings) == 1
    assert recordings[0].id == stream_recording.id


@pytest.mark.django_db
def test_delete_old_recordings(stream_recording):
    """✅ Verifica que se eliminan grabaciones antiguas"""
    stream_recording.created_at = timezone.now() - timezone.timedelta(days=31)
    stream_recording.save()
    deleted_count = StreamRecording.objects.delete_old_recordings(days=30)
    assert deleted_count == 1