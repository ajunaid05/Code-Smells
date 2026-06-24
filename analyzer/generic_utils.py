"""Shared heuristics for language-agnostic smell detection."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

# Function / method entry points across common languages
FUNC_LINE = re.compile(
    r"^\s*(?:"
    r"(?:(?:public|private|protected|internal|static|async|export|virtual|override|"
    r"abstract|final|inline|extern|unsafe|mut|const|fun)\s+)*"
    r"(?:def|async\s+def|function|func|fn|sub|procedure)\s+[\w.<>\[\]]+|"
    r"(?:public|private|protected|static|\s)*[\w<>\[\],\s.&]+\s+[\w.]+\s*\([^;{]*\)\s*(?:\{|=>|throws)?|"
    r"^\s*[\w.]+\s*:=\s*func|"
    r"^\s*let\s+[\w.]+\s*=\s*(?:async\s*)?\([^)]*\)\s*=>"
    r")",
    re.IGNORECASE,
)

COMMENT_PREFIXES = ("#", "//", "/*", "--", "'")
BLOCK_COMMENT_END = re.compile(r"\*/")

MAGIC_NUMBER = re.compile(
    r"(?<![\w.])"
    r"(?!(?:0x[0-9a-fA-F]+)\b)"
    r"(-?(?:\d+\.\d+|\d+))"
    r"(?![\w.])"
)

ALLOWED_NUMBERS = frozenset({"0", "1", "-1", "0.0", "1.0", "-1.0", "2", "10", "100"})

TODO_MARKERS = re.compile(
    r"\b(?:TODO|FIXME|HACK|XXX|BUG|OPTIMIZE|REVIEW)\b",
    re.IGNORECASE,
)

COMMENTED_CODE_HINTS = re.compile(
    r"^\s*(?:#|//|/\*)\s*(?:if|for|while|def|class|function|return|import|include|"
    r"public|private|var|let|const|switch|case|try|catch)\b",
    re.IGNORECASE,
)

EMPTY_CATCH = re.compile(
    r"catch\s*(?:\([^)]*\))?\s*\{\s*\}|"
    r"except\s*(?::[^:{\n]*)?\s*:\s*(?:pass|\.\.\.)?\s*$|"
    r"except\s*:\s*(?:pass|\.\.\.)?\s*$",
    re.IGNORECASE | re.MULTILINE,
)

BRACE_OPEN = re.compile(r"[{\[(]")
BRACE_CLOSE = re.compile(r"[}\])]")


@dataclass
class FunctionBlock:
    name: str
    start_line: int
    end_line: int

    @property
    def line_count(self) -> int:
        return self.end_line - self.start_line + 1


def _extract_name(line: str) -> str:
    m = re.search(
        r"(?:def|function|func|fn|sub)\s+([\w.]+)|"
        r"([\w.]+)\s*\([^;{]*\)\s*(?:\{|=>)|"
        r"([\w.]+)\s*:=\s*func",
        line,
        re.IGNORECASE,
    )
    if m:
        return next(g for g in m.groups() if g) or "function"
    return "function"


def find_function_blocks(lines: List[str]) -> List[FunctionBlock]:
    """Approximate function boundaries from signature-like lines."""
    blocks: List[FunctionBlock] = []
    starts: List[Tuple[int, str]] = []
    for i, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith(COMMENT_PREFIXES[:2]):
            continue
        if FUNC_LINE.match(line):
            starts.append((i, _extract_name(line)))

    for idx, (start, name) in enumerate(starts):
        end = (starts[idx + 1][0] - 1) if idx + 1 < len(starts) else len(lines)
        if end >= start:
            blocks.append(FunctionBlock(name, start, end))
    return blocks


def nesting_depth_for_line(line: str, base_indent: int = 0) -> int:
    """Estimate nesting from braces and leading whitespace (4-space tab width)."""
    stripped = line.lstrip()
    if not stripped or stripped.startswith(COMMENT_PREFIXES):
        return 0
    indent = len(line) - len(stripped)
    indent_level = indent // 4 if indent else 0
    opens = len(BRACE_OPEN.findall(line))
    closes = len(BRACE_CLOSE.findall(line))
    return max(indent_level, opens - closes) + base_indent


def scan_line_nesting_depths(lines: List[str]) -> List[Tuple[int, int]]:
    """Return (line_number, depth) pairs where depth exceeds thresholds."""
    depth = 0
    peaks: List[Tuple[int, int]] = []
    for i, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            continue
        opens = BRACE_OPEN.findall(line)
        closes = BRACE_CLOSE.findall(line)
        for _ in opens:
            depth += 1
            peaks.append((i, depth))
        for _ in closes:
            depth = max(0, depth - 1)
        indent = (len(line) - len(line.lstrip())) // 4
        combined = depth + indent
        if indent and not opens:
            peaks.append((i, combined))
    return peaks


def count_parameters_on_signature(line: str) -> int:
    """Count comma-separated parameters on a function signature line."""
    depth = 0
    start = -1
    for i, ch in enumerate(line):
        if ch == "(":
            depth += 1
            if depth == 1:
                start = i + 1
        elif ch == ")":
            depth -= 1
            if depth == 0 and start >= 0:
                inner = line[start:i].strip()
                if not inner:
                    return 0
                parts = [p.strip() for p in inner.split(",") if p.strip()]
                return len(parts)
    return 0
