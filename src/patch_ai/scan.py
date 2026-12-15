"""Find missing module attributes directly from the code, without an LLM."""
import ast
import importlib
import sys
from pathlib import Path

from patch_ai.verify import LIBRARIES, STDLIB_MODULES, Claim, is_verified

# Their names differ between operating systems, so a miss here proves nothing.
PLATFORM_MODULES = {"os", "sys", "subprocess"}


def imported_modules(tree: ast.AST) -> dict[str, str]:
    """Map the name used in the file to the module it was imported as."""
    found: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found[alias.asname or alias.name] = alias.name
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            for alias in node.names:
                full = f"{node.module}.{alias.name}"
                if full.split(".")[0] in LIBRARIES:
                    found[alias.asname or alias.name] = full
    return {
        name: module
        for name, module in found.items()
        if module.split(".")[0] in LIBRARIES
        or (module in STDLIB_MODULES and module not in PLATFORM_MODULES)
    }


def rebound_names(tree: ast.AST) -> set[str]:
    """Names the file also uses for variables, parameters or definitions."""
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            names.add(node.id)
        elif isinstance(node, ast.arg):
            names.add(node.arg)
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            names.add(node.name)
    return names


def guarded_nodes(tree: ast.AST) -> set[int]:
    """Code inside try or if blocks may be deliberately optional."""
    skipped: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Try | ast.If | ast.IfExp):
            skipped.update(id(child) for child in ast.walk(node))
    return skipped


def dotted(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{dotted(node.value)}.{node.attr}"
    return ""


def is_submodule(name: str) -> bool:
    try:
        importlib.import_module(name)
    except ImportError:
        return False
    return True


def scan(source: str, all_paths: list[str]) -> list[Claim]:
    """Return only the module attributes that are confirmed to be missing."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    modules = imported_modules(tree)
    rebound = rebound_names(tree)
    skipped = guarded_nodes(tree)
    stored = {
        dotted(n) for n in ast.walk(tree)
        if isinstance(n, ast.Attribute) and not isinstance(n.ctx, ast.Load)
    }
    claims = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Attribute) or id(node) in skipped:
            continue
        owner = dotted(node.value)
        module = modules.get(owner)
        if module is None or owner.split(".")[0] in rebound:
            continue
        # Private names change between versions, so a miss proves nothing.
        if dotted(node) in stored or node.attr.startswith("_"):
            continue
        claim = Claim(
            line=node.end_lineno or node.lineno,
            kind="library" if module.split(".")[0] in LIBRARIES else "builtin",
            owner=module,
            name=node.attr,
            reason="Found by reading the code; the module has no such name.",
        )
        if not is_verified(claim, source, lambda _: [], all_paths):
            continue
        if not is_submodule(f"{module}.{node.attr}"):
            claims.append(claim)
    return sorted(claims, key=lambda c: c.line)


if __name__ == "__main__":
    for file in sys.argv[1:]:
        for c in scan(Path(file).read_text(), []):
            print(f"{file}:{c.line} {c.owner} has no {c.name}")
