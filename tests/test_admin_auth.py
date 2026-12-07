import os
import time
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from starlette.requests import Request

from src.app import (
    ADMIN_SESSION_COOKIE,
    app,
    require_admin,
    _session_signature,
)


def make_request(cookie_value: str = "") -> Request:
    headers = []
    if cookie_value:
        headers.append(
            (b"cookie", f"{ADMIN_SESSION_COOKIE}={cookie_value}".encode("utf-8"))
        )
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": headers,
            "query_string": b"",
            "server": ("testserver", 80),
            "client": ("testclient", 50000),
            "scheme": "http",
        }
    )


class AdminAuthTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(
            os.environ,
            {
                "ADMIN_USERNAME": "teacher",
                "ADMIN_PASSWORD": "test-password",
                "SESSION_SECRET": "s" * 32,
            },
            clear=True,
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def test_requires_configured_credentials(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(HTTPException) as error:
                require_admin(make_request())

        self.assertEqual(error.exception.status_code, 503)

    def test_rejects_missing_and_expired_sessions(self):
        with self.assertRaises(HTTPException) as missing_error:
            require_admin(make_request())
        self.assertEqual(missing_error.exception.status_code, 401)

        with self.assertRaises(HTTPException) as malformed_error:
            require_admin(make_request("１２３.invalid"))
        self.assertEqual(malformed_error.exception.status_code, 401)

        expired_at = str(int(time.time()) - 1)
        expired_token = f"{expired_at}.{_session_signature(expired_at, 's' * 32)}"
        with self.assertRaises(HTTPException) as expired_error:
            require_admin(make_request(expired_token))
        self.assertEqual(expired_error.exception.status_code, 401)

    def test_accepts_valid_signed_session(self):
        expires_at = str(int(time.time()) + 60)
        token = f"{expires_at}.{_session_signature(expires_at, 's' * 32)}"

        self.assertIsNone(require_admin(make_request(token)))

    def test_signup_and_unregister_require_admin_dependency(self):
        protected_paths = {
            "/activities/{activity_name}/signup",
            "/activities/{activity_name}/unregister",
        }
        protected_routes = {
            route.path: route
            for route in app.routes
            if getattr(route, "path", None) in protected_paths
        }

        self.assertEqual(set(protected_routes), protected_paths)
        for route in protected_routes.values():
            self.assertTrue(
                any(
                    dependency.call is require_admin
                    for dependency in route.dependant.dependencies
                )
            )


if __name__ == "__main__":
    unittest.main()
