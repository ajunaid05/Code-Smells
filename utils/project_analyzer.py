"""Orchestrates Python AST analyzers and generic multi-language analyzers."""

from __future__ import annotations

import ast
import os
from dataclasses import dataclass
from typing import List, Optional

from analyzer.base_analyzer import CodeSmell
from analyzer.smell_catalog import enrich_smell
from analyzer.smell_registry import SmellRegistry
from utils.languages import detect_language, is_scannable
from utils.parser import read_source_file
from utils.paths import normalize_path


@dataclass
class ProjectAnalyzer:
    """Runs Python-specific and generic smell registries over a project tree."""

    python_registry: SmellRegistry
    generic_registry: SmellRegistry

    def reset_all(self) -> None:
        self.python_registry.reset_all()
        self.generic_registry.reset_all()

    def analyze_file(
        self,
        file_path: str,
        content: Optional[str] = None,
    ) -> List[CodeSmell]:
        file_path = normalize_path(file_path)
        language = detect_language(file_path)
        if language is None:
            return []

        if content is None:
            content = read_source_file(file_path)

        smells: List[CodeSmell] = []
        tree: ast.AST | None = None

        if language == "python":
            try:
                tree = ast.parse(content, filename=file_path)
            except SyntaxError as se:
                return [
                    enrich_smell(
                        CodeSmell(
                            file_path,
                            "Syntax Error",
                            "module",
                            se.lineno or 1,
                            f"Syntax error: {se.msg}",
                            "High",
                        )
                    )
                ]
            smells.extend(
                self.python_registry.run_file_analysis(
                    file_path, tree, content, language="python"
                )
            )

        smells.extend(
            self.generic_registry.run_file_analysis(
                file_path, tree, content, language=language
            )
        )
        return smells

    def scan_directory(self, folder_path: str) -> List[CodeSmell]:
        folder_path = normalize_path(folder_path)
        self.reset_all()
        file_smells: List[CodeSmell] = []

        for root_dir, dirs, files in os.walk(folder_path):
            dirs[:] = [
                d
                for d in dirs
                if d not in {".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build"}
            ]
            for name in files:
                path = normalize_path(os.path.join(root_dir, name))
                if not is_scannable(path):
                    continue
                try:
                    file_smells.extend(self.analyze_file(path))
                except OSError as exc:
                    file_smells.append(
                        enrich_smell(
                            CodeSmell(
                                path,
                                "File Access Error",
                                "io",
                                1,
                                f"Could not read file: {exc}",
                                "High",
                            )
                        )
                    )

        file_smells.extend(self.python_registry.finalize_analysis())
        file_smells.extend(self.generic_registry.finalize_analysis())
        return file_smells
