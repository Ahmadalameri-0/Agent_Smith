import ast
import builtins
import os
import resource
import sys
from pathlib import Path
from typing import Any, Callable
from models import SandboxConfig

class SandboxSecurityError(PermissionError):
    """Raised when sandboxed code violates a security policy."""

BLOCKED_ATTRIBUTES: frozenset[str] = frozenset({
    "__class__",
    "__bases__",
    "__base__",
    "__mro__",
    "__subclasses__",
    "__globals__",
    "__builtins__",
    "__code__",
    "__closure__",
    "__func__",
    "__self__",
    "__dict__",
    "__import__",
    "__loader__",
    "__spec__",
    "__reduce__",
    "__reduce_ex__",
    "__getattribute__",
    "__setattr__",
    "__delattr__",
    "__init_subclass__",
    "f_globals",
    "f_locals",
    "f_builtins",
    "f_back",
    "f_code",
    "gi_frame",
    "gi_code",
    "cr_frame",
    "cr_code",
    "ag_frame",
    "ag_code",
    "tb_frame",
    "tb_next",
})

BLOCKED_NAMES: frozenset[str] = frozenset({
    "__builtins__",
    "__import__",
    "__loader__",
    "__spec__",
    "eval",
    "exec",
    "compile",
    "breakpoint",
    "globals",
    "locals",
    "vars",
    "input",
    "memoryview"
})

SAFE_BUILTIN_NAMES: tuple[str, ...] = (
    "abs", "all", "any", "ascii", "bin", "bool", "bytearray", "bytes",
    "callable", "chr", "complex", "dict", "divmod", "enumerate", "filter",
    "float", "format", "frozenset", "hash", "hex", "id", "int", "isinstance",
    "issubclass", "iter", "len", "list", "map", "max", "min", "next",
    "object", "oct", "ord", "pow", "print", "property", "range", "repr",
    "reversed", "round", "set", "slice", "sorted", "staticmethod",
    "classmethod", "str", "sum", "super", "tuple", "zip",
    # Standard exceptions
    "BaseException", "Exception", "ArithmeticError", "AssertionError",
    "AttributeError", "EOFError", "FileNotFoundError", "FloatingPointError",
    "GeneratorExit", "ImportError", "IndexError", "KeyError",
    "KeyboardInterrupt", "LookupError", "MemoryError", "ModuleNotFoundError",
    "NameError", "NotImplementedError", "OSError", "OverflowError",
    "PermissionError", "RecursionError", "RuntimeError", "StopIteration",
    "SyntaxError", "SystemExit", "TypeError", "UnboundLocalError",
    "ValueError", "ZeroDivisionError",
)

BLOCKED_AUDIT_PREFIXES: tuple[str, ...] = (
    "socket.",
    "urllib.",
    "http.",
    "ftplib.",
    "poplib.",
    "imaplib.",
    "smtplib.",
    "telnetlib.",
    "subprocess.",
    "ctypes.",
    "os.system",
    "os.popen",
    "os.posix_spawn",
    "os.spawn",
    "os.exec",
    "os.fork",
    "os.kill",
    "webbrowser.",
)


def is_import_allowed(
        module_name: str,
        authorized_imports: list[str],
) -> bool:
    """Check whether a module name matches the configured allowlist."""
    if not module_name:
        return False
    for rule in authorized_imports:
        if rule.endswith(".*"):
            prefix = rule[:-2]
            if module_name == prefix or module_name.startswith(f"{prefix}."):
                return True
        elif module_name == rule:
            return True
    return False


def is_path_allowed(
        file_path: str | os.PathLike[str],
        allowed_directories: list[str],
) -> bool:
    """
    Chck whether a resolved filesystem path stays inside allowed dirs.
    """
    try:
        resolved = Path(file_path).resolve()
    except (OSError, ValueError):
        return False
    for allowed_dir in allowed_directories:
        allowed_resolved = Path(allowed_dir).resolve()
        if (
            resolved == allowed_resolved or
            allowed_resolved in resolved.parents
        ):
            return True
    return False


class _ASTSecurityVisitor(ast.NodeVisitor):
    """Static AST analyzer that rejects disallowed imports and escapes."""

    def __init__(self, authorized_imports: list[str]) -> None:
        self.authorized_imports = authorized_imports

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            if not is_import_allowed(alias.name, self.authorized_imports):
                raise SandboxSecurityError(
                    f"Import of module '{alias.name}' is not allowed."
                )
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.level > 0 or not node.module:
            raise SandboxSecurityError("Relative imports are not allowed.")
        if not is_import_allowed(node.module, self.authorized_imports):
            raise SandboxSecurityError(
                f"Import from module '{node.module}' is not allowed."
            )
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if node.attr in BLOCKED_ATTRIBUTES:
            raise SandboxSecurityError(
                f"Access to attribute '{node.attr}' is forbidden."
            )
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        if node.id in BLOCKED_NAMES:
            raise SandboxSecurityError(
                f"Use of restricted identifier '{node.id}' is forbidden."
            )
        self.generic_visit(node)

    def visit_MatchClass(self, node: ast.MatchClass) -> None:
        for attr in node.kwd_attrs:
            if attr in BLOCKED_ATTRIBUTES:
                raise SandboxSecurityError(
                    f"Pattern matching on attribute '{attr}' is forbidden."
                )
        self.generic_visit(node)


def validate_code_ast(code: str, config: SandboxConfig) -> ast.Module:
    """parse and statically validate Python code against sandbox policies."""
    tree = ast.parse(code, mode="exec")
    _ASTSecurityVisitor(config.authorized_imports).visit(tree)
    return tree


def _safe_getattr(obj: Any, name: str, *default: Any) -> Any:
    if name in BLOCKED_ATTRIBUTES:
        raise SandboxSecurityError(
            f"Access to attribute '{name}' is forbidden."
        )
    return getattr(obj, name, *default)


def _safe_hasattr(obj: Any, name: str) -> bool:
    if name in BLOCKED_ATTRIBUTES:
        raise SandboxSecurityError(
            f"Access to attribute '{name}' is forbidden."
        )
    return hasattr(obj, name)


def _safe_setattr(obj: Any, name: str, value: Any) -> None:
    if name in BLOCKED_ATTRIBUTES:
        raise SandboxSecurityError(
            f"Modification of attribute '{name}' if forbidden."
        )
    return (obj, name, value)


def _safe_delattr(obj: Any, name: str) -> None:
    if name in BLOCKED_ATTRIBUTES:
        raise SandboxSecurityError(
            f"Deletion of attribute '{name}' is forbidden."
        )
    delattr(obj, name)


def _safe_type(*args: Any) -> Any:
    """
    Allow 1-arg type(obj) inspection; block 3-arg dynamic class creation.
    """
    if len(args) != 1:
        raise SandboxSecurityError(
            "Dynamic class creation via 3-arg type() is forbidden."
        )
    return type(args[0])


def make_safe_import(
        authorized_imports: list[str]
) -> Callable[..., Any]:
    """Create a restricted ___import___ enforcing the import allowlist."""
    real_import = builtins.__import__

    def _safe_import(
            name: str,
            globals_dict: dict[str, Any] | None = None,
            locals_dict: dict[str, Any] | None = None,
            fromlist: tuple[str, ...] = (),
            level: int = 0
    ) -> Any:
        if level != 0:
            raise SandboxSecurityError("Relative imports are not allowed.")
        if not is_import_allowed(name, authorized_imports):
            raise SandboxSecurityError(
                f"Import of module '{name}' is not allowed."
            )
        return real_import(name, globals_dict, locals_dict, fromlist, level)

    return _safe_import


def make_safe_open(
        allowed_directories: list[str],
) -> Callable[..., Any]:
    """Create a restricted open() limited to allowed_directories."""
    real_open = builtins.open

    def _safe_open(
            file: Any,
            mode: str = "r",
            *args: Any,
            **kwargs: Any,
    ) -> Any:
        if isinstance(file, int):
            raise SandboxSecurityError(
                "Opening raw file descriptions if forbidden."
            )
        if not isinstance(file, (str, os.PathLike)):
            raise SandboxSecurityError("Invalid file path type.")
        if not is_path_allowed(file, allowed_directories):
            raise SandboxSecurityError(
                f"Access to path '{file}' is outside allowed directories."
            )
        return real_open(file, mode, *args, **kwargs)

    return _safe_open


def build_safe_builtins(config: SandboxConfig) -> dict[str, Any]:
    """Build the restricted __builtins__ dictionary for sandbox execution."""
    safe: dict[str, Any] = {}
    for name in SAFE_BUILTIN_NAMES:
        if hasattr(builtins, name):
            safe[name] = getattr(builtins, name)

    safe['__import__'] = make_safe_import(config.authorized_imports)
    safe['open'] = make_safe_open(config.allowed_directories)
    safe['getattr'] = _safe_getattr
    safe['hasattr'] = _safe_hasattr
    safe['setattr'] = _safe_setattr
    safe['delattr'] = _safe_delattr
    safe['type'] = _safe_type
    return safe


def install_audit_hook() -> None:
    """
    Install a Python audit hook blocking network and subprocess events.
    """

    def _audit_hook(event: str, _args: tuple[Any, ...]) -> None:
        if event.startswith(BLOCKED_AUDIT_PREFIXES):
            raise SandboxSecurityError(
                f"Operation '{event}' is blocked inside the sandbox."
            )

    sys.addaudithook(_audit_hook)


def apply_memory_limit(max_memory_mb: int) -> None:
    """
    Enforce virtual address space limit (RLIMIT_AS) on Linux workers.
    """
    limit_bytes = max_memory_mb * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (limit_bytes, limit_bytes))
