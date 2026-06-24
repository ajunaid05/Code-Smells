import ast
from typing import List
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell
from analyzer.smell_catalog import enrich_smell
from utils.paths import normalize_path

class SmellRegistry:
    """
    Registry for managing and executing active Code Smell Analyzers.
    """
    def __init__(self):
        self.analyzers: List[BaseSmellAnalyzer] = []

    def register(self, analyzer: BaseSmellAnalyzer):
        """Registers a code smell analyzer instance."""
        self.analyzers.append(analyzer)

    def reset_all(self):
        """Resets the state of all registered analyzers."""
        for analyzer in self.analyzers:
            analyzer.reset()

    def run_file_analysis(
        self,
        file_path: str,
        tree: ast.AST | None,
        content: str,
        language: str = "python",
    ) -> List[CodeSmell]:
        """Runs registered analyzers whose target matches this file's language."""
        file_path = normalize_path(file_path)
        is_python = language == "python"
        file_smells = []
        for analyzer in self.analyzers:
            target = getattr(analyzer, "target", "python")
            if target == "all":
                pass
            elif is_python and target not in ("python", "all"):
                continue
            elif not is_python and target not in ("generic", "all"):
                continue
            try:
                smells = analyzer.analyze(file_path, tree, content, language=language)
                file_smells.extend(enrich_smell(s) for s in smells)
            except Exception as e:
                print(
                    f"Error executing analyzer '{analyzer.__class__.__name__}' "
                    f"on '{file_path}': {e}"
                )
        return file_smells

    def finalize_analysis(self) -> List[CodeSmell]:
        """
        Performs global analysis steps across all scanned files and collects
        any aggregated or cross-file code smells.
        
        Returns:
            A list of code smells detected globally (e.g. Data Clumps).
        """
        global_smells = []
        for analyzer in self.analyzers:
            try:
                smells = analyzer.finalize()
                global_smells.extend(enrich_smell(s) for s in smells)
            except Exception as e:
                print(f"Error finalizing analyzer '{analyzer.__class__.__name__}': {e}")
        return global_smells
