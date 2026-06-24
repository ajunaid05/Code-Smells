import ast
from typing import List, Dict, Any, Optional

class CodeSmell:
    """
    Represents a detected code smell in a source file.
    """
    def __init__(
        self,
        file_path: str,
        smell_type: str,
        scope: str,
        line_number: int,
        description: str,
        severity: str = "Medium",
        suggestion: str = "",
    ):
        self.file_path = file_path          # Path to the source file
        self.smell_type = smell_type        # e.g., "Complex Method", "Feature Envy"
        self.scope = scope                  # e.g., "calculate_score()", "Student" class
        self.line_number = line_number      # Line number where the smell starts
        self.description = description      # Specific details about the smell
        self.severity = severity            # "Low", "Medium", or "High"
        self.suggestion = suggestion        # Refactoring / remediation advice

    def to_dict(self) -> Dict[str, Any]:
        """Converts the code smell object to a dictionary representation."""
        return {
            "file": self.file_path,
            "smell_type": self.smell_type,
            "scope": self.scope,
            "line": self.line_number,
            "description": self.description,
            "severity": self.severity,
            "suggestion": self.suggestion,
        }

    def __repr__(self) -> str:
        return f"CodeSmell({self.file_path}, {self.smell_type}, {self.scope}, Line {self.line_number}, {self.severity})"


class BaseSmellAnalyzer:
    """
    Abstract base class for all code smell detectors.
    Custom detectors must inherit from this and implement the analyze method.

    target:
        "python" — AST-based rules (Python only)
        "generic" — line/heuristic rules (all languages)
        "all" — runs on every scannable file
    """
    target: str = "python"

    def analyze(
        self,
        file_path: str,
        tree: Optional[ast.AST],
        content: str,
        language: str = "python",
    ) -> List[CodeSmell]:
        """
        Analyzes a single source file.

        Args:
            file_path: Path to the source file.
            tree: Parsed ast.AST for Python; None for other languages.
            content: Raw source text.
            language: Language id from utils.languages.detect_language().
        """
        return []

    def finalize(self) -> List[CodeSmell]:
        """
        Post-processing hook. Executed after all individual files in the project 
        have been analyzed. Useful for cross-file or aggregated analysis (e.g. Data Clumps).
        
        Returns:
            A list of detected CodeSmell objects found during cross-file analysis.
        """
        return []

    def reset(self):
        """
        Resets the internal state of the analyzer between fresh directory runs.
        """
        pass
