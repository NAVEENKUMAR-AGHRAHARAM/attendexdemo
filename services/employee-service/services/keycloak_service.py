"""Keycloak user management service."""
import os
from typing import Optional
import httpx
import structlog

logger = structlog.get_logger()

KEYCLOAK_URL = os.getenv("KEYCLOAK_URL", "http://keycloak:8080")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "attendx")
KEYCLOAK_ADMIN_USER = os.getenv("KEYCLOAK_ADMIN_USER", "admin")
KEYCLOAK_ADMIN_PASSWORD = os.getenv("KEYCLOAK_ADMIN_PASSWORD", "admin")


class KeycloakService:
    def __init__(self):
        self.base_url = f"{KEYCLOAK_URL}/admin/realms/{KEYCLOAK_REALM}"
        self._token: Optional[str] = None

    async def _get_admin_token(self) -> str:
        """Get Keycloak admin access token."""
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{KEYCLOAK_URL}/realms/master/protocol/openid-connect/token",
                data={
                    "grant_type": "password",
                    "client_id": "admin-cli",
                    "username": KEYCLOAK_ADMIN_USER,
                    "password": KEYCLOAK_ADMIN_PASSWORD,
                },
                timeout=10.0,
            )
            resp.raise_for_status()
            return resp.json()["access_token"]

    async def create_user(
        self,
        email: str,
        first_name: str,
        last_name: str,
        employee_id: str,
        tenant_id: Optional[str] = None,
        organization_id: Optional[str] = None,
    ) -> str:
        """Create a user in Keycloak with employee attributes."""
        token = await self._get_admin_token()

        import secrets
        temp_password = secrets.token_urlsafe(12)

        user_payload = {
            "username": email,
            "email": email,
            "firstName": first_name,
            "lastName": last_name,
            "enabled": True,
            "emailVerified": False,
            "attributes": {
                "employee_id": [employee_id],
                "tenant_id": [tenant_id] if tenant_id else [],
                "organization_id": [organization_id] if organization_id else [],
            },
            "credentials": [
                {
                    "type": "password",
                    "value": temp_password,
                    "temporary": True,
                }
            ],
            "realmRoles": ["EMPLOYEE"],
        }

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.base_url}/users",
                json=user_payload,
                headers={"Authorization": f"Bearer {token}"},
                timeout=15.0,
            )
            if resp.status_code == 409:
                logger.warning("Keycloak user already exists", email=email)
                return ""
            resp.raise_for_status()

        # Return user ID from Location header
        location = resp.headers.get("Location", "")
        keycloak_user_id = location.split("/")[-1] if location else ""
        logger.info("Keycloak user created", email=email, keycloak_id=keycloak_user_id)
        return keycloak_user_id

    async def disable_user_by_email(self, email: str) -> None:
        """Disable a Keycloak user by email."""
        token = await self._get_admin_token()
        async with httpx.AsyncClient() as client:
            # Search for user
            search_resp = await client.get(
                f"{self.base_url}/users",
                params={"email": email, "exact": True},
                headers={"Authorization": f"Bearer {token}"},
            )
            users = search_resp.json()
            if not users:
                return
            user_id = users[0]["id"]

            # Disable
            await client.put(
                f"{self.base_url}/users/{user_id}",
                json={"enabled": False},
                headers={"Authorization": f"Bearer {token}"},
            )
            logger.info("Keycloak user disabled", email=email, user_id=user_id)
