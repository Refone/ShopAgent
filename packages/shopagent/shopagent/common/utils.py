from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4


class UUIDPrefix(StrEnum):
    MESSAGE = "msg"  # Note: This field must be kept consistent with the frontend code.
    TURN = "turn"
    CONVERSATION = "conv"


def get_utcnow() -> datetime:
    return datetime.now(UTC)


def get_uid(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex}"
