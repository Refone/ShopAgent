from pydantic import Field

from shopagent.schemas.base import ViewModel


class LinkCard(ViewModel):
    """
    在 AI 气泡底部、Markdown 正文之后显示的链接卡片
    点击后会跳转到对应的链接页面

    Attributes:
        label: 链接卡片的标题
        description: 链接卡片的描述，可选
        href: 链接卡片的跳转链接
    """

    label: str = Field(..., description="链接卡片的标题")
    description: str | None = Field(None, description="链接卡片的描述，可选")
    href: str = Field(..., description="链接卡片的跳转链接")
