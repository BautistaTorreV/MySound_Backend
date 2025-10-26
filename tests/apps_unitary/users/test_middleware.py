from django.test import TransactionTestCase
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.tokens import AccessToken
from unittest.mock import AsyncMock, patch
from asgiref.sync import async_to_sync
from apps.users.middleware import TokenAuthMiddleware
from apps.users.models import User
import os
from dotenv import load_dotenv

load_dotenv()

class TokenAuthMiddlewareTest(TransactionTestCase):  
    reset_sequences = True  
    
    def setUp(self):
        
        self.user = User.objects.create_user(email=os.getenv("TEST_USER_EMAIL"), username=os.getenv("TEST_USER_NAME"), password=os.getenv("TEST_USER_PASSWORD"))
        self.token = str(AccessToken.for_user(self.user))
        self.inner_mock = AsyncMock()
        self.middleware = TokenAuthMiddleware(self.inner_mock)

    def test_middleware_valid_token(self):
        
        scope = {
            "headers": [(b"authorization", f"Bearer {self.token}".encode())]
        }

        with patch.object(User.objects, "get", return_value=self.user):
            async_to_sync(self.middleware)(scope, None, None)

        self.assertEqual(scope["user"], self.user)
        self.inner_mock.assert_awaited_once()

    def test_middleware_invalid_token(self):
        
        scope = {
            "headers": [(b"authorization", b"Bearer invalid_token")]
        }

        async_to_sync(self.middleware)(scope, None, None)

        self.assertIsInstance(scope["user"], AnonymousUser)
        self.inner_mock.assert_awaited_once()

    def test_middleware_no_token(self):
        
        scope = {
            "headers": []
        }

        async_to_sync(self.middleware)(scope, None, None)

        self.assertIsInstance(scope["user"], AnonymousUser)
        self.inner_mock.assert_awaited_once()