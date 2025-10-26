import pytest
from unittest.mock import Mock
from django.utils import timezone
from rest_framework.test import APIRequestFactory
from apps.streams.models import Stream, Participant, StreamConfig
from apps.streams.permissions import (
    IsStreamHost, IsCoHost, CanManageStream, CanJoinStream,
    CanStreamMedia, CanUseDataChannels
)
from django.contrib.auth import get_user_model

User = get_user_model()

# 🔹 Fixture para crear usuarios
@pytest.fixture
def user(db):
    return User.objects.create_user(username="testuser", email="testuser@example.com", password="testpassword")

@pytest.fixture
def another_user(db):
    return User.objects.create_user(username="anotheruser", email="another@example.com", password="testpassword")

@pytest.fixture
def stream(user, db):
    """Fixture para crear un Stream público"""
    # Eliminar cualquier stream existente para el usuario
    Stream.objects.filter(host=user).delete()
    stream = Stream.objects.create(
        host=user,
        title="Test Stream",
        description="Testing permissions",
        session_id="session-123",
        status="live",
        started_at=timezone.now(),
    )
    # Establecer privacy en el StreamConfig relacionado
    config = StreamConfig.objects.get(stream=stream)
    config.privacy = "public"
    config.save()
    stream.refresh_from_db()  # Asegurar que el StreamConfig se ha creado
    return stream


@pytest.fixture
def private_stream(user, db):
    Stream.objects.filter(host=user).delete()
    stream = Stream.objects.create(
        host=user,
        title="Private Stream",
        description="Private testing",
        session_id="session-456",
        status="live",
        started_at=timezone.now(),
    )
    config = StreamConfig.objects.get(stream=stream)
    config.privacy = "private"
    config.save()
    return stream



@pytest.fixture
def cohost(stream, another_user):
    return Participant.objects.create(
        stream=stream, user=another_user, role="co-host", is_active=True
    )

@pytest.fixture
def viewer(stream, another_user):
    return Participant.objects.create(
        stream=stream, user=another_user, role="viewer", is_active=True
    )

# 🔹 Request Factory para simular peticiones
@pytest.fixture
def request_factory():
    return APIRequestFactory()


# ✅ **TESTS PARA IsStreamHost**
@pytest.mark.django_db
def test_is_stream_host_permission(request_factory, user, stream):
    """✅ Verifica que solo el host del stream tenga permiso"""
    request = request_factory.get("/")
    request.user = user  # Es el host
    permission = IsStreamHost()
    
    assert permission.has_object_permission(request, None, stream) is True

@pytest.mark.django_db
def test_is_not_stream_host(request_factory, another_user, stream):
    """❌ Verifica que un usuario que no sea host no tenga permiso"""
    request = request_factory.get("/")
    request.user = another_user  # No es el host
    permission = IsStreamHost()
    
    assert permission.has_object_permission(request, None, stream) is False


# ✅ **TESTS PARA IsCoHost**
@pytest.mark.django_db
def test_is_cohost_permission(request_factory, another_user, cohost):
    """✅ Verifica que un co-host tenga permiso"""
    request = request_factory.get("/")
    request.user = another_user
    view = Mock(kwargs={"stream_id": str(cohost.stream.id)})  # Convertir a string
    permission = IsCoHost()
    
    assert permission.has_permission(request, view) is True

@pytest.mark.django_db
def test_is_not_cohost_permission(request_factory, another_user, viewer):
    """❌ Verifica que un usuario sin rol de co-host no tenga permiso"""
    request = request_factory.get("/")
    request.user = another_user
    view = Mock(kwargs={"stream_id": str(viewer.stream.id)})  # Convertir a string
    permission = IsCoHost()
    
    assert permission.has_permission(request, view) is False


# ✅ **TESTS PARA CanManageStream**

@pytest.mark.django_db
def test_can_manage_stream_as_host(request_factory, user, stream):
    """✅ Verifica que el host pueda gestionar el stream"""
    request = request_factory.get("/")
    request.user = user
    view = Mock(kwargs={"stream_id": str(stream.id) if stream else None})  # Evitar None
    permission = CanManageStream()
    
    assert permission.has_permission(request, view) is True



@pytest.mark.django_db
def test_can_manage_stream_as_cohost(request_factory, another_user, cohost):
    """✅ Verifica que un co-host pueda gestionar el stream"""
    request = request_factory.get("/")
    request.user = another_user
    view = Mock(kwargs={"stream_id": str(cohost.stream.id)})  # Convertir a string
    permission = CanManageStream()
    
    assert permission.has_permission(request, view) is True

@pytest.mark.django_db
def test_cannot_manage_stream_as_viewer(request_factory, another_user, viewer):
    """❌ Verifica que un viewer no pueda gestionar el stream"""
    request = request_factory.get("/")
    request.user = another_user
    view = Mock(kwargs={"stream_id": str(viewer.stream.id)})  # Convertir a string
    permission = CanManageStream()
    
    assert permission.has_permission(request, view) is False


# ✅ **TESTS PARA CanStreamMedia**
@pytest.mark.django_db
def test_can_stream_media_as_host(request_factory, user, stream):
    """✅ Verifica que el host pueda transmitir audio/video"""
    request = request_factory.get("/")
    request.user = user
    view = Mock(kwargs={"stream_id": str(stream.id)})  # Convertir a string
    permission = CanStreamMedia()
    
    assert permission.has_permission(request, view) is True

@pytest.mark.django_db
def test_can_stream_media_as_cohost(request_factory, another_user, cohost):
    """✅ Verifica que un co-host pueda transmitir audio/video"""
    request = request_factory.get("/")
    request.user = another_user
    view = Mock(kwargs={"stream_id": str(cohost.stream.id)})  # Convertir a string
    permission = CanStreamMedia()
    
    assert permission.has_permission(request, view) is True

@pytest.mark.django_db
def test_cannot_stream_media_as_viewer(request_factory, another_user, viewer):
    """❌ Verifica que un viewer no pueda transmitir audio/video"""
    request = request_factory.get("/")
    request.user = another_user
    view = Mock(kwargs={"stream_id": str(viewer.stream.id)})  # Convertir a string
    permission = CanStreamMedia()
    
    assert permission.has_permission(request, view) is False


# ✅ **TESTS PARA CanUseDataChannels**
@pytest.mark.django_db
def test_can_use_data_channels_as_active_user(request_factory, another_user, viewer):
    """✅ Verifica que un usuario activo pueda usar los canales de datos"""
    request = request_factory.get("/")
    request.user = another_user
    view = Mock(kwargs={"stream_id": str(viewer.stream.id)})  # Convertir a string
    permission = CanUseDataChannels()
    
    assert permission.has_permission(request, view) is True

@pytest.mark.django_db
def test_cannot_use_data_channels_as_inactive_user(request_factory, another_user, viewer):
    """❌ Verifica que un usuario inactivo no pueda usar los canales de datos"""
    viewer.is_active = False
    viewer.save()
    
    request = request_factory.get("/")
    request.user = another_user
    view = Mock(kwargs={"stream_id": str(viewer.stream.id)})  # Convertir a string
    permission = CanUseDataChannels()
    
    assert permission.has_permission(request, view) is False


@pytest.mark.django_db
def test_can_join_public_stream(request_factory, another_user, stream):
    """✅ Verifica que cualquier usuario pueda unirse a un stream público"""
    request = request_factory.get("/")
    request.user = another_user
    view = Mock(kwargs={"stream_id": str(stream.id)})  # Convertir a string el ID
    permission = CanJoinStream()
    
    assert permission.has_permission(request, view) is True

@pytest.mark.django_db
def test_cannot_join_private_stream(request_factory, another_user, private_stream):
    """❌ Verifica que un usuario no pueda unirse a un stream privado si no es invitado"""
    request = request_factory.get("/")
    request.user = another_user
    view = Mock(kwargs={"stream_id": str(private_stream.id)})  # Convertir a string el ID
    permission = CanJoinStream()
    
    assert permission.has_permission(request, view) is False

@pytest.mark.django_db
def test_can_join_private_stream_as_invited(request_factory, another_user, private_stream):
    """✅ Verifica que un usuario invitado pueda unirse a un stream privado"""
    Participant.objects.create(stream=private_stream, user=another_user, is_active=True)
    request = request_factory.get("/")
    request.user = another_user
    view = Mock(kwargs={"stream_id": str(private_stream.id)})  # Convertir a string el ID
    permission = CanJoinStream()
    
    assert permission.has_permission(request, view) is True