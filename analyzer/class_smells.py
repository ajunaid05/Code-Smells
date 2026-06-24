import ast
import re
from typing import List, Set
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell


class _ClassAttrVisitor(ast.NodeVisitor):
    def __init__(self):
        self.attributes: Set[str] = set()

    def visit_Assign(self, node: ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "self":
                self.attributes.add(target.attr)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign):
        if isinstance(node.target, ast.Attribute) and isinstance(node.target.value, ast.Name) and node.target.value.id == "self":
            self.attributes.add(node.target.attr)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        pass


def _method_prefix(name: str) -> str:
    for prefix in ("get_", "set_", "is_", "has_", "save_", "load_", "print_", "calc_", "compute_", "handle_", "process_", "update_", "delete_", "create_", "fetch_", "send_", "build_", "parse_", "validate_", "render_", "export_", "import_"):
        if name.startswith(prefix):
            return prefix
    return name.split("_")[0] if "_" in name else name[:4]


class ClassSmellAnalyzer(BaseSmellAnalyzer):
    """Large Class, God Class, Lazy Class, Data Class, Refused Bequest, Divergent Change."""

    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            methods = [c for c in node.body if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef))]
            num_methods = len(methods)
            attrs: Set[str] = set()
            for child in node.body:
                if isinstance(child, ast.Assign):
                    for t in child.targets:
                        if isinstance(t, ast.Name):
                            attrs.add(t.id)
                elif isinstance(child, ast.AnnAssign) and isinstance(child.target, ast.Name):
                    attrs.add(child.target.id)
            av = _ClassAttrVisitor()
            for m in methods:
                av.visit(m)
            attrs.update(av.attributes)
            num_attrs = len(attrs)

            if num_methods > 10 or num_attrs > 8:
                severity = "Medium"
                stype = "Large Class"
                if num_methods > 18 or num_attrs > 15:
                    stype = "God Class"
                    severity = "High"
                smells.append(
                    CodeSmell(
                        file_path, stype, node.name, node.lineno,
                        f"Class '{node.name}' has {num_methods} methods and {num_attrs} attributes. "
                        f"Split responsibilities into smaller types.",
                        severity,
                    )
                )

            if num_methods <= 1 and num_attrs >= 4:
                smells.append(
                    CodeSmell(
                        file_path, "Lazy Class", node.name, node.lineno,
                        f"Class '{node.name}' stores data ({num_attrs} fields) but exposes little behavior ({num_methods} methods).",
                        "Medium",
                    )
                )

            behavior = [m for m in methods if m.name not in ("__init__", "__post_init__", "__repr__", "__str__")]
            if num_attrs >= 3 and not behavior:
                smells.append(
                    CodeSmell(
                        file_path, "Data Class", node.name, node.lineno,
                        f"Class '{node.name}' is mostly a data holder with no real behavior beyond initialization.",
                        "Low",
                    )
                )

            prefixes = {_method_prefix(m.name) for m in methods if not m.name.startswith("__")}
            if len(prefixes) >= 5 and num_methods >= 6:
                smells.append(
                    CodeSmell(
                        file_path, "Divergent Change", node.name, node.lineno,
                        f"Class '{node.name}' mixes many unrelated concerns ({len(prefixes)} method families). "
                        f"Changes for one feature often touch unrelated methods.",
                        "Medium",
                    )
                )

            for m in methods:
                if self._is_refused_bequest(m):
                    smells.append(
                        CodeSmell(
                            file_path, "Refused Bequest", f"{node.name}.{m.name}()", m.lineno,
                            f"Method '{m.name}' overrides a parent contract but does not honor it (empty, pass, or NotImplemented).",
                            "Medium",
                        )
                    )
        return smells

    def _is_refused_bequest(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
        if not node.name.startswith(("set_", "update_", "save_", "handle_", "process_")):
            return False
        body = node.body
        if not body:
            return True
        if len(body) == 1:
            stmt = body[0]
            if isinstance(stmt, ast.Pass):
                return True
            if isinstance(stmt, ast.Raise) and isinstance(stmt.exc, ast.Call):
                func = stmt.exc.func
                if isinstance(func, ast.Name) and func.id == "NotImplementedError":
                    return True
            if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and stmt.value.value is Ellipsis:
                return True
        return False
