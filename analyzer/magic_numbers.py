import ast
from typing import List
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell

ALLOWED = {0, 1, -1, 0.0, 1.0, -1.0}
MIN_OCCURRENCES = 1


class MagicNumberVisitor(ast.NodeVisitor):
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.smells: List[CodeSmell] = []

    def visit_Constant(self, node: ast.Constant):
        if isinstance(node.value, (int, float)) and node.value not in ALLOWED:
            self.smells.append(
                CodeSmell(
                    file_path=self.file_path,
                    smell_type="Magic Number",
                    scope="literal",
                    line_number=node.lineno or 1,
                    description=(
                        f"Numeric literal {node.value!r} appears without a named constant. "
                        f"Readers cannot tell what this value represents."
                    ),
                    severity="Low",
                )
            )
        self.generic_visit(node)

    # Python < 3.8 compatibility path (Num nodes)
    def visit_Num(self, node: ast.Num):  # type: ignore[attr-defined]
        if node.n not in ALLOWED:
            self.smells.append(
                CodeSmell(
                    file_path=self.file_path,
                    smell_type="Magic Number",
                    scope="literal",
                    line_number=node.lineno or 1,
                    description=(
                        f"Numeric literal {node.n!r} appears without a named constant."
                    ),
                    severity="Low",
                )
            )
        self.generic_visit(node)


class MagicNumberAnalyzer(BaseSmellAnalyzer):
    """Detects unexplained numeric literals in code."""

    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        visitor = MagicNumberVisitor(file_path)
        visitor.visit(tree)
        return visitor.smells
