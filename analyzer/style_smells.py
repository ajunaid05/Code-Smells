from typing import List
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell


class StyleSmellAnalyzer(BaseSmellAnalyzer):
    """Lightweight file-level style checks that can be auto-fixed safely."""

    target = "all"

    def analyze(self, file_path: str, tree, content: str, language: str = "python") -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        lines = content.splitlines(keepends=True)
        trailing_lines = [
            i + 1 for i, line in enumerate(lines) if line.rstrip("\r\n") != line.rstrip()
        ]
        if trailing_lines:
            smells.append(
                CodeSmell(
                    file_path=file_path,
                    smell_type="Trailing Whitespace",
                    scope="file",
                    line_number=trailing_lines[0],
                    description=(
                        f"Trailing whitespace on {len(trailing_lines)} line(s), "
                        f"starting at line {trailing_lines[0]}."
                    ),
                    severity="Low",
                )
            )

        blank_run_start = None
        blank_count = 0
        for i, line in enumerate(lines, start=1):
            if line.strip() == "":
                blank_count += 1
                if blank_run_start is None:
                    blank_run_start = i
            elif blank_count > 2:
                smells.append(
                    CodeSmell(
                        file_path=file_path,
                        smell_type="Extra Blank Lines",
                        scope="file",
                        line_number=blank_run_start or i,
                        description=(
                            f"{blank_count} consecutive blank lines starting at line {blank_run_start}."
                        ),
                        severity="Low",
                    )
                )
                blank_run_start = None
                blank_count = 0
            else:
                blank_run_start = None
                blank_count = 0

        if content and not content.endswith("\n"):
            smells.append(
                CodeSmell(
                    file_path=file_path,
                    smell_type="Missing Final Newline",
                    scope="file",
                    line_number=max(1, len(lines)),
                    description="File does not end with a newline.",
                    severity="Low",
                )
            )

        return smells
