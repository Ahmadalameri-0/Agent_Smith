from pydantic import BaseModel, Field


class SandboxConfig(BaseModel):
    """
    Sandbox configuration for student solutions.

    Uses allowlist approach: only imports in authorized_imports are allowed.
    Everything else is blocked by default.
    """

    authorized_imports: list[str] = Field(
        default_factory=lambda: [
            "math", "math.*",
            "collections", "collections.*",
            "itertools", "re", "json",
            "typing", "typing.*",
            "functools", "operator",
            "heapq", "bisect", "copy",
            "string", "random",
            "datetime", "datetime.*",
            "array", "cmath",
        ]
    )
    allowed_directories: list[str] = Field(
        default_factory=lambda: ["/testbed", "/tmp/agent"]
    )
    max_execution_time_seconds: int = Field(default=30, gt=0)
    max_memory_mb: int = Field(default=512, gt=0)


class AgentLimits(BaseModel):
    """Hard execution limits enforced per task during evaluation."""

    max_iterations: int = Field(..., ge=0)
    max_input_tokens: int = Field(..., ge=0)
    max_output_tokens: int = Field(..., ge=0)
    timeout_seconds: int = Field(..., ge=0)

    @classmethod
    def for_swebench(cls) -> "AgentLimits":
        return cls(
            max_iterations=30,
            max_input_tokens=300_000,
            max_output_tokens=10_000,
            timeout_seconds=900
        )


class ProviderConfig(BaseModel):
    """
    Configuration for a single LLM API provider with multi-token rotation
    """

    name: str = Field(
        ...,
        description="Provider identifier (e.g., 'openrouter', 'groq')"
    )
    base_url: str = Field(..., description="OpenAI-compatible base URL")
    model_name: str = Field(
        ...,
        description="Default model identifier for this provider"
    )
    api_key_env_vars: list[str] = Field(
        default=list,
        description="Environment variable names holding API keys for rotation"
        " (never store raw keys)"
    )
    max_retries: int = Field(default=3, ge=0)
    request_timeout_seconds: float = Field(default=60.0, gt=0)


class LLMConfig(BaseModel):
    """Top-level LLM orchestration settings across multiple providers."""

    providers: list[ProviderConfig] = Field(default_factory=list)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    stop_sequences: list[str] = Field(
        default_factory=lambda: ["<end_code>", "</tool_call>"]
    )
