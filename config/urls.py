from django.contrib import admin
from django.http import JsonResponse
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView


def home_view(request):
    return JsonResponse({"message": "Bienvenido a la API de MySound"}, status=200)



urlpatterns = [
    
    path("admin/", admin.site.urls),

    
    path("api/users/", include("apps.users.urls")),
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"), 
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),       
    path("api/streams/", include("apps.streams.urls")),   
    path("api/chat/", include("apps.chat.urls")),         
    path("", home_view),
    
]


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)