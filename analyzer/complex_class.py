import ast
from typing import List, Set
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell

class ClassAttributeVisitor(ast.NodeVisitor):
    """
    Traverses the methods of a class to find unique attributes assigned on 'self'.
    """
    def __init__(self):
        self.attributes: Set[str] = set()

    def visit_Assign(self, node: ast.Assign):
        for target in node.targets:
            self._check_target(target)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign):
        self._check_target(node.target)
        self.generic_visit(node)

    def _check_target(self, target: ast.AST):
        if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
            if target.value.id == 'self':
                self.attributes.add(target.attr)

    # Avoid walking into nested classes
    def visit_ClassDef(self, node: ast.ClassDef):
        pass


class ComplexClassVisitor(ast.NodeVisitor):
    """
    Traverses the file's AST to find and analyze classes for high method/attribute counts.
    """
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.smells: List[CodeSmell] = []

    def visit_ClassDef(self, node: ast.ClassDef):
        # 1. Count Methods (functions directly declared in the class)
        methods = [
            child for child in node.body 
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        num_methods = len(methods)

        # 2. Find Attributes
        attributes: Set[str] = set()

        # Add class-level attributes
        for child in node.body:
            if isinstance(child, ast.Assign):
                for target in child.targets:
                    if isinstance(target, ast.Name):
                        attributes.add(target.id)
            elif isinstance(child, ast.AnnAssign):
                if isinstance(child.target, ast.Name):
                    attributes.add(child.target.id)

        # Add instance-level attributes (assigned via self in methods)
        attr_visitor = ClassAttributeVisitor()
        for method in methods:
            attr_visitor.visit(method)
        attributes.update(attr_visitor.attributes)
        num_attributes = len(attributes)

        # Thresholds
        method_threshold = 10
        attribute_threshold = 8

        # Check if thresholds are exceeded
        exceeds_methods = num_methods > method_threshold
        exceeds_attributes = num_attributes > attribute_threshold

        if exceeds_methods or exceeds_attributes:
            # Determine severity
            # If both limits are exceeded, or one is heavily exceeded: High. Otherwise: Medium
            if (num_methods > 15 and num_attributes > 12) or (num_methods > 20) or (num_attributes > 15):
                severity = "High"
            else:
                severity = "Medium"

            details = []
            if exceeds_methods:
                details.append(f"{num_methods} methods (limit is {method_threshold})")
            if exceeds_attributes:
                details.append(f"{num_attributes} attributes (limit is {attribute_threshold})")

            description = (
                f"Class '{node.name}' has " + " and ".join(details) + ". "
                f"This violates the Single Responsibility Principle and makes the class "
                f"difficult to maintain. Consider splitting it into smaller, focused classes."
            )

            self.smells.append(
                CodeSmell(
                    file_path=self.file_path,
                    smell_type="Complex Class",
                    scope=node.name,
                    line_number=node.lineno,
                    description=description,
                    severity=severity
                )
            )

        # Traverse nested definitions
        self.generic_visit(node)


class ComplexClassAnalyzer(BaseSmellAnalyzer):
    """
    Detector for the Complex Class code smell.
    Identifies classes with too many methods or too many attributes.
    """
    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        visitor = ComplexClassVisitor(file_path)
        visitor.visit(tree)
        return visitor.smells
