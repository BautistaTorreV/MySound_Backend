from django.urls import path
from .views import (
    # Autenticación
    AuditLogView, LogActionView, RecentAuditLogView, RegisterView, LoginView, LogoutView, UserPreferencesView,
    
    # Usuarios
    UserProfileView, UserListView, UserDetailView,ProfileSectionViewSet, GalleryPostViewSet, EpisodeViewSet,
    
    # Baneos
    BanUserView, UserBanListView, RemoveBanView,
    
    # API Keys
    APIKeyListView, GenerateAPIKeyView, RevokeAPIKeyView,
    
    # Recuperación de contraseña
    PasswordResetRequestView, PasswordResetConfirmView
)

urlpatterns = [
    # ---------------------- #
    #       AUTENTICACIÓN    #
    # ---------------------- #
    path("register/", RegisterView.as_view(), name="user-register"),
    path("login/", LoginView.as_view(), name="user-login"),
    path("logout/", LogoutView.as_view(), name="user-logout"),
    
    # ---------------------- #
    #       USUARIOS         #
    # ---------------------- #
    path("me/", UserProfileView.as_view(), name="user-profile"),  # Esta debe ser la primera ruta de usuarios
    path("preferences/", UserPreferencesView.as_view(), name="user-preferences"),
    path("<uuid:user_id>/", UserDetailView.as_view(), name="user-detail"),
    path("", UserListView.as_view(), name="user-list"),  

    # ---------------------- #
    #       BANEOS           #
    # ---------------------- #
    path("<uuid:user_id>/ban/", BanUserView.as_view(), name="user-ban"),  
    path("<uuid:user_id>/bans/", UserBanListView.as_view(), name="user-ban-list"),  
    path("ban/<uuid:ban_id>/", RemoveBanView.as_view(), name="user-unban"),
    
    # ---------------------- #
    #       API KEYS         #
    # ---------------------- #
    path("api-keys/", APIKeyListView.as_view(), name="api-key-list"),  
    path("api-keys/create/", GenerateAPIKeyView.as_view(), name="api-key-create"),  
    path("api-keys/revoke/<uuid:api_key_id>/", RevokeAPIKeyView.as_view(), name="api-key-revoke"),  
    
    # ---------------------- #
    #   RECUPERACIÓN PASSWORD #
    # ---------------------- #
    path("reset-password/", PasswordResetRequestView.as_view(), name="password-reset-request"),  
    path("reset-password/confirm/", PasswordResetConfirmView.as_view(), name="password-reset-confirm"), 

     # ---------------------- #
    #        AUDITORIA       #
    # ---------------------- #
    path("audit/log/", LogActionView.as_view(), name="audit-log-create"),  # ✅ Registrar acción
    path("audit/logs/", RecentAuditLogView.as_view(), name="audit-log-list"),  # ✅ Últimas acciones
    path("audit/logs/<uuid:user_id>/", AuditLogView.as_view(), name="audit-log-user"),

        # ---------------------- #
    #     PROFILE SECTIONS   #
    # ---------------------- #
    path("sections/", ProfileSectionViewSet.as_view({"get": "list", "post": "create"}), name="section-list-create"),
    path("sections/<uuid:pk>/", ProfileSectionViewSet.as_view({"get": "retrieve", "put": "update", "delete": "destroy"}), name="section-detail"),


    # ---------------------- #
    #     GALLERY POSTS      #
    # ---------------------- #
    path("gallery/", GalleryPostViewSet.as_view({"get": "list", "post": "create"}), name="gallery-list-create"),
    path("gallery/<uuid:pk>/", GalleryPostViewSet.as_view({"get": "retrieve", "put": "update", "delete": "destroy"}), name="gallery-detail"),


    # ---------------------- #
    #        EPISODES        #
    # ---------------------- #
    path("episodes/", EpisodeViewSet.as_view({"get": "list", "post": "create"}), name="episode-list-create"),
    path("episodes/<uuid:pk>/", EpisodeViewSet.as_view({"get": "retrieve", "put": "update", "delete": "destroy"}), name="episode-detail"), 
]