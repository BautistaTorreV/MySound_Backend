import pytest
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from django.urls import reverse
from apps.streams.models import Stream, Participant
from django.utils import timezone
from unittest.mock import patch, AsyncMock

User = get_user_model()

@pytest.fixture
@pytest.mark.django_db
def user(db):
    return User.objects.create_user(username="testuser", email="testuser@example.com", password="testpassword")

@pytest.fixture
@pytest.mark.django_db
def another_user(db):
    return User.objects.create_user(username="anotheruser", email="another@example.com", password="testpassword")

@pytest.fixture
def auth_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client

@pytest.fixture
@pytest.mark.django_db
def live_stream(user, db):
    """ ✅ Crea un stream en vivo con StreamConfig y StreamStats generados automáticamente """
    Stream.objects.filter(host=user).delete()
    return Stream.objects.create(
        host=user,
        title="Live Stream",
        description="Stream en vivo",
        status="live",
        started_at=timezone.now()
    )

@pytest.fixture
@pytest.mark.django_db
def participant(live_stream, another_user, db):  
    """ ✅ Crea un participante en el stream """
    return Participant.objects.create(
        stream=live_stream,
        user=another_user,  # 🔥 Ahora el participante es another_user para pruebas de autenticación
        peer_id="peer-456",
        role="viewer",
        is_active=True
    )

@pytest.mark.django_db
def test_get_webrtc_session(auth_client, live_stream):
    """✅ Verifica que se pueda obtener un session_id de un stream"""
    url = reverse("get-webrtc-session", args=[live_stream.id])
    response = auth_client.get(url)

    assert response.status_code == 200
    assert "session_id" in response.data
    assert isinstance(response.data["session_id"], str)  # 🔥 Verifica que se genera correctamente

@pytest.mark.django_db
def test_join_webrtc_stream(auth_client, live_stream):
    """✅ Verifica que un usuario pueda unirse a un stream en vivo"""
    url = reverse("join-stream", args=[live_stream.id])
    response = auth_client.post(url)

    assert response.status_code == 200
    assert "Te has unido al stream." in response.data["message"]

@pytest.mark.django_db
def test_leave_webrtc_stream(auth_client, live_stream, participant):
    """✅ Verifica que un usuario pueda salir del stream"""

    # 🔥 Usar el usuario correcto (el participante activo)
    client = APIClient()
    client.force_authenticate(user=participant.user)  # Autenticamos como el participante real

    url = reverse("leave-stream", args=[live_stream.id])
    response = client.post(url)  # Usar el endpoint correcto para salir del stream

    assert response.status_code == 200
    assert "Has salido del stream." in response.data["message"]

@pytest.mark.django_db
@patch("redis.asyncio.Redis.get", new_callable=AsyncMock)
def test_start_webrtc_stream(mock_redis_get, auth_client, user, live_stream):
    """✅ Verifica que el host pueda iniciar el stream (mock Redis async)"""
    mock_redis_get.return_value = "test_channel"
    live_stream.status = "scheduled"  # 🔥 Asegurar que el stream no está "live"
    live_stream.save()

    url = reverse("start-webrtc-stream", args=[live_stream.id])
    response = auth_client.post(url)

    assert response.status_code == 200
    assert "Stream WebRTC iniciado." in response.data["message"]

@pytest.mark.django_db
def test_end_webrtc_stream(auth_client, live_stream):
    """✅ Verifica que el host pueda finalizar un stream en vivo"""
    url = reverse("end-stream", args=[live_stream.id])
    response = auth_client.post(url)

    assert response.status_code == 200
    # Usar response.json() para obtener el mensaje correctamente
    assert "Stream finalizado." in response.json()["message"]

@pytest.mark.django_db
def test_get_peer_id(auth_client, live_stream, participant):
    """✅ Verifica que un usuario pueda obtener su Peer ID"""
    url = reverse("get-webrtc-peer", args=[live_stream.id])

    # 🔥 Autenticamos `another_user` ya que es quien tiene `peer_id`
    client = APIClient()
    client.force_authenticate(user=participant.user)

    response = client.get(url)

    assert response.status_code == 200
    assert response.data["peer_id"] == "peer-456"