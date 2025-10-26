import uuid
import secrets
import datetime
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.timezone import now
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
import jwt
import datetime 
from apps.users.managers import (
    UserManager,
    UserProfileManager,
    RoleManager,
    BanManager,
    APIKeyManager,
    SessionManager,
    AuditLogManager,
    PasswordResetTokenManager
)
from rest_framework_simplejwt.tokens import RefreshToken
from apps.common.utils import get_static_url

# ------------------------- #
#       USER MODEL         #
# ------------------------- #
class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(auto_now_add=True)
    role = models.ForeignKey("Role", on_delete=models.SET_NULL, null=True, blank=True)
    preferences = models.OneToOneField("UserPreferences", on_delete=models.CASCADE, related_name="user_preferences", null=True, blank=True)
    bans = models.ManyToManyField("Ban", blank=True)
    api_keys = models.ManyToManyField("APIKey", blank=True)

    objects = UserManager()  

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def authenticate(self, login: str, password: str) -> bool:
        """Autenticar usuario con username o email"""
        user = User.objects.filter(models.Q(email=login) | models.Q(username=login)).first()
        return bool(user) and user.check_password(password)

    def generate_jwt_token(self) -> str:
        refresh = RefreshToken.for_user(self)
        return str(refresh.access_token) 


    def __str__(self):
        return self.username 


# ------------------------- #
#       USER PROFILE       #
# ------------------------- #
class UserProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    bio = models.TextField(blank=True, null=True)
    profile_picture = models.URLField(blank=True, null=True)
    social_links = models.JSONField(default=dict, blank=True, null=True)
    date_of_birth = models.DateField(null=True, blank=True)
    objects = UserProfileManager()

    def update_profile(self, data: dict) -> None:
        for key, value in data.items():
            setattr(self, key, value)
        self.save()

    def get_profile_picture_url(self):
        if self.profile_picture:
            return self.profile_picture
        return get_static_url('dummy/profilepicture_default.png')


# ------------------------- #
#       SESIONES           #
# ------------------------- #
class Session(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    device_info = models.CharField(max_length=255, blank=True, null=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    objects = SessionManager() 

    def invalidate_session(self) -> None:
        self.is_active = False
        self.expires_at = now()
        self.save()


# ------------------------- #
#        ROLES             #
# ------------------------- #
class Role(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    permissions = models.JSONField(default=dict)
    objects = RoleManager()

    def assign_role(self, user) -> None:
        user.role = self
        user.save()


# ------------------------- #
#     BANEO DE USUARIOS    #
# ------------------------- #
class Ban(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reason = models.TextField()
    banned_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="banned_by")
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField(null=True, blank=True)
    is_permanent = models.BooleanField(default=False)
    objects = BanManager()

    from typing import Optional

    def ban_user(self, user, reason: str, duration: Optional[int] = None) -> None:
        self.user = user
        self.reason = reason
        self.end_date = now() + datetime.timedelta(days=duration) if duration else None
        self.is_permanent = duration is None
        self.save()
        user.bans.add(self)

    def unban_user(self, user) -> None:
        user.bans.remove(self)
        self.delete()


# ------------------------- #
#   USER PREFERENCES       #
# ------------------------- #
class UserPreferences(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="preferences_set")
    language = models.CharField(max_length=50, default="es")
    theme = models.CharField(max_length=20, default="light")
    notifications_enabled = models.BooleanField(default=True)
    privacy_level = models.CharField(max_length=20, default="public")

    def update_preferences(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)
        self.save()


# ------------------------- #
#       API KEYS           #
# ------------------------- #
class APIKey(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=255, unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    objects = APIKeyManager()

    def generate_key(self) -> str:
        self.key = secrets.token_urlsafe(32)
        self.is_active = True
        self.save()
        return self.key

    def revoke_key(self) -> None:
        self.is_active = False
        self.save()

    def is_valid(self) -> bool:
        if not self.is_active:
            return False
        if self.expires_at and self.expires_at < timezone.now():
            return False
        return True
    
    def save(self, *args, **kwargs):
        if not self.key:  
            self.key = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)


# ------------------------- #
#        AUDITORÍA         #
# ------------------------- #
class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    stored_user_id = models.UUIDField(null=True, blank=True)  
    action = models.CharField(max_length=255)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255)
    timestamp = models.DateTimeField(auto_now_add=True)
    objects = AuditLogManager()

    def save(self, *args, **kwargs):
        if self.user and not self.stored_user_id:
            self.stored_user_id = self.user.id  
        super().save(*args, **kwargs)

    @classmethod
    def get_logs_for_user(cls, user):
        return cls.objects.filter(user=user).order_by("-timestamp")

    @classmethod
    def get_recent_logs(cls, limit=10):
        return cls.objects.all().order_by("-timestamp")[:limit]

    def log_action(self, user, action, ip_address, user_agent) -> None:
        self.user = user
        self.action = action
        self.ip_address = ip_address
        self.user_agent = user_agent
        self.save()

    def __str__(self):
        return f"{self.timestamp} - {self.stored_user_id or 'None'}: {self.action}"

# ------------------------- #
#    RECUPERACIÓN PASSWORD #
# ------------------------- #
class PasswordResetToken(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("User", on_delete=models.CASCADE, related_name="password_reset_tokens")
    token = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    objects = PasswordResetTokenManager()

    def generate_reset_token(self) -> str:
        self.token = secrets.token_urlsafe(32)
        self.expires_at = timezone.now() + datetime.timedelta(hours=1)
        self.save()
        return self.token
    
    def validate_reset_token(self) -> bool:
        return timezone.now() < self.expires_at
    


# ------------------------- #
#     PROFILE SECTIONS     #
# ------------------------- #
class ProfileSection(models.Model):
    SECTION_TYPES = [
        ("gallery", "Galería"),
        ("episode", "Episodios"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey("UserProfile", on_delete=models.CASCADE, related_name="sections")
    name = models.CharField(max_length=50)
    is_default_me = models.BooleanField(default=False)
    type = models.CharField(max_length=10, choices=SECTION_TYPES)

    def get_posts(self):
        if self.type == "gallery":
            return self.gallery_posts.all()
        elif self.type == "episode":
            return self.episodes.all()
        return []

    def rename_section(self, new_name: str):
        if not self.is_default_me:
            self.name = new_name
            self.save()

    def delete_section(self):
        if not self.is_default_me:
            self.delete()


# ------------------------- #
#     POST (INTERFACE)     #
# ------------------------- #
class AbstractPost(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    section = models.ForeignKey('ProfileSection', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    private = models.BooleanField(default=False)

    class Meta:
        abstract = True

    def update_post(self, data: dict):
        for key, value in data.items():
            if hasattr(self, key):
                setattr(self, key, value)
        self.save()

    def delete_post(self):
        self.delete()


# ------------------------- #
#       GALLERY POST       #
# ------------------------- #
class GalleryContent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    post = models.ForeignKey('GalleryPost', on_delete=models.CASCADE, related_name='contents')
    content_type = models.CharField(max_length=10, choices=[
        ('image', 'Imagen'),
        ('video', 'Video'),
        ('audio', 'Audio')
    ])
    media_file = models.FileField(upload_to="gallery/media/")
    cover_image = models.ImageField(upload_to="gallery/covers/", null=True, blank=True)
    position = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['position']

    def is_video(self):
        return self.content_type == 'video' or (
            self.content_type == 'image' and 
            self.media_file.name.lower().endswith(('.mp4', '.mov'))
        )

    def get_cover_url(self):
        if self.content_type == 'audio':
            if self.cover_image:
                return self.cover_image.url
            return '/static/images/default.png'
        return self.media_file.url if self.media_file else None

class GalleryPost(AbstractPost):
    section = models.ForeignKey('ProfileSection', on_delete=models.CASCADE, related_name='gallery_posts')
    caption = models.TextField(blank=True)

    def add_content(self, media_file, content_type, position=None, cover_image=None):
        if position is None:
            last_position = self.contents.aggregate(models.Max('position'))['position__max']
            position = (last_position or 0) + 1

        content = self.contents.create(
            media_file=media_file,
            content_type=content_type,
            position=position,
            cover_image=cover_image if content_type == 'audio' else None
        )
        return content

    def reorder_content(self, content_id, new_position):
        content = self.contents.get(id=content_id)
        old_position = content.position

        if new_position == old_position:
            return

        if new_position > old_position:
            self.contents.filter(
                position__gt=old_position,
                position__lte=new_position
            ).update(position=models.F('position') - 1)
        else:
            self.contents.filter(
                position__gte=new_position,
                position__lt=old_position
            ).update(position=models.F('position') + 1)

        content.position = new_position
        content.save()

    def get_ordered_contents(self):
        contents = self.contents.all().order_by('position')
        positions = list(contents.values_list('position', flat=True))

        if positions and (None in positions or len(positions) != len(set(positions))):
            for index, content in enumerate(contents, start=1):
                if content.position != index:
                    content.position = index
                    content.save()

            contents = self.contents.all().order_by('position')
        return contents


# ------------------------- #
#         EPISODE          #
# ------------------------- #
class Episode(AbstractPost):
    section = models.ForeignKey('ProfileSection', on_delete=models.CASCADE, related_name='episodes')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    audio_file = models.FileField(upload_to="episodes/audio/")
    cover_image = models.ImageField(upload_to="episodes/covers/", blank=True, null=True)

    def play_episode(self):
        return self.audio_file.url

    def get_duration(self):
        return None
        
    def get_cover_url(self):
        if self.cover_image:
            return self.cover_image.url
        return '/static/images/default.png'

