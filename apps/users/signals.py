from django.db.models.signals import post_save, pre_delete, post_delete
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.utils.timezone import now
from .models import User, UserProfile, AuditLog, Ban, APIKey, Session
from apps.common.utils import get_client_ip  
from django.db.models.signals import m2m_changed
from apps.streams.models import Stream, StreamConfig, StreamStats
from .models import ProfileSection

# -------------------------- #
#  CREACIÓN AUTOMÁTICA DE PERFIL  #
# -------------------------- #
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)  
        AuditLog.objects.create(
            user=instance,
            action="Perfil creado automáticamente",
            ip_address="127.0.0.1",
            user_agent="Django System"
        )

@receiver(post_save, sender=User)
def create_user_stream(sender, instance, created, **kwargs):
    if created: 
        Stream.objects.create(host=instance)

# -------------------------- #
#  ACTUALIZACIÓN DE PERFIL   #
# -------------------------- #
@receiver(post_save, sender=User)
def update_user_profile(sender, instance, **kwargs):
    profile = UserProfile.objects.filter(user=instance).first()
    if profile:
        profile.save()
        AuditLog.objects.create(
            user=instance,
            action="Perfil actualizado",
            ip_address="127.0.0.1",  
            user_agent="Django System"
        )

# -------------------------- #
#CREAR SECCION PREDETERMINADA  #
# -------------------------- #
@receiver(post_save, sender=UserProfile)
def create_default_me_section(sender, instance, created, **kwargs):
    if created:
        if not instance.sections.filter(is_default_me=True).exists():
            ProfileSection.objects.create(
                profile=instance,
                name="Me",
                type="gallery",
                is_default_me=True
            )

# -------------------------- #
#  REGISTRAR LOGIN DEL USUARIO  #
# -------------------------- #
@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    user.last_login = now()
    user.save()
    AuditLog.objects.create(
        user=user,
        action="Inicio de sesión exitoso",
        ip_address=get_client_ip(request),  
        user_agent=request.META.get("HTTP_USER_AGENT", "Desconocido")
    )

# -------------------------- #
#  REGISTRAR LOGOUT DEL USUARIO  #
# -------------------------- #
@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    AuditLog.objects.create(
        user=user,
        action="Cierre de sesión exitoso",
        ip_address=get_client_ip(request),  
        user_agent=request.META.get("HTTP_USER_AGENT", "Desconocido")
    )

# -------------------------- #
#  BLOQUEO DE USUARIO AL BANEARLO  #
# -------------------------- #
@receiver(m2m_changed, sender=User.bans.through)
def deactivate_banned_user(sender, instance, action, **kwargs):
    if action == "post_add":  
        instance.is_active = False
        instance.save()
        AuditLog.objects.create(
            user=instance,
            action="Usuario baneado",
            ip_address="127.0.0.1",
            user_agent="Django System"
        )

# -------------------------- #
#  REACTIVAR USUARIO AL DESBANEARLO  #
# -------------------------- #
@receiver(m2m_changed, sender=User.bans.through)
def reactivate_unbanned_user(sender, instance, action, **kwargs):
    if action == "post_remove": 
        if not instance.bans.exists():  
            instance.is_active = True
            instance.save()
            AuditLog.objects.create(
                user=instance,
                action="Usuario desbaneado",
                ip_address="127.0.0.1",
                user_agent="Django System"
            )

# -------------------------- #
#  ELIMINAR SESIONES AL ELIMINAR UN USUARIO  #
# -------------------------- #
@receiver(pre_delete, sender=User)
def delete_user_sessions(sender, instance, **kwargs):
    user_id = instance.id  
    Session.objects.filter(user=instance).delete()
    AuditLog.objects.create(
        user_id=None,  
        stored_user_id=user_id,
        action="Sesiones eliminadas tras la eliminación del usuario",
        ip_address="127.0.0.1",
        user_agent="Django System"
    )

# -------------------------- #
#  REVOCAR API KEYS AL ELIMINAR UN USUARIO  #
# -------------------------- #
@receiver(pre_delete, sender=User)
def revoke_api_keys_before_user_delete(sender, instance, **kwargs):
    user_id = instance.id  
    api_keys = list(instance.api_keys.all())  
    if api_keys:
        for api_key in api_keys:
            api_key.is_active = False
            api_key.save()
        AuditLog.objects.create(
            user_id=None,  
            stored_user_id=user_id,
            action="API Keys revocadas tras la eliminación del usuario",
            ip_address="127.0.0.1",
            user_agent="Django System"
        )

# -------------------------- #
#  REGISTRO DE CAMBIO DE CONTRASEÑA  #
# -------------------------- #
@receiver(pre_save, sender=User)
def log_password_change(sender, instance, **kwargs):
    if instance.pk:  
        try:
            old_password = User.objects.get(pk=instance.pk).password
        except User.DoesNotExist:
            return  
        if instance.password != old_password:  
            AuditLog.objects.create(
                user=instance,
                action="Cambio de contraseña",
                ip_address="127.0.0.1",
                user_agent="Django System"
            )