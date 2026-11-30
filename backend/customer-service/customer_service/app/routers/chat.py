from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status

from customer_service.app.dependencies import DBSessionDep
from customer_service.app.services.chat import ChatService
from shopagent.infra.auth import CurrentUser, require_roles
from shopagent.schemas.api.customer_service import (
    ChatMessageRequest,
    ChatMessageResponse,
)
from shopagent.schemas.enums import UserRole

router = APIRouter(
    prefix="/api/v1/chat",
    tags=["会话管理路由: 对话、加载历史消息会话"],
)


@router.post(
    "/messages",
    summary="用户发送消息",
)
async def post_messages(
    payload: ChatMessageRequest,
    db_session: DBSessionDep,
    user: Annotated[CurrentUser, Depends(require_roles(UserRole.USER))],
):

    chat_service = ChatService(db_session)

    try:
        result = await chat_service.accept_user_message(
            user.user_id,
            payload.message_uuid,
            payload.type,
            payload.content,
        )

        await db_session.commit()
        return ChatMessageResponse(result=result)
    except Exception as e:
        await db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e


@router.get(
    "/history",
    summary="获取历史消息",
)
async def get_history(
    db_session: DBSessionDep,
    user: Annotated[CurrentUser, Depends(require_roles(UserRole.USER))],
) -> dict[str, Any]:

    chat_service = ChatService(db_session)

    try:
        result = await chat_service.get_history(user.user_id)
        await db_session.commit()
        return result
    except Exception as e:
        await db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e
