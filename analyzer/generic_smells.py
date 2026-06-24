"""Language-agnostic smell detectors (heuristic / line-based)."""

from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple

from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell
from analyzer.generic_utils import (
    ALLOWED_NUMBERS,
    COMMENTED_CODE_HINTS,
    EMPTY_CATCH,
    MAGIC_NUMBER,
    TODO_MARKERS,
    count_parameters_on_signature,
    find_function_blocks,
    scan_line_nesting_depths,
)
LONG_LINE = 120
LONG_FILE = 500
LONG_METHOD_LINES = 40
LONG_METHOD_HIGH = 80
LONG_PARAM = 5
LONG_PARAM_HIGH = 8
NEST_THRESHOLD = 4
NEST_HIGH = 6
DUPLICATE_MIN_LINES = 4
DUPLICATE_MIN_CHARS = 80


def _skip_python(language: str) -> bool:
    """Python uses dedicated AST analyzers for these smell types."""
    return language == "python"


class GenericLongLineAnalyzer(BaseSmellAnalyzer):
    target = "generic"

    def analyze(self, file_path: str, tree, content: str, language: str = "generic") -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for i, line in enumerate(content.splitlines(), start=1):
            if len(line.rstrip("\r\n")) > LONG_LINE:
                smells.append(
                    CodeSmell(
                        file_path,
                        "Long Line",
                        "line",
                        i,
                        f"Line exceeds {LONG_LINE} characters ({len(line)}).",
                        "Low",
                    )
                )
                break
        return smells


class GenericLongFileAnalyzer(BaseSmellAnalyzer):
    target = "generic"

    def analyze(self, file_path: str, tree, content: str, language: str = "generic") -> List[CodeSmell]:
        count = content.count("\n") + (1 if content and not content.endswith("\n") else 0)
        if count <= LONG_FILE:
            return []
        return [
            CodeSmell(
                file_path,
                "Long File",
                "file",
                1,
                f"File has {count} lines (limit is {LONG_FILE}). Consider splitting modules.",
                "Medium" if count <= 800 else "High",
            )
        ]


class GenericLongMethodAnalyzer(BaseSmellAnalyzer):
    target = "generic"

    def analyze(self, file_path: str, tree, content: str, language: str = "generic") -> List[CodeSmell]:
        if _skip_python(language):
            return []
        lines = content.splitlines()
        smells: List[CodeSmell] = []
        for block in find_function_blocks(lines):
            if block.line_count <= LONG_METHOD_LINES:
                continue
            smells.append(
                CodeSmell(
                    file_path,
                    "Long Method",
                    f"{block.name}()",
                    block.start_line,
                    (
                        f"Function '{block.name}' spans ~{block.line_count} lines "
                        f"(limit is {LONG_METHOD_LINES})."
                    ),
                    "High" if block.line_count > LONG_METHOD_HIGH else "Medium",
                )
            )
        return smells


class GenericLongParameterListAnalyzer(BaseSmellAnalyzer):
    target = "generic"

    def analyze(self, file_path: str, tree, content: str, language: str = "generic") -> List[CodeSmell]:
        if _skip_python(language):
            return []
        smells: List[CodeSmell] = []
        for i, line in enumerate(content.splitlines(), start=1):
            n = count_parameters_on_signature(line)
            if n <= LONG_PARAM:
                continue
            smells.append(
                CodeSmell(
                    file_path,
                    "Long Parameter List",
                    "signature",
                    i,
                    f"Signature lists {n} parameters (limit is {LONG_PARAM}).",
                    "High" if n > LONG_PARAM_HIGH else "Medium",
                )
            )
        return smells


class GenericDeepNestingAnalyzer(BaseSmellAnalyzer):
    target = "generic"

    def analyze(self, file_path: str, tree, content: str, language: str = "generic") -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        reported: Set[int] = set()
        for line_no, depth in scan_line_nesting_depths(content.splitlines()):
            if depth <= NEST_THRESHOLD or line_no in reported:
                continue
            reported.add(line_no)
            smells.append(
                CodeSmell(
                    file_path,
                    "Deep Nesting",
                    "block",
                    line_no,
                    f"Estimated nesting depth is {depth} (limit is {NEST_THRESHOLD}).",
                    "High" if depth > NEST_HIGH else "Medium",
                )
            )
        return smells


class GenericMagicNumberAnalyzer(BaseSmellAnalyzer):
    target = "generic"

    def analyze(self, file_path: str, tree, content: str, language: str = "generic") -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for i, line in enumerate(content.splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith(("#", "//", "/*", "*", "--", "'")):
                continue
            for m in MAGIC_NUMBER.finditer(line):
                val = m.group(1)
                if val in ALLOWED_NUMBERS:
                    continue
                smells.append(
                    CodeSmell(
                        file_path,
                        "Magic Number",
                        "literal",
                        i,
                        f"Numeric literal {val!r} may need a named constant.",
                        "Low",
                    )
                )
        return smells[:15]


class GenericTodoAnalyzer(BaseSmellAnalyzer):
    target = "generic"

    def analyze(self, file_path: str, tree, content: str, language: str = "generic") -> List[CodeSmell]:
        if _skip_python(language):
            return []
        smells: List[CodeSmell] = []
        for i, line in enumerate(content.splitlines(), start=1):
            if TODO_MARKERS.search(line) and (
                line.strip().startswith(("#", "//", "/*", "*", "--", "'"))
                or "TODO" in line.upper()
            ):
                smells.append(
                    CodeSmell(
                        file_path,
                        "Comments",
                        "comment",
                        i,
                        "TODO/FIXME-style marker found; track work in an issue tracker.",
                        "Low",
                    )
                )
        return smells[:10]


class GenericCommentedCodeAnalyzer(BaseSmellAnalyzer):
    target = "generic"

    def analyze(self, file_path: str, tree, content: str, language: str = "generic") -> List[CodeSmell]:
        if _skip_python(language):
            return []
        smells: List[CodeSmell] = []
        for i, line in enumerate(content.splitlines(), start=1):
            if COMMENTED_CODE_HINTS.match(line):
                smells.append(
                    CodeSmell(
                        file_path,
                        "Comments",
                        "comment",
                        i,
                        "Line looks like commented-out code; remove or restore it.",
                        "Low",
                    )
                )
        return smells[:8]


class GenericEmptyCatchAnalyzer(BaseSmellAnalyzer):
    target = "generic"

    def analyze(self, file_path: str, tree, content: str, language: str = "generic") -> List[CodeSmell]:
        if _skip_python(language):
            return []
        smells: List[CodeSmell] = []
        for m in EMPTY_CATCH.finditer(content):
            line = content[: m.start()].count("\n") + 1
            smells.append(
                CodeSmell(
                    file_path,
                    "Empty Except",
                    "catch",
                    line,
                    "Empty or no-op exception handler swallows errors silently.",
                    "High",
                )
            )
        return smells


class GenericDuplicateBlockAnalyzer(BaseSmellAnalyzer):
    """Cross-file duplicate line-block detection (normalized text)."""

    target = "generic"

    def __init__(self) -> None:
        self._blocks: Dict[str, List[Tuple[str, int, str]]] = defaultdict(list)

    def reset(self) -> None:
        self._blocks.clear()

    def analyze(self, file_path: str, tree, content: str, language: str = "generic") -> List[CodeSmell]:
        lines = content.splitlines()
        i = 0
        while i < len(lines):
            block: List[str] = []
            start = i
            while i < len(lines):
                s = lines[i].strip()
                if not s or s.startswith(("#", "//", "/*", "*")):
                    if block:
                        break
                    i += 1
                    continue
                block.append(s)
                i += 1
                if len(block) >= DUPLICATE_MIN_LINES:
                    break
            if len(block) >= DUPLICATE_MIN_LINES:
                text = "\n".join(block)
                if len(text) >= DUPLICATE_MIN_CHARS:
                    key = hashlib.sha256(text.encode()).hexdigest()
                    self._blocks[key].append((file_path, start + 1, text[:60]))
            if i == start:
                i += 1
        return []

    def finalize(self) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        for _key, occurrences in self._blocks.items():
            if len(occurrences) < 2:
                continue
            first = occurrences[0]
            others = len(occurrences) - 1
            smells.append(
                CodeSmell(
                    first[0],
                    "Duplicate Code",
                    "block",
                    first[1],
                    (
                        f"Similar {DUPLICATE_MIN_LINES}+ line block appears "
                        f"{len(occurrences)} time(s) across the project."
                    ),
                    "Medium",
                )
            )
            if len(smells) >= 20:
                break
        return smells
