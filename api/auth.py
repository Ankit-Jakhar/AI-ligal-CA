# api/auth.py

# API Key Authentication — sirf authorized requests allow karo
# PHP backend har request mein X-API-Key header bhejega
# Yeh key .env mein API_SECRET_KEY se match honi chahiye

import logging
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from config.settings import settings

logger = logging.getLogger(__name__)

# Header name jahan API key aayegi
# PHP bhejega: X-API-Key: your-secret-key
api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False  # Hum khud error handle karenge
)


async def verify_api_key(api_key: str = Security(api_key_header)) -> str:
    """
    Har request pe yeh function call hoga.
    Valid key → request allow karo
    Invalid key → 401 Unauthorized return karo
    """
    if not api_key:
        logger.warning("[Auth] Request without API key rejected")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key missing — X-API-Key header required"
        )

    if api_key != settings.api_secret_key:
        logger.warning("[Auth] Invalid API key rejected")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key"
        )

    return api_key