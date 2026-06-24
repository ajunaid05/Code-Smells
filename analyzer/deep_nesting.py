import ast
from typing import List
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell

NEST_THRESHOLD = 4
NEST_NODES = (ast.If, ast.For, ast.While, ast.With, ast.Try)


class DeepNestingVisitor(ast.NodeVisitor):
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.smells: List[CodeSmell] = []
        self.depth = 0
        self.max_depth = 0
        self.reported_at: set[int] = set()

    def _enter_block(self, node: ast.AST):
        self.depth += 1
        if self.depth > NEST_THRESHOLD and node.lineno not in self.reported_at:
            self.reported_at.add(node.lineno)
            self.smells.append(
                CodeSmell(
                    file_path=self.file_path,
                    smell_type="Deep Nesting",
                    scope="block",
                    line_number=node.lineno,
                    description=(
                        f"Control-flow nesting depth is {self.depth} (limit is {NEST_THRESHOLD}). "
                        f"Deeply nested code is difficult to follow and test."
                    ),
                    severity="High" if self.depth > 5 else "Medium",
                )
            )
        self.generic_visit(node)
        self.depth -= 1

    def visit_If(self, node: ast.If):
        self._enter_block(node)

    def visit_For(self, node: ast.For):
        self._enter_block(node)

    def visit_While(self, node: ast.While):
        self._enter_block(node)

    def visit_With(self, node: ast.With):
        self._enter_block(node)

    def visit_Try(self, node: ast.Try):
        self._enter_block(node)


class DeepNestingAnalyzer(BaseSmellAnalyzer):
    """Flags blocks nested deeper than the configured threshold."""

    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        visitor = DeepNestingVisitor(file_path)
        visitor.visit(tree)
        return visitor.smells
