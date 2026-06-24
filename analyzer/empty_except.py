import ast
from typing import List
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell


class EmptyExceptVisitor(ast.NodeVisitor):
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.smells: List[CodeSmell] = []

    def visit_Try(self, node: ast.Try):
        for handler in node.handlers:
            body = handler.body
            is_bare = handler.type is None
            is_empty = len(body) == 0
            is_pass_only = len(body) == 1 and isinstance(body[0], ast.Pass)
            if is_bare or is_empty or is_pass_only:
                kind = "bare except" if is_bare else "empty except block"
                self.smells.append(
                    CodeSmell(
                        file_path=self.file_path,
                        smell_type="Empty Except",
                        scope="try/except",
                        line_number=handler.lineno,
                        description=(
                            f"Exception handler uses {kind} at line {handler.lineno}. "
                            f"Errors may be swallowed silently."
                        ),
                        severity="High" if is_bare else "Medium",
                    )
                )
        self.generic_visit(node)


class EmptyExceptAnalyzer(BaseSmellAnalyzer):
    """Detects bare except handlers and handlers that only contain pass."""

    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        visitor = EmptyExceptVisitor(file_path)
        visitor.visit(tree)
        return visitor.smells
