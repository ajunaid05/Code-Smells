import ast
from typing import List
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell

PARAM_THRESHOLD = 5


class LongParameterListAnalyzer(BaseSmellAnalyzer):
    """Flags functions with too many parameters (excluding self/cls)."""

    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            params = [a for a in node.args.args if a.arg not in ("self", "cls")]
            if len(params) <= PARAM_THRESHOLD:
                continue
            smells.append(
                CodeSmell(
                    file_path=file_path,
                    smell_type="Long Parameter List",
                    scope=f"{node.name}()",
                    line_number=node.lineno,
                    description=(
                        f"Function '{node.name}' has {len(params)} parameters "
                        f"(limit is {PARAM_THRESHOLD}). Large parameter lists are hard to read and maintain."
                    ),
                    severity="High" if len(params) > 8 else "Medium",
                )
            )
        return smells
