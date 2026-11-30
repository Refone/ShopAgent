from langchain_deepseek import ChatDeepSeek

from shopagent.common.settings import get_settings


def get_deepseek():
    settings = get_settings()

    enable_thinking = "enabled" if settings.llm_thinking_mode == "True" else "disabled"

    # 基础参数
    model_kwargs = {
        "model": settings.llm_model,
        "api_key": settings.llm_api_key,
        "base_url": settings.llm_base_url,
        "timeout": settings.llm_timeout_seconds,
    }

    return ChatDeepSeek(
        **model_kwargs,
        extra_body={
            "thinking": {"type": enable_thinking},
        },
    )


if __name__ == "__main__":
    deepseek = get_deepseek()

    response = deepseek.invoke("Hello, DeepSeek!")
    print(response)
