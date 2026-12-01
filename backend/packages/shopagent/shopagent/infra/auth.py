import asyncio
import json
from datetime import UTC, datetime, timedelta
from functools import partial
from typing import Annotated

import jwt
from fastapi import (
    Header,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
    WebSocketException,
    status,
)
from pydantic import BaseModel, Field, ValidationError

from shopagent.common.settings import get_settings
from shopagent.infra.logger import LOG
from shopagent.schemas.enums import UserRole

# Maximum time to wait for the authentication frame after the connection opens.
AUTHENTICATION_TIMEOUT_SECONDS = 10.0


class CurrentUser(BaseModel):
    user_id: str = Field(title="User ID")
    role: UserRole = Field(default=UserRole.USER, title="User role")


def ensure_user_role(
    roles: tuple[str, ...],
    authorization: Annotated[str | None, Header()] = None,
) -> CurrentUser:
    current_user = get_current_user(authorization)

    if current_user.role not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该用户无权访问该资源",
        )

    return current_user


def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
) -> CurrentUser:
    """Authenticate any authenticated user regardless of role."""

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证失败, 无用户信息",
        )

    access_token = authorization[len("Bearer ") :]

    current_user = decode_access_token(access_token)

    return current_user


def decode_access_token(access_token: str) -> CurrentUser:
    settings = get_settings()

    try:
        payload = jwt.decode(
            access_token,
            key=settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.exceptions.PyJWTError as exc:
        # 签名错误、过期、算法不符统一转 401，避免冒泡成 500 丢掉 CORS 响应头
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="认证失败, token 无效或已过期",
        ) from exc

    return CurrentUser.model_validate(payload)


def create_access_token(current_user: CurrentUser, expires_hours: int = 24) -> str:
    """Create a JWT access token for the given user."""

    settings = get_settings()
    payload = current_user.model_dump()
    payload["exp"] = datetime.now(UTC) + timedelta(hours=expires_hours)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def _rejected_websocket(reason: str) -> WebSocketException:
    """Build a policy-violation exception and log why the connection is rejected."""

    LOG.warning(f"WebSocket authentication rejected: {reason}")
    return WebSocketException(code=status.WS_1008_POLICY_VIOLATION, reason=reason)


async def authorized_websocket_user(
    ws: WebSocket,
) -> CurrentUser:
    """Authenticate an accepted WebSocket connection with a JWT sent by the client.

    Browsers cannot set an Authorization header on a WebSocket handshake, so the
    frontend sends ``{"type": "authenticate", "token": "<JWT>"}`` as its first
    frame instead. This coroutine waits for that frame, verifies the token and
    checks the role. The caller must accept the connection before calling it.

    Raises:
        WebSocketException: If the frame is missing or malformed, the token is
            invalid/expired, or the role is not allowed. The connection is then
            closed with code 1008 (policy violation).
    """

    try:
        async with asyncio.timeout(AUTHENTICATION_TIMEOUT_SECONDS):
            payload = await ws.receive_json()
    except TimeoutError as exc:
        raise _rejected_websocket("认证失败, 鉴权消息超时") from exc
    except (WebSocketDisconnect, json.JSONDecodeError) as exc:
        raise _rejected_websocket("认证失败, 无用户信息") from exc

    if (
        not isinstance(payload, dict)
        or payload.get("type") != "authenticate"
        or not isinstance(payload.get("token"), str)
        or not payload["token"]
    ):
        raise _rejected_websocket("认证失败, 无用户信息")

    try:
        current_user = decode_access_token(payload["token"])
    except (jwt.PyJWTError, ValidationError) as exc:
        raise _rejected_websocket("认证失败, Token 无效或已过期") from exc

    return current_user


def require_roles(*roles: str):
    return partial(ensure_user_role, roles)
