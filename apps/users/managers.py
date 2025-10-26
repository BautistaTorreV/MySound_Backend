from datetime import timedelta
import uuid
from django.db import models
from django.db.models import Q
from django.contrib.auth.models import BaseUserManager
from django.utils import timezone

from django.apps import apps


# -------------------------- #
#       USER MANAGER         #
# -------------------------- #
class UserManager(BaseUserManager):

    def create_user(self, email, username, password=None):
        if not email:
            raise ValueError("El usuario debe tener un email válido")
        email = self.normalize_email(email)
        user = self.model(email=email, username=username)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username, password):
        
        user = self.create_user(email, username, password)

        from apps.users.models import Role  

        admin_role, _ = Role.objects.get_or_create(
            name="admin",
            defaults={"description": "Administrador del sistema"}
        )

        user.role = admin_role
        user.is_superuser = True  
        user.save(using=self._db)
        return user

    def get_active_users(self):
        return self.filter(is_active=True)

    def get_banned_users(self):
        return self.filter(bans__is_permanent=True) | self.filter(bans__end_date__gt=timezone.now())

    def get_users_by_role(self, role_name):
        return self.filter(role__name=role_name)

    def get_users_with_permission(self, perm):
        return self.filter(role__permissions__has_key=perm)

    def search_users(self, query):
        return self.filter(models.Q(username__icontains=query) | models.Q(email__icontains=query))


# -------------------------- #
#    USER PROFILE MANAGER   #
# -------------------------- #
class UserProfileManager(models.Manager):
    
    def get_profile_by_user(self, user):
        return self.filter(user=user).first()

    def search_profiles(self, query):
        return self.filter(
            models.Q(bio__icontains=query) | models.Q(social_links__icontains=query)
        )


# -------------------------- #
#      ROLE MANAGER         #
# -------------------------- #
class RoleManager(models.Manager):

    def get_role_by_name(self, name):
        return self.filter(name=name).first()

    def get_roles_with_permission(self, perm):
        return self.filter(permissions__has_key=perm)


# -------------------------- #
#       BAN MANAGER         #
# -------------------------- #
class BanManager(models.Manager):
    
    def get_active_bans(self):
        """Obtiene baneos permanentes o baneos con fecha de finalización en el futuro"""
        return self.filter(Q(is_permanent=True) | Q(end_date__isnull=False, end_date__gt=timezone.now()))

    def is_user_banned(self, user):
        """Verifica si el usuario tiene baneos activos"""
        return user.bans.filter(Q(is_permanent=True) | Q(end_date__isnull=False, end_date__gt=timezone.now())).exists()

# -------------------------- #
#      API KEY MANAGER      #
# -------------------------- #
class APIKeyManager(models.Manager):
    
    def get_active_keys(self, user):
        return self.filter(user=user, is_active=True)

    def revoke_key(self, key):
        key.is_active = False
        key.save()


# -------------------------- #
#      SESSION MANAGER      #
# -------------------------- #
class SessionManager(models.Manager):
    
    def get_active_sessions(self, user):
        return self.filter(user=user, expires_at__gt=timezone.now())

    def invalidate_session(self, session):
        session.expires_at = timezone.now()
        session.save()

    def invalidate_all_sessions(self, user):
        self.filter(user=user, expires_at__gt=timezone.now()).update(expires_at=timezone.now())


# -------------------------- #
#      AUDIT LOG MANAGER    #
# -------------------------- #
class AuditLogManager(models.Manager):
    
    def log_action(self, user, action, ip_address, user_agent):
        return self.create(user=user, action=action, ip_address=ip_address, user_agent=user_agent)

    def get_logs_for_user(self, user):
        return self.filter(user=user)

    def get_logs_by_action(self, action):
        return self.filter(action=action)


# -------------------------- #
#  PASSWORD RESET MANAGER   #
# -------------------------- #
class PasswordResetTokenManager(models.Manager):

    def get_valid_reset_tokens(self, user):
        return self.filter(user=user, expires_at__gt=timezone.now())

    def invalidate_reset_token(self, token):
        token.expires_at = timezone.now()
        token.save()

    def generate_reset_token(self, user):
     return self.create(
        user=user,
        token=uuid.uuid4().hex,
        expires_at=timezone.now() + timedelta(hours=1)
    )