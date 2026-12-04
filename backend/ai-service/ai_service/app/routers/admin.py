from fastapi import APIRouter, UploadFile

from ai_service.app.dependencies import AdminDep, AdminServiceDep, DBSessionDep
from ai_service.app.services.knowledge import KnowledgeService

router = APIRouter(prefix="/api/v1", tags=["AI 指标路由"])


@router.get("/admin/metrics")
async def get_admin_metrics(
    admin_service: AdminServiceDep,
    _: AdminDep,
) -> dict:
    """返回管理员观测面板使用的 AI Run 汇总指标。"""
    return await admin_service.get_metrics()


@router.get("/runs")
async def list_runs(
    admin_service: AdminServiceDep,
    _: AdminDep,
    limit: int = 50,
) -> list[dict]:
    """返回最近的 AI Run"""
    return await admin_service.list_runs(limit)


@router.get("/runs/{run_id}")
async def get_run(
    run_id: str,
    admin_service: AdminServiceDep,
    _: AdminDep,
) -> dict:
    """返回一个 AI Run 及其工具调用记录"""
    return await admin_service.get_run(run_id)


@router.get("/knowledge")
async def list_knowledge(
    db_session: DBSessionDep,
    _: AdminDep,
) -> list[dict]:
    """返回已入库的全部知识切片列表"""
    kb_service = KnowledgeService(db_session)
    return await kb_service.list_chunks()


@router.post("/knowledge/upload")
async def upload_knowledge(
    db_session: DBSessionDep,
    _: AdminDep,
    file: UploadFile,
) -> dict:
    """上传 PDF 知识库文件"""
    pdf_bytes = await file.read()

    knowledge_service = KnowledgeService(db_session)
    count = await knowledge_service.upload_pdf(file.filename, pdf_bytes)
    await db_session.commit()

    return {"file_name": file.filename, "chunks": count}
