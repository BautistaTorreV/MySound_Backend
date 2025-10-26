from rest_framework import permissions
from .models import Role
from django.utils import timezone


class HasPermission(permissions.BasePermission):

    required_permission = None  

    def has_permission(self, request, view):
        
        if not request.user.is_authenticated:
            return False  
        
        role = request.user.role  
        if not role or not role.permissions:
            return False  
        
       
        return role.permissions.get(self.required_permission, False)


# -------------------------- #
#     PERMISOS ESPECÍFICOS   #
# -------------------------- #

class CanBanUsers(HasPermission):
    
    required_permission = "can_ban_users"


class CanManageAPIKeys(HasPermission):
    
    required_permission = "can_manage_api_keys"


class CanEditProfiles(HasPermission):
    
    required_permission = "can_edit_profiles"


class CanViewAuditLogs(HasPermission):
    required_permission = "can_view_audit_logs"


class IsAdminOrReadOnly(permissions.BasePermission):
 
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True 
        
        
        return request.user.is_authenticated and request.user.role and request.user.role.name == "admin"
    

class IsNotBanned(permissions.BasePermission):
    

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False  

        # ✅ Verificar si el usuario tiene un baneo activo
        active_bans = request.user.bans.filter(is_permanent=True) | request.user.bans.filter(end_date__gt=timezone.now())
        if active_bans.exists():
            return False  # ❌ Usuario bloqueado

        return True 