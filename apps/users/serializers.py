from rest_framework import serializers
from django.db.models import Q
from .models import (
    User, UserProfile, PasswordResetToken, 
    Session, AuditLog, Role, Ban, APIKey, UserPreferences
)
from django.contrib.auth.password_validation import validate_password
from django.core.validators import validate_email
from django.utils import timezone
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError




# -------------------------- #
#      SERIALIZADOR USER     #
# -------------------------- #
class UserSerializer(serializers.ModelSerializer):
    role = serializers.StringRelatedField(read_only=True)
    preferences = serializers.PrimaryKeyRelatedField(read_only=True)
    bans = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    api_keys = serializers.PrimaryKeyRelatedField(many=True, read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'is_active', 'date_joined', 'role', 'preferences', 'bans', 'api_keys']

    def get_role(self, obj):
        return obj.role.name if obj.role else None


# -------------------------- #
#  REGISTRO DE NUEVOS USUARIOS #
# -------------------------- #
class UserRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True)
    confirm_password = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'confirm_password']

    def validate(self, data):
        if data['password'] != data['confirm_password']:
            raise serializers.ValidationError({"password": "Las contraseñas no coinciden."})

        # ✅ Validar contraseña manualmente con las reglas de Django
        try:
            validate_password(data['password'])
        except ValidationError as e:
            raise serializers.ValidationError({"password": e.messages})
        
        return data

    def create(self, validated_data):
        
        validated_data.pop('confirm_password')  
        user = User.objects.create_user(**validated_data)
        default_role, _ = Role.objects.get_or_create(name="user", defaults={"description": "Usuario estándar"})
        user.role = default_role
        user.save()
        return user


# -------------------------- #
#   LOGIN / AUTENTICACIÓN   #
# -------------------------- #
class UserLoginSerializer(serializers.Serializer):
    login = serializers.CharField()  # Campo que puede ser email o username
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        login = data.get("login")
        password = data.get("password")
        
        # Intentar encontrar el usuario por email o username
        user = User.objects.filter(Q(email=login) | Q(username=login)).first()

        if user and user.check_password(password):
            return user
        raise serializers.ValidationError("Credenciales inválidas")


# -------------------------- #
#   SERIALIZADOR PERFIL      #
# -------------------------- #
class UserProfileSerializer(serializers.ModelSerializer):
    profile_picture_url = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = ['bio', 'profile_picture', 'profile_picture_url', 'social_links', 'date_of_birth']

    def get_profile_picture_url(self, obj):
        return obj.get_profile_picture_url()


# -------------------------- #
#   SERIALIZADOR PREFERENCIAS #
# -------------------------- #
class UserPreferencesSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserPreferences
        fields = ['id', 'language', 'theme', 'notifications_enabled', 'privacy_level']


# -------------------------- #
#   SERIALIZADOR BAN / BANEO #
# -------------------------- #
class BanSerializer(serializers.ModelSerializer):
    banned_by = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Ban
        fields = ['id', 'reason', 'banned_by', 'start_date', 'end_date', 'is_permanent']


# -------------------------- #
#  API KEYS / CLAVES SEGURAS #
# -------------------------- #
class APIKeySerializer(serializers.ModelSerializer):
    class Meta:
        model = APIKey
        fields = ['id', 'key', 'created_at', 'expires_at', 'is_active']


# -------------------------- #
#   PASSWORD RESET TOKEN    #
# -------------------------- #
class PasswordResetTokenSerializer(serializers.ModelSerializer):
    class Meta:
        model = PasswordResetToken
        fields = ['id', 'user', 'token', 'created_at', 'expires_at']


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)

    def validate(self, data):
        try:
            reset_token = PasswordResetToken.objects.get(token=data["token"])
        except PasswordResetToken.DoesNotExist:
            raise serializers.ValidationError("Token inválido o expirado.")

        if reset_token.expires_at < timezone.now():
            raise serializers.ValidationError("El token ha expirado.")

        data["user"] = reset_token.user 
        return data


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        if not User.objects.filter(email=value).exists():
            raise serializers.ValidationError("No se encontró ningún usuario con este correo.")
        return value




# -------------------------- #
#   SESIONES ACTIVAS        #
# -------------------------- #
class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = ['id', 'user', 'device_info', 'ip_address', 'created_at', 'expires_at']


# -------------------------- #
#   REGISTRO DE ACTIVIDAD   #
# -------------------------- #
class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = ['id', 'user', 'action', 'ip_address', 'user_agent', 'timestamp']


# -------------------------- #
#      SERIALIZADOR ROLE     #
# -------------------------- #
class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ['id', 'name', 'description', 'permissions']


from .models import ProfileSection, GalleryPost, Episode, GalleryContent


# -------------------------- #
#   PROFILE SECTION SERIALIZER
# -------------------------- #
class ProfileSectionSerializer(serializers.ModelSerializer):
    posts = serializers.SerializerMethodField()

    class Meta:
        model = ProfileSection
        fields = ['id', 'profile', 'name', 'type', 'is_default_me', 'posts']
        read_only_fields = ['profile', 'is_default_me']

    def get_posts(self, obj):
        if (obj.type == 'gallery'):
            # Obtener los posts con sus contenidos
            posts = obj.gallery_posts.all().prefetch_related('contents')
            return GalleryPostSerializer(posts, many=True).data
        elif obj.type == 'episode':
            episodes = obj.episodes.all()
            return EpisodeSerializer(episodes, many=True).data
        return []


# -------------------------- #
#   GALLERY CONTENT SERIALIZER  #
# -------------------------- #
class GalleryContentSerializer(serializers.ModelSerializer):
    cover_url = serializers.SerializerMethodField()

    class Meta:
        model = GalleryContent
        fields = ['id', 'content_type', 'media_file', 'cover_image', 'cover_url', 'position', 'created_at']

    def get_cover_url(self, obj):
        return obj.get_cover_url()

# -------------------------- #
#   GALLERY POST SERIALIZER  #
# -------------------------- #
class GalleryPostSerializer(serializers.ModelSerializer):
    contents = GalleryContentSerializer(many=True, read_only=True, source='get_ordered_contents')
    
    class Meta:
        model = GalleryPost
        fields = ['id', 'section', 'caption', 'private', 'created_at', 'contents']

    def validate(self, attrs):
        import logging
        logger = logging.getLogger(__name__)
        logger.info("\n=== Iniciando validación de GalleryPost ===")
        logger.info(f"Atributos recibidos: {attrs}")
        
        # Validar que haya archivos en el contexto
        files = self.context.get('files', [])
        if not files:
            logger.error("No se encontraron archivos en el contexto")
            raise serializers.ValidationError("Se requiere al menos un archivo para crear un post")
        
        logger.info(f"Archivos encontrados en contexto: {len(files)}")
        logger.info("=== Fin validación de GalleryPost ===\n")
        return attrs

    def to_representation(self, instance):
        # Agregar logs de depuración más detallados
        import logging
        logger = logging.getLogger(__name__)
        
        logger.info(f"\n=== Serializando GalleryPost ===")
        logger.info(f"ID: {instance.id}")
        logger.info(f"Caption: {instance.caption}")
        logger.info(f"Section ID: {instance.section_id}")
        
        # Log de contenidos antes de serializar
        contents = instance.get_ordered_contents()
        if isinstance(contents, (list, tuple)):
            logger.warning(f"get_ordered_contents devolvió una lista/tupla de {len(contents)} elementos")
        else:
            logger.info(f"get_ordered_contents devolvió un QuerySet con {contents.count()} elementos")
        
        # Log detallado de cada contenido
        logger.info("\nContenidos del post:")
        for content in contents:
            logger.info(f"\n* Content ID: {content.id}")
            logger.info(f"  Position: {content.position}")
            logger.info(f"  Type: {content.content_type}")
            logger.info(f"  Media: {content.media_file}")
        
        # Serializar y loggear resultado
        data = super().to_representation(instance)
        logger.info(f"\nContenidos serializados: {data.get('contents')}")
        logger.info("=== Fin serialización ===\n")
        return data

    def create(self, validated_data):
        import logging
        logger = logging.getLogger(__name__)
        logger.info("\n=== Iniciando creación en GalleryPostSerializer ===")
        logger.info(f"Datos validados: {validated_data}")
        
        files_data = self.context.get('files', [])
        logger.info(f"Files data: {[(f['position'], f['file'].name) for f in files_data]}")

        try:
            logger.info("Creando GalleryPost...")
            post = GalleryPost.objects.create(**validated_data)
            logger.info(f"Post creado con ID: {post.id}")

            for file_data in files_data:
                logger.info(f"\nProcesando archivo {file_data['file'].name}")
                content_type = self._detect_content_type(file_data['file'])
                logger.info(f"Tipo de contenido detectado: {content_type}")
                
                try:
                    content = post.add_content(
                        media_file=file_data['file'],
                        content_type=content_type,
                        position=file_data.get('position'),
                        cover_image=file_data.get('coverImage') if content_type == 'audio' else None
                    )
                    logger.info(f"Contenido creado: ID={content.id}, tipo={content_type}, posición={content.position}")
                except Exception as e:
                    logger.error(f"Error al crear contenido: {str(e)}")
                    raise

            logger.info("=== Fin creación en GalleryPostSerializer ===\n")
            return post
            
        except Exception as e:
            logger.error(f"Error durante la creación del post: {str(e)}")
            raise

    def _detect_content_type(self, file):
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"\nDetectando tipo de contenido para archivo: {file.name}")
        
        name = file.name.lower()
        content_type = None
        
        if name.endswith(('.mp3', '.wav', '.m4a', '.ogg')):
            content_type = 'audio'
        elif name.endswith(('.mp4', '.mov', '.avi', '.wmv')):
            content_type = 'video'
        else:
            content_type = 'image'
            
        logger.info(f"Tipo de contenido detectado: {content_type}")
        return content_type

# -------------------------- #
#     EPISODE SERIALIZER     #
# -------------------------- #
class EpisodeSerializer(serializers.ModelSerializer):
    cover_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Episode
        fields = ['id', 'section', 'title', 'description', 'audio_file', 'cover_image', 'cover_url', 'private', 'created_at']
        read_only_fields = ['id', 'created_at']

    def get_cover_url(self, obj):
        return obj.get_cover_url()

    def validate(self, attrs):
        # Validar que el archivo de audio existe y es del tipo correcto
        audio_file = self.context['request'].FILES.get('audio_file')
        if not audio_file:
            raise serializers.ValidationError("Se requiere un archivo de audio")
        
        if not audio_file.content_type.startswith('audio/'):
            raise serializers.ValidationError("El archivo debe ser un archivo de audio válido")

        # Validar que el título existe y no está vacío
        title = attrs.get('title', '').strip()
        if not title:
            raise serializers.ValidationError("El título es obligatorio")

        # Validar que la sección es del tipo correcto
        section = attrs.get('section')
        if section and section.type != 'episode':
            raise serializers.ValidationError("La sección debe ser del tipo 'episode'")

        return attrs
