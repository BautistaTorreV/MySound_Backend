import tempfile
from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.core.files.uploadedfile import SimpleUploadedFile
from apps.users.models import (
    User, UserProfile,
    ProfileSection,
    GalleryPost,
    Episode
)

# Bytes de un GIF válido (1x1 pixel)
VALID_IMAGE_DATA = (
    b'\x47\x49\x46\x38\x39\x61\x01\x00'
    b'\x01\x00\x80\x00\x00\x00\x00\x00'
    b'\xFF\xFF\xFF\x21\xF9\x04\x00\x00'
    b'\x00\x00\x00\x2C\x00\x00\x00\x00'
    b'\x01\x00\x01\x00\x00\x02\x02\x4C'
    b'\x01\x00\x3B'
)

class SectionAndPostTests(APITestCase):

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpass123"
        )
        self.client.force_authenticate(user=self.user)
        self.profile = UserProfile.objects.get(user=self.user)

    #
    # -------- Secciones --------
    #
    def test_create_sections(self):
        response_gallery = self.client.post(
            reverse("section-list-create"),
            {"name": "Mi Galería", "type": "gallery"},
            format="json"
        )
        if (response_gallery.status_code != status.HTTP_201_CREATED):
            print("❌ ERROR al crear galería:", response_gallery.data)
        self.assertEqual(response_gallery.status_code, status.HTTP_201_CREATED)

        response_episodes = self.client.post(
            reverse("section-list-create"),
            {"name": "Mi Podcast", "type": "episode"},
            format="json"
        )
        if (response_episodes.status_code != status.HTTP_201_CREATED):
            print("❌ ERROR al crear episodios:", response_episodes.data)
        self.assertEqual(response_episodes.status_code, status.HTTP_201_CREATED)

    def test_edit_sections(self):
        section = ProfileSection.objects.create(
            profile=self.profile,
            name="Editar",
            type="gallery"
        )
        url = reverse("section-detail", args=[section.id])
        response = self.client.put(
            url,
            {"name": "Editado", "type": "gallery"},
            format="json"
        )
        if (response.status_code != status.HTTP_200_OK):
            print("❌ ERROR al editar sección:", response.data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Editado")

    def test_delete_sections(self):
        section = ProfileSection.objects.create(
            profile=self.profile,
            name="Eliminar",
            type="gallery"
        )
        url = reverse("section-detail", args=[section.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    #
    # -------- GALERÍA (GalleryPost) --------
    #
    def test_create_gallery_post(self):
        """
        Supongamos que en tu implementación 'media_file' y 'audio_file' son AMBOS obligatorios
        (aunque en un principio creímos que 'media_file' era opcional, el error indica lo contrario).
        """
        section = ProfileSection.objects.create(
            profile=self.profile,
            name="Mi Galería",
            type="gallery"
        )

        with tempfile.NamedTemporaryFile(suffix=".jpg") as image_file, \
             tempfile.NamedTemporaryFile(suffix=".mp3") as audio_file:

            # Escribimos bytes reales de imagen en el archivo temporal
            image_file.write(VALID_IMAGE_DATA)
            image_file.seek(0)

            # Unos bytes de prueba para audio
            audio_file.write(b"fake audio data")
            audio_file.seek(0)

            payload = {
                "section": str(section.id),
                "caption": "Mi primer post en galería",
                "private": False,
                "file_0": SimpleUploadedFile(
                    "test.gif",
                    image_file.read(),
                    content_type="image/gif"
                ),
                "file_1": SimpleUploadedFile(
                    "audio.mp3",
                    audio_file.read(),
                    content_type="audio/mpeg"
                ),
            }

            url = reverse("gallery-list-create")
            response = self.client.post(url, payload, format="multipart")

        if (response.status_code != status.HTTP_201_CREATED):
            print("❌ ERROR al crear post de galería:", response.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["caption"], "Mi primer post en galería")

    def test_edit_gallery_post(self):
        """
        PUT => actualización completa. De nuevo enviamos 'media_file' y 'audio_file'
        porque el servidor los marca como required.
        """
        section = ProfileSection.objects.create(
            profile=self.profile,
            name="Galería",
            type="gallery"
        )
        post = GalleryPost.objects.create(
            section=section,
            caption="Original"
        )

        with tempfile.NamedTemporaryFile(suffix=".jpg") as image_file, \
             tempfile.NamedTemporaryFile(suffix=".mp3") as audio_file:

            image_file.write(VALID_IMAGE_DATA)
            image_file.seek(0)
            audio_file.write(b"updated audio data")
            audio_file.seek(0)

            payload = {
                "section": str(section.id),
                "caption": "Editado",
                "private": True,
                "file_0": SimpleUploadedFile(
                    "updated.gif",
                    image_file.read(),
                    content_type="image/gif"
                ),
                "file_1": SimpleUploadedFile(
                    "updated.mp3",
                    audio_file.read(),
                    content_type="audio/mpeg"
                ),
            }

            url = reverse("gallery-detail", args=[post.id])
            response = self.client.put(url, payload, format="multipart")

        if (response.status_code != status.HTTP_200_OK):
            print("❌ ERROR al editar post de galería:", response.data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["caption"], "Editado")
        self.assertTrue(response.data["private"])

    def test_delete_gallery_post(self):
        section = ProfileSection.objects.create(
            profile=self.profile,
            name="Galería",
            type="gallery"
        )
        post = GalleryPost.objects.create(
            section=section
        )
        url = reverse("gallery-detail", args=[post.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    #
    # -------- EPISODIOS (Episode) --------
    #
    def test_create_episode_post(self):
        """
        Crea un Episode enviando cover_image (imagen válida) y audio_file (obligatorios).
        """
        section = ProfileSection.objects.create(
            profile=self.profile,
            name="Podcast",
            type="episode"
        )

        with tempfile.NamedTemporaryFile(suffix=".mp3") as audio_file, \
             tempfile.NamedTemporaryFile(suffix=".jpg") as cover_file:

            audio_file.write(b"fake audio data")
            audio_file.seek(0)

            # Usamos datos válidos de imagen
            cover_file.write(VALID_IMAGE_DATA)
            cover_file.seek(0)

            payload = {
                "section": str(section.id),
                "title": "Episodio 1",
                "audio_file": SimpleUploadedFile(
                    "audio.mp3",
                    audio_file.read(),
                    content_type="audio/mpeg"
                ),
                "cover_image": SimpleUploadedFile(
                    "cover.gif",
                    cover_file.read(),
                    content_type="image/gif"
                ),
                "description": "Episodio 1",
                "private": False
            }

            url = reverse("episode-list-create")
            response = self.client.post(url, payload, format="multipart")

        if (response.status_code != status.HTTP_201_CREATED):
            print("❌ ERROR al crear episodio:", response.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["description"], "Episodio 1")

    def test_edit_episode(self):
        """
        Actualiza un Episode con PUT.
        cover_image y audio_file vuelven a ser obligatorios.
        """
        section = ProfileSection.objects.create(
            profile=self.profile,
            name="Podcast",
            type="episode"
        )
        episode = Episode.objects.create(
            section=section,
            description="Viejo",
            audio_file="episodes/audio/old.mp3",
            cover_image="episodes/covers/old.jpg"
        )

        with tempfile.NamedTemporaryFile(suffix=".mp3") as audio_file, \
             tempfile.NamedTemporaryFile(suffix=".jpg") as cover_file:

            audio_file.write(b"updated audio")
            audio_file.seek(0)
            cover_file.write(VALID_IMAGE_DATA)
            cover_file.seek(0)

            payload = {
                "section": str(section.id),
                "title": "Nuevo",
                "audio_file": SimpleUploadedFile(
                    "audio_new.mp3",
                    audio_file.read(),
                    content_type="audio/mpeg"
                ),
                "cover_image": SimpleUploadedFile(
                    "cover_new.gif",
                    cover_file.read(),
                    content_type="image/gif"
                ),
                "description": "Nuevo",
                "private": False
            }

            url = reverse("episode-detail", args=[episode.id])
            response = self.client.put(url, payload, format="multipart")

        if (response.status_code != status.HTTP_200_OK):
            print("❌ ERROR al editar episodio:", response.data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["description"], "Nuevo")

    def test_delete_episode(self):
        section = ProfileSection.objects.create(
            profile=self.profile,
            name="Podcast",
            type="episode"
        )
        episode = Episode.objects.create(section=section)
        url = reverse("episode-detail", args=[episode.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)