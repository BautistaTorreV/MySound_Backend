from datetime import timedelta
from django.forms import ValidationError
from django.utils import timezone
import uuid
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import get_object_or_404
from .models import (
    User, Ban, APIKey, PasswordResetToken, 
    UserPreferences, UserProfile, Role, AuditLog,
    ProfileSection, GalleryPost, Episode
)
from .serializers import (
    PasswordResetConfirmSerializer, PasswordResetRequestSerializer, 
    UserSerializer, UserRegisterSerializer, UserLoginSerializer,
    UserProfileSerializer, BanSerializer, APIKeySerializer, 
    PasswordResetTokenSerializer, UserPreferencesSerializer,
    AuditLogSerializer, ProfileSectionSerializer, 
    GalleryPostSerializer, EpisodeSerializer
)
from .permissions import (
    CanBanUsers, CanManageAPIKeys, CanEditProfiles, 
    IsNotBanned, CanViewAuditLogs
)
from rest_framework.authtoken.models import Token
from rest_framework_simplejwt.tokens import RefreshToken
from django.core.mail import send_mail
from django.conf import settings
from unittest.mock import MagicMock
from django.core.mail import send_mail
from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import ProfileSection, GalleryPost, Episode
from .serializers import ProfileSectionSerializer, GalleryPostSerializer, EpisodeSerializer

# -------------------------- #
#      REGISTRO & LOGIN      #
# -------------------------- #
from rest_framework.authtoken.models import Token

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()  

            
            token, _ = Token.objects.get_or_create(user=user)

            
            return Response({
                "message": "Usuario creado exitosamente",
                "user": UserSerializer(user).data,
                "token": token.key
            }, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data
            refresh = RefreshToken.for_user(user)
            
            return Response(
                {
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                    "user": {
                        "id": str(user.id),
                        "username": user.username,
                        "email": user.email,
                        "role": user.role.name if user.role else None
                    }
                },
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response({"message": "Sesión cerrada exitosamente"}, status=status.HTTP_200_OK)

# -------------------------- #
#         USUARIOS           #
# -------------------------- #

class UserProfileView(APIView):
    permission_classes = [IsAuthenticated, IsNotBanned]

    def get(self, request):
        # Verificar autenticación explícitamente
        user = request.user
        if not user or not user.is_authenticated or user.is_anonymous or not getattr(user, 'id', None):
            return Response({'detail': 'Authentication credentials were not provided.'}, status=status.HTTP_401_UNAUTHORIZED)
        # Solo permitir perfiles para usuarios válidos
        if not user.id or str(user.id) == "":
            return Response({'detail': 'Invalid user.'}, status=status.HTTP_401_UNAUTHORIZED)
        profile, created = UserProfile.objects.get_or_create(user=user)
        serializer = UserProfileSerializer(profile)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request):
        profile, created = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileSerializer(profile, data=request.data, partial=True)
        
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UserListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.role or request.user.role.name != "admin":
            return Response({"error": "No tienes permisos"}, status=status.HTTP_403_FORBIDDEN)

        users = User.objects.get_active_users()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UserDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        user = get_object_or_404(User, id=user_id)
        serializer = UserSerializer(user)
        return Response(serializer.data, status=status.HTTP_200_OK)


# -------------------------- #
#         BANEOS             #
# -------------------------- #

class BanUserView(APIView):
    permission_classes = [CanBanUsers]

    def post(self, request, user_id):
        user = get_object_or_404(User, id=user_id)
        serializer = BanSerializer(data=request.data)
        if serializer.is_valid():
            # ✅ Se usa end_date en lugar de duration
            end_date = serializer.validated_data.get("end_date", None)
            is_permanent = serializer.validated_data.get("is_permanent", end_date is None)

            ban = Ban.objects.create(
                banned_by=request.user,
                reason=serializer.validated_data["reason"],
                end_date=end_date,
                is_permanent=is_permanent
            )

            user.bans.add(ban)  # ✅ Asociar el baneo al usuario

            return Response({"message": "Usuario baneado", "ban_id": ban.id}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UserBanListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        user = get_object_or_404(User, id=user_id)
        
        
        bans = Ban.objects.get_active_bans().filter(user=user)
        
        serializer = BanSerializer(bans, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

class RemoveBanView(APIView):
    permission_classes = [CanBanUsers]

    def delete(self, request, ban_id):
     ban = get_object_or_404(Ban, id=ban_id, banned_by=request.user)
     ban.delete()
     return Response({"message": "Baneo eliminado"}, status=status.HTTP_204_NO_CONTENT)
# -------------------------- #
#         API KEYS           #
# -------------------------- #

class APIKeyListView(APIView):
    permission_classes = [CanManageAPIKeys]

    def get(self, request):
        api_keys = APIKey.objects.get_active_keys(request.user)
        serializer = APIKeySerializer(api_keys, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    

    def post(self, request):
       
        api_key = APIKey.objects.create(user=request.user)
        api_key.generate_key()
        serializer = APIKeySerializer(api_key)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class GenerateAPIKeyView(APIView):
    permission_classes = [CanManageAPIKeys]

    def post(self, request):
        api_key = APIKey()
        api_key.generate_key()  
        serializer = APIKeySerializer(api_key)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class RevokeAPIKeyView(APIView):
    permission_classes = [CanManageAPIKeys]

    def delete(self, request, api_key_id):
        api_key = get_object_or_404(APIKey, id=api_key_id, user=request.user)
        api_key.is_active = False
        api_key.save()
        return Response({"message": "API Key revocada"}, status=status.HTTP_204_NO_CONTENT)


# -------------------------- #
#  RECUPERACIÓN DE CONTRASEÑA #
# -------------------------- #


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data["email"]
            try:
                user = User.objects.get(email=email)  
            except User.DoesNotExist:
                print("❌ ERROR: El usuario no existe en la base de datos.")
                return Response({"error": "Usuario no encontrado"}, status=status.HTTP_400_BAD_REQUEST)

            reset_token = PasswordResetToken(user=user)
            token = reset_token.generate_reset_token()

            print(f"✅ Token generado: {token}")  # Debugging

            # ✅ Verificar si send_mail se ejecuta
            send_mail(
                subject="Restablecimiento de contraseña",
                message=f"Token de recuperación: {token}",
                from_email="no-reply@mysound.com",
                recipient_list=[user.email],
                fail_silently=False,  # Si hay errores, los mostrará
            )

            print("✅ send_mail() se ejecutó correctamente")  # Debugging

            return Response({"message": "Se ha enviado un correo para restablecer la contraseña."}, status=status.HTTP_201_CREATED)
        
        print(f"❌ ERROR: Serializer inválido -> {serializer.errors}")  # Debugging
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data["user"]
            token = serializer.validated_data["token"]
            user.set_password(serializer.validated_data["new_password"])
            user.save()
            PasswordResetToken.objects.filter(token=token).delete()
            return Response({"message": "Contraseña restablecida"}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

    def verify_token(self, token):
        
        try:
            reset_token = PasswordResetToken.objects.get(token=token)
            if (reset_token.expires_at < timezone.now()):
                raise ValidationError("Token expirado")
            return reset_token.user
        except PasswordResetToken.DoesNotExist:
            raise ValidationError("Token inválido")
        

class UserPreferencesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        
        preferences, _ = UserPreferences.objects.get_or_create(user=request.user)
        serializer = UserPreferencesSerializer(preferences)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request):
        
        preferences, _ = UserPreferences.objects.get_or_create(user=request.user)
        serializer = UserPreferencesSerializer(preferences, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

  


# -------------------------- #
#   REGISTRAR ACCIÓN AUDITORÍA
# -------------------------- #
class LogActionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        
        serializer = AuditLogSerializer(data=request.data)
        if serializer.is_valid():
            audit_log = serializer.save(user=request.user)
            return Response(
                {"message": "Acción registrada", "log_id": audit_log.id},
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# -------------------------- #
#   CONSULTAR AUDITORÍA DE UN USUARIO
# -------------------------- #
class AuditLogView(APIView):
    permission_classes = [IsAuthenticated, CanViewAuditLogs]

    def get(self, request, user_id):
        
        user = get_object_or_404(User, id=user_id)
        logs = AuditLog.get_logs_for_user(user)
        serializer = AuditLogSerializer(logs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


# -------------------------- #
#   CONSULTAR ÚLTIMAS ACCIONES
# -------------------------- #
class RecentAuditLogView(APIView):
    permission_classes = [IsAuthenticated, CanViewAuditLogs]

    def get(self, request):
        
        logs = AuditLog.get_recent_logs()
        serializer = AuditLogSerializer(logs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
# -------------------------- #
#   PROFILE SECTION VIEWS   #
# -------------------------- #
class ProfileSectionViewSet(viewsets.ModelViewSet):
    queryset = ProfileSection.objects.all()
    serializer_class = ProfileSectionSerializer
    permission_classes = [IsAuthenticated, IsNotBanned]

    def get_queryset(self):
        # Optimize queries by prefetching related data
        return ProfileSection.objects.filter(
            profile__user=self.request.user
        ).select_related(
            'profile'
        ).prefetch_related(
            'gallery_posts',
            'episodes'
        )

    def perform_create(self, serializer):
        profile = self.request.user.userprofile
        serializer.save(profile=profile)


# -------------------------- #
#    GALLERY POST VIEWS     #
# -------------------------- #
class GalleryPostViewSet(viewsets.ModelViewSet):
    queryset = GalleryPost.objects.all()
    serializer_class = GalleryPostSerializer
    permission_classes = [IsAuthenticated, IsNotBanned]

    def get_queryset(self):
        section_id = self.request.query_params.get('section')
        queryset = GalleryPost.objects.filter(
            section__profile__user=self.request.user
        ).prefetch_related('contents')
        
        if section_id:
            queryset = queryset.filter(section_id=section_id)
        
        return queryset.order_by('-created_at')

    def create(self, request, *args, **kwargs):
        import logging
        logger = logging.getLogger(__name__)
        logger.info("\n=== Iniciando creación de GalleryPost ===")
        logger.info(f"Datos recibidos: {request.data}")
        logger.info(f"Archivos recibidos: {request.FILES}")

        # Extraer los archivos y sus metadatos
        files_data = []
        for key, file in request.FILES.items():
            logger.info(f"\nProcesando archivo: {key}")
            logger.info(f"Nombre del archivo: {file.name}")
            logger.info(f"Tamaño: {file.size} bytes")

            # El formato esperado del key es 'file_N' donde N es la posición
            if key.startswith('file_'):
                try:
                    position = int(key.split('_')[1])
                    logger.info(f"Posición extraída: {position}")
                except (IndexError, ValueError) as e:
                    position = len(files_data) + 1
                    logger.warning(f"Error al extraer posición ({e}). Usando posición por defecto: {position}")

                # Para contenido de audio, verificar portada o usar default.png
                content_type = self._detect_content_type(file)
                cover_image = None
                if content_type == 'audio':
                    cover_key = f'cover_{position}'
                    cover_image = request.FILES.get(cover_key)
                    if not cover_image:
                        logger.info(f"No se proporcionó portada para audio en posición {position}, se usará default.png")
                
                files_data.append({
                    'file': file,
                    'position': position,
                    'coverImage': cover_image
                })

        # Ordenar los archivos por posición
        files_data.sort(key=lambda x: x['position'])
        logger.info(f"\nArchivos ordenados: {[(f['position'], f['file'].name) for f in files_data]}")

        # Crear el serializer con el contexto de los archivos
        logger.info("\nCreando serializer...")
        serializer = self.get_serializer(
            data=request.data, 
            context={'files': files_data}
        )

        try:
            logger.info("Validando datos...")
            serializer.is_valid(raise_exception=True)
            logger.info("Datos válidos")
            
            logger.info("Ejecutando perform_create...")
            self.perform_create(serializer)
            logger.info("Post creado exitosamente")
            
            logger.info("=== Fin creación de GalleryPost ===\n")
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Error durante la creación del post: {str(e)}")
            raise

    def _detect_content_type(self, file):
        name = file.name.lower()
        if name.endswith(('.mp3', '.wav', '.m4a', '.ogg')):
            return 'audio'
        elif name.endswith(('.mp4', '.mov', '.avi', '.wmv')):
            return 'video'
        return 'image'

    def update(self, request, *args, **kwargs):
        import logging
        logger = logging.getLogger(__name__)
        logger.info("\n=== Iniciando edición de GalleryPost ===")
        logger.info(f"Datos recibidos: {request.data}")
        logger.info(f"Archivos recibidos: {request.FILES}")

        files_data = []
        for key, file in request.FILES.items():
            if key.startswith('file_'):
                try:
                    position = int(key.split('_')[1])
                except (IndexError, ValueError):
                    position = len(files_data) + 1
                content_type = self._detect_content_type(file)
                cover_image = None
                if content_type == 'audio':
                    cover_key = f'cover_{position}'
                    cover_image = request.FILES.get(cover_key)
                files_data.append({
                    'file': file,
                    'position': position,
                    'coverImage': cover_image
                })
        files_data.sort(key=lambda x: x['position'])
        logger.info(f"Archivos ordenados: {[(f['position'], f['file'].name) for f in files_data]}")

        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial,
            context={'files': files_data}
        )
        try:
            serializer.is_valid(raise_exception=True)
            self.perform_update(serializer)
            logger.info("Post editado exitosamente")
            return Response(serializer.data)
        except Exception as e:
            logger.error(f"Error durante la edición del post: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)


# -------------------------- #
#        EPISODE VIEWS      #
# -------------------------- #
class EpisodeViewSet(viewsets.ModelViewSet):
    queryset = Episode.objects.all()
    serializer_class = EpisodeSerializer
    permission_classes = [IsAuthenticated, IsNotBanned]

    def get_queryset(self):
        section_id = self.request.query_params.get('section')
        queryset = Episode.objects.filter(section__profile__user=self.request.user)
        
        if section_id:
            queryset = queryset.filter(section_id=section_id)
            
        return queryset.order_by('-created_at')

    def create(self, request, *args, **kwargs):
        import logging
        logger = logging.getLogger(__name__)
        logger.info("\n=== Iniciando creación de Episode ===")
        logger.info(f"Datos recibidos: {request.data}")
        logger.info(f"Archivos recibidos: {request.FILES}")

        try:
            # Validación básica
            if 'audio_file' not in request.FILES:
                return Response(
                    {"error": "Se requiere un archivo de audio"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if not request.data.get('title', '').strip():
                return Response(
                    {"error": "El título es obligatorio"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Validar que la sección pertenece al usuario
            section = get_object_or_404(
                ProfileSection, 
                id=request.data.get('section'),
                profile__user=request.user,
                type='episode'
            )

            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            self.perform_create(serializer)
            
            logger.info("Episodio creado exitosamente")
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.error(f"Error durante la creación del episodio: {str(e)}")
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def update(self, request, *args, **kwargs):
        import logging
        logger = logging.getLogger(__name__)
        logger.info("\n=== Iniciando edición de Episode ===")
        logger.info(f"Datos recibidos: {request.data}")
        logger.info(f"Archivos recibidos: {request.FILES}")
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        # Validar audio_file si se envía
        if 'audio_file' in request.FILES:
            request.data['audio_file'] = request.FILES['audio_file']
        if not request.data.get('title', '').strip():
            return Response({"error": "El título es obligatorio"}, status=status.HTTP_400_BAD_REQUEST)
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        try:
            serializer.is_valid(raise_exception=True)
            self.perform_update(serializer)
            logger.info("Episodio editado exitosamente")
            return Response(serializer.data)
        except Exception as e:
            logger.error(f"Error durante la edición del episodio: {str(e)}")
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)

async def create_user_async(self, user_data):
        from asgiref.sync import sync_to_async
        user = await User.objects.acreate(**user_data)
        user.is_active = True
        await sync_to_async(user.save)()
        return user