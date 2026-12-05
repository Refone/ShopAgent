from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import quote

from pydantic import BeforeValidator, Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _detect_project_root() -> Path:
    """Locate the project top-level directory for both repo and container layouts."""

    settings_file = Path(__file__).resolve()
    # 本地仓库：<repo>/backend/packages/shopagent/shopagent/common/settings.py，
    # 向上 5 层即仓库根；Docker 镜像把 backend/ 的内容铺平到
    # /app/packages/shopagent/shopagent/common/settings.py，同样的层级会落到
    # 镜像根 /，此时项目根就是 /app（向上 4 层）。
    repo_root = settings_file.parents[5]
    if (repo_root / "backend").is_dir():
        return repo_root
    return settings_file.parents[4]


PROJECT_ROOT = _detect_project_root()
ENV_FILE = PROJECT_ROOT / ".env"

LogLevel = Annotated[
    Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
    BeforeValidator(lambda value: str(value).strip().upper()),
]


def _expand_aliases(host: str, port: int) -> list[str]:
    """补充别名
    比如:
        输入: (127.0.0.1, 8000)
        输出: ["http://127.0.0.1:8000", "http://localhost:8000"]
    """
    if host in {"127.0.0.1", "localhost"} or host in {"", "0.0.0.0", "::", "[::]"}:
        hosts = {"127.0.0.1", "localhost"}
    else:
        hosts = {host}

    return [f"http://{host}:{port}" for host in sorted(hosts)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    # 进程身份。决定业务 logger 名称与默认日志目录 var/logs/{app_name}，
    # 由启动方（deploy.py / Docker compose / main.py）注入。
    app_name: str = Field("shopagent", description="Process identity for logging.")

    # PostgreSQL
    postgres_host: str = Field("127.0.0.1", description="PostgreSQL host.")
    postgres_port: int = Field(5432, description="PostgreSQL port.")
    postgres_user: str = Field("customer_service", description="PostgreSQL user name.")
    postgres_password: str = Field(
        "customer_service", description="PostgreSQL password."
    )
    customer_service_db: str = Field(
        "customer_service", description="Database name used by customer-service."
    )
    ecommerce_service_db: str = Field(
        "ecommerce", description="Database name used by ecommerce-service."
    )
    ai_service_db: str = Field(
        "ai_service", description="Database name used by ai-service."
    )

    # JWT
    # 兜底值与 .env.example 保持一致，仅供本地开发；正式环境必须由 .env 覆盖。
    # HS256 要求密钥至少 32 字节（RFC 7518 §3.2），过短时 PyJWT 会告警。
    jwt_secret: str = Field(
        "shopagent-dev-jwt-secret-please-change-me", description="JWT secret."
    )
    jwt_algorithm: str = Field(
        "HS256", description="JWT signing and verification algorithm."
    )

    ecommerce_service_host: str = Field("127.0.0.1", description="Service host.")
    ecommerce_service_port: int = Field(8001, description="Service port.")
    customer_service_host: str = Field("127.0.0.1", description="Service host.")
    customer_service_port: int = Field(8000, description="Service port.")
    ai_service_host: str = Field("127.0.0.1", description="AI service host.")
    ai_service_port: int = Field(8002, description="AI service port.")

    # Frontend (CORS allowlist is derived from the following addresses)
    user_frontend_host: str = Field("127.0.0.1", description="User frontend host.")
    user_frontend_port: int = Field(18100, description="User frontend port.")
    admin_frontend_host: str = Field("127.0.0.1", description="Admin frontend host.")
    admin_frontend_port: int = Field(18101, description="Admin frontend port.")

    # Conversation Settings
    conversation_idle_timeout_seconds: int = Field(
        600,
        description=(
            "Idle timeout for AI conversations; expired conversations are closed "
            "automatically."
        ),
    )
    message_merge_delay_ms: int = Field(
        1000, description="Debounce window for messages in AI conversations."
    )

    # Worker Settings
    max_retry_for_one_turn: int = Field(
        3, description="Maximum number of retry attempts for a single turn."
    )
    turn_worker_pull_interval_ms: int = Field(
        2000, description="Polling interval for the turn worker."
    )
    event_worker_pull_interval_ms: int = Field(
        2000, description="Polling interval for the event worker."
    )

    # Logging（按进程通用，配合 app_name 使用）
    log_dir: str = Field(
        "",
        description=(
            "Log file output directory; relative paths are resolved from the "
            "project root. Defaults to var/logs/{app_name}."
        ),
    )
    log_file_level: LogLevel = Field(
        "DEBUG", description="Minimum level for the file log handler."
    )
    log_console_level: LogLevel = Field(
        "INFO", description="Minimum level for the console log handler."
    )
    log_retention_days: int = Field(
        3, ge=1, description="Number of days to keep log files."
    )

    ai_timeout_seconds: int = Field(
        60, description="Timeout for requests to the AI service, in seconds."
    )

    # Redis
    redis_host: str = Field("127.0.0.1", description="Redis host.")
    redis_port: int = Field(6379, description="Redis port.")

    # LLM
    llm_model: str = Field("deepseek-flash", description="LLM model name.")
    llm_api_key: str = Field("", description="LLM API key.")
    llm_base_url: str = Field("https://api.deepseek.com", description="LLM base URL.")
    llm_timeout_seconds: int = Field(30, description="LLM request timeout in seconds.")
    llm_thinking_mode: bool = Field(False, description="LLM thinking mode enabled.")
    llm_max_output_attempts: int = Field(
        3, description="Maximum number of attempts for LLM to produce valid output."
    )

    # Jev (TypeSafe judge model)
    jevmodel_api_key: str = Field("", description="Jev model API key.")
    jevmodel_base_url: str = Field(
        "https://jevmodel.org", description="Jev model API root, without '/v1'."
    )
    jev_model: str = Field("jev-latest", description="Jev model name.")
    jev_timeout_seconds: float = Field(
        5.0, description="Jev request timeout in seconds."
    )

    # Agent run budget
    agent_max_steps: int = Field(
        48,
        description=(
            "Maximum LangGraph supersteps for one agent run. "
            "Each tool round costs about 4 supersteps: model + two tool-call-limit "
            "middleware nodes + tools, so 48 allows roughly 11 tool rounds. "
            "The langgraph default (10007) is effectively unlimited."
        ),
    )
    agent_run_timeout_seconds: int = Field(
        25,
        description=(
            "Wall-clock budget for one agent run, in seconds. "
            "Must be less than ai_timeout_seconds."
        ),
    )

    history_message_limit: int = Field(
        20, description="Maximum number of historical messages to retain."
    )
    history_character_budget: int = Field(
        12000, description="Maximum number of characters for historical messages."
    )

    ecommerce_timeout_seconds: int = Field(
        10, description="Timeout for requests to ecommerce-service, in seconds."
    )

    @property
    def resolved_log_dir(self) -> Path:
        """Log file output directory, falling back to var/logs/{app_name}."""
        configured = self.log_dir.strip()
        directory = (
            Path(configured).expanduser()
            if configured
            else PROJECT_ROOT / "var" / "logs" / self.app_name
        )
        if not directory.is_absolute():
            directory = PROJECT_ROOT / directory
        return directory

    @computed_field(description="Frontend origins allowed by CORS.")
    @property
    def frontend_origins(self) -> list[str]:
        return [
            *_expand_aliases(self.user_frontend_host, self.user_frontend_port),
            *_expand_aliases(self.admin_frontend_host, self.admin_frontend_port),
        ]

    def _postgres_url(self, database: str) -> str:
        """Build a PostgreSQL connection URL for the given database name."""

        user = quote(self.postgres_user, safe="")
        password = quote(self.postgres_password, safe="")
        quoted_database = quote(database, safe="")
        host = self.postgres_host
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"

        return (
            f"postgresql+psycopg://{user}:{password}"
            f"@{host}:{self.postgres_port}/{quoted_database}"
        )

    @computed_field(description="PostgreSQL connection URL.")
    @property
    def customer_database_url(self) -> str:
        return self._postgres_url(self.customer_service_db)

    @computed_field(description="PostgreSQL connection URL for ecommerce-service.")
    @property
    def ecommerce_database_url(self) -> str:
        return self._postgres_url(self.ecommerce_service_db)

    @computed_field(description="PostgreSQL connection URL for ai-service.")
    @property
    def ai_database_url(self) -> str:
        return self._postgres_url(self.ai_service_db)

    @computed_field(description="Customer service URL.")
    @property
    def customer_service_url(self) -> str:
        return f"http://{self.customer_service_host}:{self.customer_service_port}"

    @computed_field(description="Ecommerce service URL.")
    @property
    def ecommerce_service_url(self) -> str:
        return f"http://{self.ecommerce_service_host}:{self.ecommerce_service_port}"

    @computed_field(description="AI service URL.")
    @property
    def ai_service_url(self) -> str:
        return f"http://{self.ai_service_host}:{self.ai_service_port}"


@lru_cache
def get_settings() -> Settings:
    return Settings()


if __name__ == "__main__":
    settings = get_settings()

    print(settings.customer_database_url)
    print(settings.ai_service_url)
    print(settings.resolved_log_dir)
    print(settings.frontend_origins)
