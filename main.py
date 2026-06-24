import tkinter as tk
from gui import SmellDetectorGUI
from analyzer.smell_registry import SmellRegistry
from analyzer.feature_envy import FeatureEnvyAnalyzer
from analyzer.complex_method import ComplexMethodAnalyzer
from analyzer.data_clumps import DataClumpsAnalyzer
from analyzer.long_parameter_list import LongParameterListAnalyzer
from analyzer.long_method import LongMethodAnalyzer
from analyzer.empty_except import EmptyExceptAnalyzer
from analyzer.style_smells import StyleSmellAnalyzer
from analyzer.class_smells import ClassSmellAnalyzer
from analyzer.quality_smells import (
    NamingSmellAnalyzer,
    CommentSmellAnalyzer,
    DeadCodeSmellAnalyzer,
    DuplicateCodeAnalyzer,
    PrimitiveObsessionAnalyzer,
    SwitchStatementAnalyzer,
    MiddleManAnalyzer,
    SpeculativeGeneralityAnalyzer,
    OddballSolutionAnalyzer,
    ContrivedComplexityAnalyzer,
    ShotgunSurgeryAnalyzer,
)
from analyzer.generic_smells import (
    GenericLongLineAnalyzer,
    GenericLongFileAnalyzer,
    GenericLongMethodAnalyzer,
    GenericLongParameterListAnalyzer,
    GenericDeepNestingAnalyzer,
    GenericMagicNumberAnalyzer,
    GenericTodoAnalyzer,
    GenericCommentedCodeAnalyzer,
    GenericEmptyCatchAnalyzer,
    GenericDuplicateBlockAnalyzer,
)
from utils.project_analyzer import ProjectAnalyzer


def build_python_registry() -> SmellRegistry:
    registry = SmellRegistry()
    registry.register(NamingSmellAnalyzer())
    registry.register(CommentSmellAnalyzer())
    registry.register(DeadCodeSmellAnalyzer())
    registry.register(DuplicateCodeAnalyzer())
    registry.register(PrimitiveObsessionAnalyzer())
    registry.register(ClassSmellAnalyzer())
    registry.register(MiddleManAnalyzer())
    registry.register(DataClumpsAnalyzer())
    registry.register(LongMethodAnalyzer())
    registry.register(LongParameterListAnalyzer())
    registry.register(SwitchStatementAnalyzer())
    registry.register(SpeculativeGeneralityAnalyzer())
    registry.register(OddballSolutionAnalyzer())
    registry.register(FeatureEnvyAnalyzer())
    registry.register(ContrivedComplexityAnalyzer())
    registry.register(ShotgunSurgeryAnalyzer())
    registry.register(ComplexMethodAnalyzer())
    registry.register(EmptyExceptAnalyzer())
    registry.register(StyleSmellAnalyzer())
    return registry


def build_generic_registry() -> SmellRegistry:
    registry = SmellRegistry()
    registry.register(GenericLongLineAnalyzer())
    registry.register(GenericLongFileAnalyzer())
    registry.register(GenericLongMethodAnalyzer())
    registry.register(GenericLongParameterListAnalyzer())
    registry.register(GenericDeepNestingAnalyzer())
    registry.register(GenericMagicNumberAnalyzer())
    registry.register(GenericTodoAnalyzer())
    registry.register(GenericCommentedCodeAnalyzer())
    registry.register(GenericEmptyCatchAnalyzer())
    registry.register(GenericDuplicateBlockAnalyzer())
    return registry


def build_project_analyzer() -> ProjectAnalyzer:
    return ProjectAnalyzer(
        python_registry=build_python_registry(),
        generic_registry=build_generic_registry(),
    )


def main():
    analyzer = build_project_analyzer()
    root = tk.Tk()
    SmellDetectorGUI(root, analyzer)
    root.mainloop()


if __name__ == "__main__":
    main()
