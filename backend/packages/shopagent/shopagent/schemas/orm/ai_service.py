from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from shopagent.common.utils import get_uid, get_utcnow
from shopagent.schemas.enums import AgentTraceStatus


class AIOrmBase(DeclarativeBase):
    """SQLAlchemy declarative base for AI service database entities."""


class AgentTrace(AIOrmBase):
    """
    记录 AI 对一次轮次的执行轨迹和最终结果

    Attributes:
        id: 自增 ID
        conversation_id: 会话 ID
        status: 轨迹状态, 见 AgentTraceStatus 枚举
        model_name: 使用的模型名称
        prompt_version: 使用的 prompt 版本
        result: Agent 执行结果, 任意类型字典
        input_tokens: 消耗的输入 token 数量
        output_tokens: 产生的输出 token 数量
        latency_ms: Agent 执行耗时, 毫秒
        created_at: 创建时间戳
    """

    __tablename__ = "agent_traces"

    id: Mapped[str] = mapped_column(
        String(80), primary_key=True, default=lambda: get_uid("trace")
    )
    conversation_id: Mapped[str] = mapped_column(String(80), index=True)
    status: Mapped[AgentTraceStatus] = mapped_column(
        String(30), default=AgentTraceStatus.RUNNING, index=True
    )
    model_name: Mapped[str] = mapped_column(String(120))
    prompt_version: Mapped[str] = mapped_column(String(80))
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utcnow
    )


class AgentToolCall(AIOrmBase):
    """
    记录一次 Agent 业务工具调用及其执行结果

    Attributes:
        id: 自增 ID
        trace_id: 对应的 AgentTrace ID
        tool_call_id: 工具调用 ID
        tool_name: 工具名称
        arguments: 调用参数
        result: 调用结果
        success: 是否成功
        latency_ms: 调用耗时, 毫秒
        created_at: 创建时间戳
    """

    __tablename__ = "agent_tool_calls"

    id: Mapped[str] = mapped_column(
        String(80), primary_key=True, default=lambda: get_uid("tool")
    )
    trace_id: Mapped[str] = mapped_column(ForeignKey("agent_traces.id"), index=True)
    tool_call_id: Mapped[str] = mapped_column(String(120))
    tool_name: Mapped[str] = mapped_column(String(80), index=True)
    arguments: Mapped[dict[str, Any]] = mapped_column(JSONB)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    success: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utcnow
    )


class KnowledgeChunk(AIOrmBase):
    """
    存储上传的 PDF 知识文档内容

    Attributes:
        id: 自增 ID
        file_name: 文件名
        content: 文档内容
        created_at: 创建时间戳
    """

    __tablename__ = "knowledge_chunks"

    id: Mapped[str] = mapped_column(
        String(80), primary_key=True, default=lambda: get_uid("kb")
    )
    file_name: Mapped[str] = mapped_column(String(200), index=True)
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=get_utcnow
    )
