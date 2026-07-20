import base64
import hashlib
import hmac
import json
import time
from pathlib import Path
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from .config import get_settings

bearer = HTTPBearer(auto_error=False)


class AppUser(BaseModel):
    username: str
    password: str


def _load_user() -> AppUser:
    settings = get_settings()
    path = settings.user_file_path
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        return AppUser(**data)
    if settings.app_password:
        return AppUser(username=settings.app_username, password=settings.app_password)
    raise HTTPException(status_code=500, detail=f"App user file not found at {path} and APP_PASSWORD is not configured")


def _sign(payload: bytes) -> str:
    secret = get_settings().app_session_secret.encode("utf-8")
    return base64.urlsafe_b64encode(hmac.new(secret, payload, hashlib.sha256).digest()).decode("ascii").rstrip("=")


def create_session_token(username: str) -> str:
    body = json.dumps({"sub": username, "iat": int(time.time())}, separators=(",", ":")).encode("utf-8")
    encoded = base64.urlsafe_b64encode(body).decode("ascii").rstrip("=")
    return f"{encoded}.{_sign(body)}"


def verify_session_token(token: str) -> str:
    try:
        encoded, signature = token.split(".", 1)
        padded = encoded + "=" * (-len(encoded) % 4)
        payload = base64.urlsafe_b64decode(padded.encode("ascii"))
        if not hmac.compare_digest(signature, _sign(payload)):
            raise ValueError("invalid signature")
        body = json.loads(payload.decode("utf-8"))
        if int(time.time()) - int(body.get("iat", 0)) > 60 * 60 * 12:
            raise ValueError("expired")
        return str(body["sub"])
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired app session") from exc


def _constant_time_equals(left: str, right: str) -> bool:
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def authenticate_local_user(username: str, password: str) -> str:
    user = _load_user()
    if not _constant_time_equals(username, user.username) or not _constant_time_equals(password, user.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid app username or password")
    return create_session_token(user.username)


async def require_app_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing app session token")
    return verify_session_token(credentials.credentials)


async def azure_bearer_token(x_azure_token: str | None = Header(default=None)) -> str:
    if not x_azure_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Azure sign-in token is required")
    token = x_azure_token.strip()
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Azure token is empty")
    return token


class StaticBearerCredential:
    def __init__(self, token: str):
        self.token = token

    def get_token(self, *scopes: str, **kwargs):
        from azure.core.credentials import AccessToken
        return AccessToken(self.token, int(time.time()) + 300)
