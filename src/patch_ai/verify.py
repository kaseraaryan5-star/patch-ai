"""Check an LLM's claims against facts instead of trusting the model."""
import ast
import builtins
import importlib
from collections.abc import Callable

from pydantic import BaseModel

BUILTIN_TYPES = {
    "list", "dict", "str", "set", "tuple", "int", "float", "bytes", "bool",
}
STDLIB_CLASSES = {
    "datetime.datetime", "datetime.date", "datetime.timedelta", "pathlib.Path",
}
STDLIB_MODULES = {
    "os", "sys", "json", "time", "math", "re", "random", "datetime", "pathlib",
    "itertools", "functools", "collections", "string", "shutil", "subprocess",
    "logging",
}
# Importing a library runs its code, so only trusted names are imported.
LIBRARIES = {"defusedxml", "requests"}


class Claim(BaseModel):
    line: int
    kind: str  # "builtin", "module" or "library"
    owner: str  # list, os, a repo module name, or a library module
    name: str  # the attribute that supposedly does not exist
    reason: str


class Claims(BaseModel):
    claims: list[Claim]


def defined_names(source: str) -> set[str] | None:
    """Every name a module defines or imports; None if that cannot be known."""
    if "globals()" in source or "setattr(" in source or "__dict__" in source:
        return None
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    for node in tree.body:
        is_func = isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
        if is_func and node.name == "__getattr__":
            return None
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            names.add(node.name)
        elif isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store):
            names.add(node.attr)
        elif isinstance(node, ast.Import | ast.ImportFrom):
            for alias in node.names:
                if alias.name == "*":
                    return None
                names.add((alias.asname or alias.name).split(".")[0])
        elif isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
        elif isinstance(node, ast.Global | ast.Nonlocal):
            names.update(node.names)
    return names


def resolve_owner(owner: str) -> object | None:
    if owner in BUILTIN_TYPES:
        return getattr(builtins, owner)
    if owner in STDLIB_CLASSES:
        module_name, class_name = owner.split(".")
        return getattr(importlib.import_module(module_name), class_name)
    if owner in STDLIB_MODULES:
        return importlib.import_module(owner)
    return None


def verify_builtin(claim: Claim) -> bool:
    owner = resolve_owner(claim.owner)
    return owner is not None and not hasattr(owner, claim.name)


def module_aliases(source: str, module: str) -> set[str]:
    """The names under which this file refers to the given module."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    aliases: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == module:
                    aliases.add(alias.asname or alias.name)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            for alias in node.names:
                if f"{node.module}.{alias.name}" == module:
                    aliases.add(alias.asname or alias.name)
    return aliases


def verify_library(claim: Claim, source: str, all_paths: list[str]) -> bool:
    """True only if an installed, trusted library really lacks the name."""
    top = claim.owner.split(".")[0]
    if top not in LIBRARIES:
        return False
    for path in all_paths:  # a repo file with the same name could be imported
        if f"{top}.py" == path.split("/")[-1] or top in path.split("/")[:-1]:
            return False
    line = source.splitlines()[claim.line - 1]
    aliases = module_aliases(source, claim.owner)
    if not any(f"{alias}.{claim.name}" in line for alias in aliases):
        return False  # the line does not use this module
    try:
        module = importlib.import_module(claim.owner)
    except ImportError:
        return False
    if hasattr(module, claim.name):
        return False
    try:  # a submodule that is not loaded yet still exists
        importlib.import_module(f"{claim.owner}.{claim.name}")
    except ImportError:
        return True
    return False


def verify_module(claim: Claim, modules: list[str], all_paths: list[str]) -> bool:
    """True only if the repo module exists and really lacks the name."""
    if not modules:
        return False
    owner, name = claim.owner.replace(".", "/"), claim.name
    sub = (f"{owner}/{name}.py", f"{owner}/{name}/__init__.py")
    for path in all_paths:
        if any(path == s or path.endswith("/" + s) for s in sub):
            return False
    for source in modules:
        names = defined_names(source)
        if names is None or name in names:
            return False
    return True


def is_verified(
    claim: Claim,
    source: str,
    repo_modules: Callable[[str], list[str]],
    all_paths: list[str],
) -> bool:
    """A claim counts only if a script confirms it."""
    lines = source.splitlines()
    if not 1 <= claim.line <= len(lines):
        return False
    if f".{claim.name}" not in lines[claim.line - 1]:
        return False  # hallucinated line or name
    if claim.kind == "builtin":
        return verify_builtin(claim)
    if claim.kind == "module":
        return verify_module(claim, repo_modules(claim.owner), all_paths)
    if claim.kind == "library":
        return verify_library(claim, source, all_paths)
    return False
