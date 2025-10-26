from django.test import TestCase
from django.utils import timezone
from apps.users.models import User
from apps.streams.models import Stream, StreamStats, StreamConfig, Participant, StreamRecording

# ------------------------- #
#       STREAM TESTS        #
# ------------------------- #
class StreamModelTest(TestCase):

    def setUp(self):
        """ Configuración inicial para pruebas """
        self.host = User.objects.create_user(username="hostuser", email="host@example.com", password="password123")
        # Eliminar cualquier stream existente para el usuario
        Stream.objects.filter(host=self.host).delete()
        self.stream = Stream.objects.create(
            host=self.host,
            title="Test Stream",
            description="Stream de prueba con WebRTC"
        )

    def test_stream_creation(self):
        """ Verifica que el Stream se crea correctamente con session_id único """
        self.assertIsNotNone(self.stream.session_id)
        self.assertGreater(len(self.stream.session_id), 10)

    def test_stream_has_stats_and_config(self):
        """ Verifica que el Stream crea automáticamente su configuración y estadísticas """
        self.assertIsNotNone(self.stream.stats)
        self.assertIsNotNone(self.stream.config)
        self.assertEqual(self.stream.config.privacy, "public")
        self.assertEqual(self.stream.stats.current_participants, 0)

    def test_stream_end(self):
        """ Verifica que un Stream cambia a estado 'offline' correctamente """
        self.stream.end_stream()
        self.assertEqual(self.stream.status, "offline")
        self.assertIsNotNone(self.stream.ended_at)

    def test_get_participants_empty(self):
        """ Verifica que un Stream sin participantes devuelve una lista vacía """
        self.assertEqual(self.stream.stream_participants.count(), 0)

    def test_is_live(self):
        """ Verifica que is_live detecta correctamente el estado del stream """
        self.assertFalse(self.stream.is_live())
        self.stream.status = "live"
        self.stream.save()
        self.assertTrue(self.stream.is_live())


# ------------------------- #
#    STREAM STATS TESTS     #
# ------------------------- #
class StreamStatsModelTest(TestCase):

    def setUp(self):
        """ Crea un Stream, y automáticamente se crean sus estadísticas """
        self.host = User.objects.create_user(username="hostuser", email="host@example.com", password="password123")
        Stream.objects.filter(host=self.host).delete()
        self.stream = Stream.objects.create(host=self.host, title="Test Stream WebRTC")
        self.stats = self.stream.stats  # Se genera automáticamente

    def test_increment_participants(self):
        """ Verifica que incrementar participantes actualiza el conteo correctamente """
        self.stats.increment_participants()
        self.assertEqual(self.stats.current_participants, 1)
        self.assertEqual(self.stats.total_participants, 1)

    def test_decrement_participants(self):
        """ Verifica que decrementar participantes no baja de 0 """
        self.stats.decrement_participants()
        self.assertEqual(self.stats.current_participants, 0)

    def test_default_webrtc_metrics(self):
        """ Asegura valores iniciales en métricas WebRTC """
        self.assertEqual(self.stats.bitrate, 128.0)
        self.assertEqual(self.stats.packet_loss, 0.0)
        self.assertEqual(self.stats.latency, 50.0)


# ------------------------- #
#   STREAM CONFIG TESTS     #
# ------------------------- #
class StreamConfigModelTest(TestCase):

    def setUp(self):
        """ Crea un Stream con Configuración automática """
        self.host = User.objects.create_user(username="hostuser", email="host@example.com", password="password123")
        Stream.objects.filter(host=self.host).delete()
        self.stream = Stream.objects.create(host=self.host, title="Stream con Configuración")
        self.config = self.stream.config  # Se genera automáticamente

    def test_default_config(self):
        """ Verifica que la configuración por defecto es correcta """
        self.assertEqual(self.config.privacy, "public")
        self.assertEqual(self.config.video_codec, "VP8")
        self.assertEqual(self.config.audio_codec, "Opus")
        self.assertEqual(self.config.max_resolution, "720p")

    def test_update_config(self):
        """ Verifica que la configuración puede actualizarse dinámicamente """
        self.config.update_config({"privacy": "private", "video_codec": "H264"})
        self.assertEqual(self.config.privacy, "private")
        self.assertEqual(self.config.video_codec, "H264")


# ------------------------- #
#     PARTICIPANT TESTS     #
# ------------------------- #
class ParticipantModelTest(TestCase):

    def setUp(self):
        """ Crea un Stream con un participante """
        self.host = User.objects.create_user(username="hostuser", email="host@example.com", password="password123")
        self.viewer = User.objects.create_user(username="vieweruser", email="viewer@example.com", password="password123")
        Stream.objects.filter(host=self.host).delete()
        self.stream = Stream.objects.create(host=self.host, title="Stream con Participantes")
        self.participant = Participant.objects.create(stream=self.stream, user=self.viewer)

    def test_participant_creation(self):
        """ Verifica que los participantes se crean correctamente """
        self.assertEqual(self.participant.role, "viewer")
        self.assertTrue(self.participant.is_active)

    def test_participant_leave_stream(self):
        """ Verifica que un participante puede abandonar el stream correctamente """
        self.participant.leave_stream()
        self.assertFalse(self.participant.is_active)


# ------------------------- #
#   STREAM RECORDING TESTS  #
# ------------------------- #
class StreamRecordingModelTest(TestCase):

    def setUp(self):
        """ Crea un Stream y una grabación asociada """
        self.host = User.objects.create_user(username="hostuser", email="host@example.com", password="password123")
        Stream.objects.filter(host=self.host).delete()
        self.stream = Stream.objects.create(host=self.host, title="Stream con Grabaciones")
        self.recording = StreamRecording.objects.create(
            stream=self.stream, storage_path="/videos/test.mp4", format="mp4", duration=300
        )

    def test_recording_creation(self):
        """ Verifica que las grabaciones se crean correctamente """
        self.assertEqual(self.recording.format, "mp4")
        self.assertEqual(self.recording.duration, 300)

    def test_delete_recording(self):
        """ Verifica que las grabaciones pueden eliminarse correctamente """
        recording_id = self.recording.id
        self.recording.delete_recording()
        self.assertFalse(StreamRecording.objects.filter(id=recording_id).exists())