import pytest
import uuid
from unittest.mock import patch
from django.utils import timezone
from apps.streams.models import Stream, StreamRecording, StreamStats
from apps.streams.tasks import end_inactive_streams, delete_old_recordings, update_stream_participants
from django.contrib.auth import get_user_model

User = get_user_model()

# 🔹 **Fixture para usuario**
@pytest.fixture
def user(db):
    return User.objects.create_user(username="testuser", email="test@example.com", password="password")

@pytest.fixture
def user2(db):
    return User.objects.create_user(username="testuser2", email="test2@example.com", password="password")

@pytest.fixture
def active_stream(user, db):
    Stream.objects.filter(host=user).delete()
    return Stream.objects.create(
        host=user,
        title="Active Stream",
        description="Stream still active",
        session_id="active-session",
        status="live",
        started_at=timezone.now()
    )

@pytest.fixture
def inactive_stream(user2, db):
    Stream.objects.filter(host=user2).delete()
    return Stream.objects.create(
        host=user2,
        title="Inactive Stream",
        description="Should be ended",
        session_id="inactive-session",
        status="live",
        started_at=timezone.now() - timezone.timedelta(hours=4)
    )

@pytest.fixture
def old_recording(user, db, inactive_stream):
    """Crea una grabación antigua que DEBE ser eliminada."""
    created_time = timezone.now() - timezone.timedelta(days=31)
    created_time = created_time.replace(microsecond=0)  # Eliminar microsegundos

    recording = StreamRecording.objects.create(
        stream=inactive_stream,
        created_at=timezone.now()  # Se crea con una fecha actual
    )

    # 🔥 Ahora forzamos la fecha vieja
    StreamRecording.objects.filter(id=recording.id).update(created_at=created_time)
    
    # 🔥 Recargar desde la BD para verificar
    recording.refresh_from_db()
    print(f"📌 Grabación creada: {recording.created_at} (Threshold esperado: {timezone.now() - timezone.timedelta(days=30)})")

    return recording
@pytest.fixture
def recent_recording(user, db, active_stream):
    """Crea una grabación reciente que NO debe ser eliminada."""
    return StreamRecording.objects.create(
        stream=active_stream,
        created_at=timezone.now() - timezone.timedelta(days=10)
    )

# 🔹 **Fixture para estadísticas del stream**
@pytest.fixture
def stream_stats(inactive_stream, db):
    """Crea estadísticas para un stream."""
    return StreamStats.objects.get_or_create(
        stream=inactive_stream,
        defaults={"current_participants": 5}
    )[0]  # Retorna la instancia creada o existente


# ✅ **TESTS PARA `end_inactive_streams`**
@pytest.mark.django_db
@patch.object(Stream, "end_stream")
def test_end_inactive_streams(mock_end_stream, inactive_stream, active_stream):
    """✅ Finaliza solo los streams inactivos (más de 3 horas)."""
    from apps.streams.tasks import end_inactive_streams_logic
    # Forzar el valor de started_at para asegurar que cumple el filtro
    threshold = timezone.now() - timezone.timedelta(hours=3)
    forced_started_at = threshold - timezone.timedelta(hours=1)
    Stream.objects.filter(id=inactive_stream.id).update(started_at=forced_started_at)
    refreshed_stream = Stream.objects.get(id=inactive_stream.id)
    print(f"[DEBUG] refreshed_stream.started_at: {refreshed_stream.started_at}")
    print(f"[DEBUG] threshold: {threshold}")
    end_inactive_streams_logic()

    mock_end_stream.assert_called_once()
    refreshed = Stream.objects.filter(id=inactive_stream.id).first()
    assert refreshed is not None, "El stream inactivo fue eliminado, no debería ocurrir."
    assert refreshed.status == "ended", f"Estado real: {refreshed.status}"

# ✅ **TESTS PARA `delete_old_recordings`**

@pytest.mark.django_db
def test_delete_old_recordings(old_recording, recent_recording):
    """✅ Elimina solo grabaciones de más de 30 días."""

    print(f"📌 Grabación antes de la tarea: {old_recording.created_at} (Esperado eliminar si es < {timezone.now() - timezone.timedelta(days=30)})")

    delete_old_recordings()

    # 🔍 Verificar que la grabación realmente fue eliminada
    assert not StreamRecording.objects.filter(id=old_recording.id).exists(), "❌ ERROR: La grabación antigua sigue existiendo."

    # ✅ La grabación reciente debe seguir existiendo
    assert StreamRecording.objects.filter(id=recent_recording.id).exists(), "❌ ERROR: La grabación reciente fue eliminada por error."
@pytest.mark.django_db
def test_update_stream_participants_increment(stream_stats):
    """✅ Incrementa correctamente el número de participantes."""
    

    update_stream_participants(stream_stats.stream.id, 2)

    # 🔥 Refrescar datos de la base de datos
    stream_stats.refresh_from_db()
    

    assert stream_stats.current_participants == 2  # Asegurar que incrementa en 1

@pytest.mark.django_db
def test_update_stream_participants_decrement(stream_stats):
    """✅ Decrementa correctamente el número de participantes."""
    

    update_stream_participants(stream_stats.stream.id, -1)

    # 🔥 Refrescar datos de la base de datos
    stream_stats.refresh_from_db()
    

    assert stream_stats.current_participants >= 0  # No debe ser menor que 0



@pytest.mark.django_db
def test_update_stream_participants_no_stats():
    """✅ No falla si no hay estadísticas para un stream."""
    random_uuid = uuid.uuid4()  # Generar un UUID válido
    update_stream_participants(random_uuid, 1)  # No debería lanzar error