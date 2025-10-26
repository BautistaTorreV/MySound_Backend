from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, UserProfile, Role, Ban, APIKey, Session, AuditLog
from .models import ProfileSection, GalleryPost, Episode

# -------------------------- #
#        USER ADMIN         #
# -------------------------- #
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, UserProfile, Role, Ban, APIKey, Session, AuditLog


# -------------------------- #
#        USER ADMIN         #
# -------------------------- #
@admin.register(User)
class UserAdmin(BaseUserAdmin):
    
    list_display = ("email", "username", "role", "is_active", "date_joined") 
    list_filter = ("is_active", "role")  
    search_fields = ("email", "username")
    ordering = ("-date_joined",)
    readonly_fields = ("date_joined", "last_login")

    fieldsets = (
        ("Información Personal", {"fields": ("email", "username", "password")}),
        ("Permisos", {"fields": ("role", "is_active", "is_superuser")}),  
        ("Fechas Importantes", {"fields": ("date_joined", "last_login")}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "username", "password1", "password2"),
        }),
    )

    actions = ["activar_usuarios", "desactivar_usuarios"]

    def activar_usuarios(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, "Usuarios activados correctamente.")
    activar_usuarios.short_description = "Activar usuarios seleccionados"

    def desactivar_usuarios(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, "Usuarios desactivados correctamente.")
    desactivar_usuarios.short_description = "Desactivar usuarios seleccionados"

# -------------------------- #
#    USER PROFILE ADMIN     #
# -------------------------- #
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    
    list_display = ("user", "bio", "date_of_birth")
    search_fields = ("user__email", "user__username")
    list_filter = ("date_of_birth",)


# -------------------------- #
#        ROLE ADMIN         #
# -------------------------- #
@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    
    list_display = ("name", "description")
    search_fields = ("name",)


# -------------------------- #
#        BAN ADMIN          #
# -------------------------- #
@admin.register(Ban)
class BanAdmin(admin.ModelAdmin):
    
    list_display = ("reason", "banned_by", "start_date", "end_date", "is_permanent")
    search_fields = ("user__email", "user__username", "banned_by__email")
    list_filter = ("is_permanent", "start_date", "end_date")
    actions = ["desbanear_usuarios"]

    def desbanear_usuarios(self, request, queryset):
        queryset.delete()
        self.message_user(request, "Baneos eliminados correctamente.")
    desbanear_usuarios.short_description = "Eliminar baneos seleccionados"


# -------------------------- #
#      API KEY ADMIN        #
# -------------------------- #
@admin.register(APIKey)
class APIKeyAdmin(admin.ModelAdmin):
    
    list_display = ("key", "created_at", "expires_at", "is_active")
    search_fields = ("user__email", "user__username", "key")
    list_filter = ("is_active", "created_at")
    actions = ["revocar_api_keys"]

    def revocar_api_keys(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, "API Keys revocadas correctamente.")
    revocar_api_keys.short_description = "Revocar API Keys seleccionadas"


# -------------------------- #
#      SESSION ADMIN        #
# -------------------------- #
@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    
    list_display = ("user", "device_info", "ip_address", "created_at", "expires_at")
    search_fields = ("user__email", "user__username", "ip_address")
    list_filter = ("created_at", "expires_at")


# -------------------------- #
#      AUDIT LOG ADMIN      #
# -------------------------- #
@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    
    list_display = ("user", "action", "ip_address", "user_agent", "timestamp")
    search_fields = ("user__email", "user__username", "action", "ip_address")
    list_filter = ("timestamp", "action")


# -------------------------- #
#   PROFILE SECTION ADMIN    #
# -------------------------- #
@admin.register(ProfileSection)
class ProfileSectionAdmin(admin.ModelAdmin):
    list_display = ("name", "type", "is_default_me", "profile")
    search_fields = ("name", "profile__user__username", "profile__user__email")
    list_filter = ("type", "is_default_me")


# -------------------------- #
#   GALLERY POST ADMIN       #
# -------------------------- #
@admin.register(GalleryPost)
class GalleryPostAdmin(admin.ModelAdmin):
    list_display = ("id", "section", "created_at", "private", "caption")
    search_fields = ("caption", "section__name", "section__profile__user__username")
    list_filter = ("private", "created_at")


# -------------------------- #
#      EPISODE ADMIN         #
# -------------------------- #
@admin.register(Episode)
class EpisodeAdmin(admin.ModelAdmin):
    list_display = ("id", "section", "created_at", "private")
    search_fields = ("description", "section__name", "section__profile__user__username")
    list_filter = ("private", "created_at")