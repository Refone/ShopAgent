from pydantic import BaseModel, ConfigDict


class APIContractModel(BaseModel):
    """[API CONTRACT]

    API 接口数据契约。

    修改字段名称、类型、必填性、默认值或别名，
    可能影响 API 兼容性、前后端联调及第三方调用方。

    修改前必须评估接口兼容性，并执行相关契约测试。
    """

    model_config = ConfigDict(
        extra="forbid",  # 禁止额外字段
        validate_assignment=True,  # 验证赋值
        validate_default=True,  # 验证默认值
        str_strip_whitespace=False,  # 不自动去除字符串首尾空白
    )


class ViewModel(BaseModel):
    """[VIEW CONTRACT]

    视图数据模型，用于页面渲染及前端数据绑定。

    修改字段名称、类型或结构，
    可能影响前端组件、页面展示及数据绑定。

    修改前必须检查所有消费方及相关渲染逻辑。
    """

    model_config = ConfigDict(
        from_attributes=True,  # 支持从 ORM 对象或普通对象读取属性
        validate_by_name=True,  # 按字段名称验证
        validate_by_alias=True,  # 按字段别名验证
        extra="ignore",  # 忽略未定义的字段
        validate_default=True,  # 验证默认值
    )


class LLMStructuredOutputModel(BaseModel):
    """[LLM CONTRACT - PROTECTED]

    LLM 结构化输出契约。

    以下内容均可能影响 LLM 的输出行为：
    - 字段名称、类型、必填性及默认值
    - Field description 及其他 Schema 元数据
    - JSON Schema 约束
    - Docstring（如果参与 Schema 或 Prompt 构建）

    禁止未经评估和验证直接修改。
    修改后必须执行结构化输出回归测试。
    """

    model_config = ConfigDict(
        extra="forbid",  # 禁止额外字段
        validate_assignment=True,  # 验证赋值
        validate_default=True,  # 验证默认值
        allow_inf_nan=False,  # 不允许 Inf 和 NaN
    )
