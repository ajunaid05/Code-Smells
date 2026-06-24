import ast
from typing import List
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell


class RedundantPassVisitor(ast.NodeVisitor):
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.smells: List[CodeSmell] = []

    def _check_body(self, body: list, scope: str, parent_lineno: int):
        if len(body) == 1 and isinstance(body[0], ast.Pass):
            self.smells.append(
                CodeSmell(
                    file_path=self.file_path,
                    smell_type="Redundant Pass",
                    scope=scope,
                    line_number=body[0].lineno,
                    description=(
                        f"Lone 'pass' in {scope} can be removed or replaced with '...' for an intentional stub."
                    ),
                    severity="Low",
                )
            )

    def visit_FunctionDef(self, node: ast.FunctionDef):
        scope = f"{node.name}()"
        self._check_body(node.body, scope, node.lineno)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        scope = f"{node.name}()"
        self._check_body(node.body, scope, node.lineno)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):
        self._check_body(node.body, f"class {node.name}", node.lineno)
        self.generic_visit(node)


class RedundantPassAnalyzer(BaseSmellAnalyzer):
    """Detects function or class bodies that contain only a pass statement."""

    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        visitor = RedundantPassVisitor(file_path)
        visitor.visit(tree)
        return visitor.smells
