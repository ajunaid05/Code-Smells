import ast
from typing import List
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell

LINE_THRESHOLD = 40


def _function_line_span(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    if not node.body:
        return 0
    end = max(getattr(child, "end_lineno", node.lineno) for child in ast.walk(node))
    return end - node.lineno + 1


class LongMethodAnalyzer(BaseSmellAnalyzer):
    """Flags functions whose body spans too many source lines."""

    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            span = _function_line_span(node)
            if span <= LINE_THRESHOLD:
                continue
            smells.append(
                CodeSmell(
                    file_path=file_path,
                    smell_type="Long Method",
                    scope=f"{node.name}()",
                    line_number=node.lineno,
                    description=(
                        f"Function '{node.name}' spans {span} lines (limit is {LINE_THRESHOLD}). "
                        f"Long methods are harder to test and usually hide multiple responsibilities."
                    ),
                    severity="High" if span > 80 else "Medium",
                )
            )
        return smells
