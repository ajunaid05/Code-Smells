"""Analysis entry points (delegates to ProjectAnalyzer)."""

from typing import List, Optional

from analyzer.base_analyzer import CodeSmell
from utils.project_analyzer import ProjectAnalyzer


def analyze_file(
    analyzer: ProjectAnalyzer,
    file_path: str,
    content: Optional[str] = None,
) -> List[CodeSmell]:
    return analyzer.analyze_file(file_path, content)


def scan_directory(analyzer: ProjectAnalyzer, folder_path: str) -> List[CodeSmell]:
    return analyzer.scan_directory(folder_path)
