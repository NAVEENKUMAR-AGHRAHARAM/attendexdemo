"""
AttendX Shared Auth Middleware
Validates Keycloak JWT and injects request context.
"""
import os
from typing import Optional, List
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from jose.backends import RSAKey
from pydantic import BaseModel
import structlog

logger = structlog.get_logger()

KEYCLOAK_URL = os.getenv("KEYCLOAK_URL", "http://keycloak:8080")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "attendx")
KEYCLOAK_JWKS_URL = f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/certs"

security = HTTPBearer()

# Cache JWKS in memory (refreshed on decode failure)
_jwks_cache: Optional[dict] = None


class TokenData(BaseModel):
    user_id: str
    employee_id: Optional[UUID] = None
    email: Optional[str] = None
    tenant_id: Optional[str] = None
    organization_id: Optional[str] = None
    roles: List[str] = []
    name: Optional[str] = None


async def _get_jwks() -> dict:
    global _jwks_cache
    if _jwks_cache:
        return _jwks_cache
    async with httpx.AsyncClient() as client:
        resp = await client.get(KEYCLOAK_JWKS_URL, timeout=10.0)
        resp.raise_for_status()
        _jwks_cache = resp.json()
        return _jwks_cache


async def _decode_token(token: str) -> dict:
    """Decode and validate a Keycloak JWT."""
    global _jwks_cache
    try:
        jwks = await _get_jwks()
        # Get the public key from JWKS
        unverified_header = jwt.get_unverified_header(token)
        kid = unverified_header.get("kid")
        rsa_key = None
        for key in jwks.get("keys", []):
            if key.get("kid") == kid:
                rsa_key = {
                    "kty": key["kty"],
                    "kid": key["kid"],
                    "use": key["use"],
                    "n": key["n"],
                    "e": key["e"],
                }
                break
        if not rsa_key:
            # Refresh JWKS and retry
            _jwks_cache = None
            jwks = await _get_jwks()
            for key in jwks.get("keys", []):
                if key.get("kid") == kid:
                    rsa_key = key
                    break

        if not rsa_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unable to find appropriate JWKS key",
            )

        payload = jwt.decode(
            token,
            rsa_key,
            algorithms=["RS256"],
            audience="account",
            options={"verify_aud": False},  # Keycloak tokens may not have 'account' audience
        )
        return payload
    except JWTError as e:
        logger.warning("JWT decode failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}",
        )


async def require_auth(
    credentials: HTTPAuthorizationCredentials = Security(security),
) -> TokenData:
    """FastAPI dependency: validates JWT, returns TokenData."""
    token = credentials.credentials
    payload = await _decode_token(token)

    # Extract roles from Keycloak token structure
    realm_access = payload.get("realm_access", {})
    roles = realm_access.get("roles", [])

    # Extract custom claims (set by Keycloak mapper)
    employee_id = payload.get("employee_id")
    tenant_id = payload.get("tenant_id")
    organization_id = payload.get("organization_id")

    return TokenData(
        user_id=payload.get("sub", ""),
        employee_id=UUID(employee_id) if employee_id else None,
        email=payload.get("email"),
        tenant_id=tenant_id,
        organization_id=organization_id,
        roles=roles,
        name=payload.get("name"),
    )


def require_roles(*required_roles: str):
    """Dependency factory: enforces at least one of the required roles."""
    async def check_roles(token_data: TokenData = Depends(require_auth)) -> TokenData:
        for role in required_roles:
            if role in token_data.roles:
                return token_data
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Insufficient permissions. Required one of: {list(required_roles)}",
        )
    return check_roles


# Common role dependencies
require_employee = require_roles("EMPLOYEE", "MANAGER", "HR", "ADMIN", "SUPERADMIN")
require_manager = require_roles("MANAGER", "HR", "ADMIN", "SUPERADMIN")
require_hr = require_roles("HR", "ADMIN", "SUPERADMIN")
require_admin = require_roles("ADMIN", "SUPERADMIN")
