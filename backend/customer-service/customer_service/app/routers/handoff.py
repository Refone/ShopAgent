from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from customer_service.app.dependencies import DBSessionDep
from customer_service.app.services.chat import ChatService
from customer_service.app.services.handoff import HandoffService
from customer_service.app.services.shared import insert_system_message
from shopagent.infra.auth import CurrentUser, require_roles
from shopagent.schemas.api.customer_service import ReplyRequest
from shopagent.schemas.enums import UserRole
from shopagent.template.chat_template import HANDOFF_RESOLVED

router = APIRouter(prefix="/api/v1", tags=["管理端路由接口"])


@router.get("/handoffs", description="获取工单列表")
async def get_handoffs_endpoint(
    db_session: DBSessionDep,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.STAFF))],
):

    handoff_service = HandoffService(db_session)

    try:
        result = await handoff_service.get_handoffs()

        await db_session.commit()
        return result

    except Exception as e:
        await db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e


@router.get(
    "/handoffs/{handoff_id}/messages",
    description="获取工单对应的会话消息",
)
async def get_handoff_messages_endpoint(
    handoff_id: str,
    db_session: DBSessionDep,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.STAFF))],
):
    handoff_service = HandoffService(db_session)

    try:
        result = await handoff_service.get_handoff_messages(handoff_id)

        await db_session.commit()
        return result

    except Exception as e:
        await db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e


@router.post("/handoffs/{handoff_id}/accept", description="接受工单")
async def accept_handoff_endpoint(
    handoff_id: str,
    db_session: DBSessionDep,
    staff: Annotated[CurrentUser, Depends(require_roles(UserRole.STAFF))],
):
    handoff_service = HandoffService(db_session)

    try:
        await handoff_service.accept_handoff(handoff_id, staff.user_id)

        await db_session.commit()

        return {"status": "success"}

    except HTTPException:
        await db_session.rollback()
        raise

    except Exception as e:
        await db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e


@router.post("/handoffs/{handoff_id}/messages", description="人工回复")
async def reply_messages_endpoint(
    db_session: DBSessionDep,
    handoff_id: str,
    payload: ReplyRequest,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.STAFF))],
):
    handoff_service = HandoffService(db_session)
    chat_service = ChatService(db_session)

    try:
        conversation = await handoff_service.acquire_conversation(handoff_id)

        await chat_service.reply_to_user(conversation, payload.text)

        await db_session.commit()

        return {"status": "success"}

    except Exception as e:
        await db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e


@router.post("/handoffs/{handoff_id}/resolve", description="结束工单")
async def resolve_handoff_endpoint(
    db_session: DBSessionDep,
    handoff_id: str,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.STAFF))],
):
    handoff_service = HandoffService(db_session)

    try:
        conversation = await handoff_service.resolve_handoff(handoff_id)

        await insert_system_message(
            db_session=db_session,
            conversation=conversation,
            message_text=HANDOFF_RESOLVED,
            notify_user=True,
            notify_staff=True,
        )

        await db_session.commit()

        return {"status": "success"}

    except HTTPException:
        await db_session.rollback()
        raise

    except Exception as e:
        await db_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e
