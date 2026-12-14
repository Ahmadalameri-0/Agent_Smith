from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator


class MBPPTestResult(BaseModel):
    """JSON output format required for MBPP run_tests(code, test_list)."""

    success: bool = Field(
        ..., description="Whether all test assertions passed"
    )
    output: str = Field(
        ...,
        description="Execution stdout/stderr or assertion failure details"
    )


class CommandResult(BaseModel):
    """
    Output format required for SWE-bench run_command(command, workdir).
    """

    stdout: str = Field(default="")
    stderr: str = Field(default="")
    exit_code: int = Field(...)


class MCPServerConfig(BaseModel):
    """
    Configuration for connecting the sandbox to and MCP server
    (stdio or HTTP)."""

    transport: Literal["stdio", "http"] = Field(...)
    command: Optional[str] = Field(
        default=None,
        description="Command to launch stdio MCP server"
        "(e.g., 'python mcp_tools_mbpp.py)"
    )
    url: Optional[str] = Field(
        default=None,
        description="URL for streamable HTTP MCP server"
    )

    @model_validator(mode="after")
    def validate_transport_fields(self) -> "MCPServerConfig":
        if self.transport == "stdio" and not self.command:
            raise ValueError(
                "`command` is required when transport is 'stdio'."
            )
        if self.transport == "http" and not self.url:
            raise ValueError("`url` is required when transport is 'http'.")
        return self
