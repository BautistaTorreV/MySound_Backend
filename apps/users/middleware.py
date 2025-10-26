from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import TokenError
from apps.users.models import User
import logging

logger = logging.getLogger(__name__)

class TokenAuthMiddleware:

    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        headers = {key.decode(): value.decode() for key, value in scope.get("headers", [])}
        auth_header = headers.get("authorization", "")

        if auth_header.startswith("Bearer "):
            token = auth_header.split("Bearer ")[1]
            user = await self.get_user_from_token(token)

            scope["user"] = user
        else:
            scope["user"] = AnonymousUser()

        return await self.inner(scope, receive, send)

    @database_sync_to_async
    def get_user_from_token(self, token):
        try:
            access_token = AccessToken(token)
            return User.objects.get(id=access_token["user_id"])
        except (TokenError, User.DoesNotExist) as e:
            return AnonymousUser()