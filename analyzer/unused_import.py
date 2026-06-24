import ast
from typing import Dict, List, Set, Tuple
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell


class _ImportCollector(ast.NodeVisitor):
    def __init__(self):
        self.imports: List[Tuple[str, int, ast.AST]] = []

    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            name = alias.asname or alias.name.split(".")[0]
            self.imports.append((name, node.lineno, node))
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        for alias in node.names:
            if alias.name == "*":
                continue
            name = alias.asname or alias.name
            self.imports.append((name, node.lineno, node))
        self.generic_visit(node)


class _NameUsageCollector(ast.NodeVisitor):
    def __init__(self):
        self.used: Set[str] = set()

    def visit_Import(self, node: ast.Import):
        pass

    def visit_ImportFrom(self, node: ast.ImportFrom):
        pass

    def visit_Name(self, node: ast.Name):
        if isinstance(node.ctx, ast.Load):
            self.used.add(node.id)
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute):
        root = node.value
        while isinstance(root, ast.Attribute):
            root = root.value
        if isinstance(root, ast.Name):
            self.used.add(root.id)
        self.generic_visit(node)


class UnusedImportAnalyzer(BaseSmellAnalyzer):
    """Flags import statements whose symbols are never used in the module."""

    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        imports = _ImportCollector()
        imports.visit(tree)
        usage = _NameUsageCollector()
        usage.visit(tree)

        smells: List[CodeSmell] = []
        seen_lines: Set[int] = set()
        for name, lineno, _ in imports.imports:
            if name in usage.used or lineno in seen_lines:
                continue
            seen_lines.add(lineno)
            smells.append(
                CodeSmell(
                    file_path=file_path,
                    smell_type="Unused Import",
                    scope=name,
                    line_number=lineno,
                    description=f"Imported name '{name}' is never used in this module.",
                    severity="Low",
                )
            )
        return smells
