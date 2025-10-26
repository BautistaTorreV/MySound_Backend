#!/usr/bin/env python
"""
Puebla la base de datos con:
- 2 usuarios de prueba (si no existen)
- Perfil completo (bio, foto, links)
- 3 secciones por usuario  ⤵
    · “Me”      (default, vacía)
    · “Gallery” (con 2 posts de imagen)
    · “Podcast” (episodios con cover + audio)
"""

import os, django, uuid, random, pathlib
from django.core.files.base import ContentFile
from django.utils import timezone

# --- preparar Django -----------------
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")
django.setup()

from apps.users.models import (
    User, UserProfile, ProfileSection,
    GalleryPost, GalleryContent, Episode
)

# Sección: helpers
PROJECT_DIR = pathlib.Path(__file__).resolve().parent
DUMMY_IMG   = (PROJECT_DIR / "dummy" / "image.jpg").read_bytes()
DUMMY_COVER = (PROJECT_DIR / "dummy" / "cover.jpg").read_bytes()
DUMMY_AUDIO = (PROJECT_DIR / "dummy" / "audio.mp3").read_bytes()

def random_caption():
    return random.choice(
        ["My first post", "Random shot", "Having fun 🎶", "New episode!"]
    )

# Sección: seed
def create_users():
    base = [
        ("testuser1", "test1@example.com"),
        ("testuser2", "test2@example.com"),
    ]
    users = []

    for uname, email in base:
        user, created = User.objects.get_or_create(
            username=uname,
            defaults={"email": email}
        )
        if created:
            user.set_password("testpassword123")
            user.save()
            print(f"✅  creado {uname}")
        else:
            print(f"⏩  ya existe {uname}")
        users.append(user)
    return users


def build_profile(user: User):
    profile, _ = UserProfile.objects.get_or_create(
        user=user,
        defaults={
            "bio"            : "This is a demo bio for " + user.username,
            "profile_picture": "https://placekitten.com/300/300",
            "social_links"   : {"instagram": "https://ig.com/"+user.username}
        },
    )
    return profile


def create_sections(profile: UserProfile):
    gallery   = ProfileSection.objects.get_or_create(
        profile=profile, name="Gallery", type="gallery")[0]
    podcast   = ProfileSection.objects.get_or_create(
        profile=profile, name="Podcast", type="episode")[0]
    me        = ProfileSection.objects.get_or_create(
        profile=profile, name="Me",      type="gallery", is_default_me=True)[0]
    return gallery, podcast, me


def seed_posts(gallery: ProfileSection, podcast: ProfileSection):
    captions = ["My first post", "Random shot"]
    for i in range(2):
        post = GalleryPost.objects.create(
            section=gallery,
            caption=captions[i],
        )
        
        for j in range(2):
            GalleryContent.objects.create(
                post=post,
                content_type='image',
                media_file=ContentFile(DUMMY_IMG, name=f"img_{uuid.uuid4()}.jpg"),
                position=j+1,
                caption=f"Content {j+1} for {post.caption}"
            )
    
    mixed_post = GalleryPost.objects.create(
        section=gallery,
        caption="My mixed media post 🎵",
    )
    
    GalleryContent.objects.create(
        post=mixed_post,
        content_type='image',
        media_file=ContentFile(DUMMY_IMG, name=f"img_{uuid.uuid4()}.jpg"),
        position=1,
        caption="Visual content"
    )
    
    GalleryContent.objects.create(
        post=mixed_post,
        content_type='audio',
        media_file=ContentFile(DUMMY_AUDIO, name=f"audio_{uuid.uuid4()}.mp3"),
        position=2,
        caption="Audio content"
    )

    Episode.objects.get_or_create(
        section=podcast,
        description="Pilot episode",
        defaults={
            "cover_image": ContentFile(DUMMY_COVER, name=f"cover_{uuid.uuid4()}.jpg"),
            "audio_file" : ContentFile(DUMMY_AUDIO,  name=f"audio_{uuid.uuid4()}.mp3"),
            "private": False
        }
    )


# Sección: main
def run():
    print("\n⚙️  Poblando base de datos…\n")
    for user in create_users():
        profile         = build_profile(user)
        gallery, podcast, _ = create_sections(profile)
        seed_posts(gallery, podcast)

    print("\n✅  Datos de prueba completados.\n")


if __name__ == "__main__":
    run()