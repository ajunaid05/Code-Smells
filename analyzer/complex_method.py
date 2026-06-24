import ast
from typing import List
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell

class ComplexityVisitor(ast.NodeVisitor):
    """
    Measures the cyclomatic complexity of a single function.
    """
    def __init__(self):
        self.complexity = 1

    def visit_If(self, node: ast.If):
        self.complexity += 1
        self.generic_visit(node)

    def visit_For(self, node: ast.For):
        self.complexity += 1
        self.generic_visit(node)

    def visit_While(self, node: ast.While):
        self.complexity += 1
        self.generic_visit(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler):
        self.complexity += 1
        self.generic_visit(node)

    def visit_BoolOp(self, node: ast.BoolOp):
        # Every boolean operator in a condition adds an extra decision path
        # E.g., `a and b` has 2 values, adding 1 to complexity.
        self.complexity += len(node.values) - 1
        self.generic_visit(node)

    # Don't descend into nested function or class definitions,
    # because they have their own scopes and will be analyzed independently.
    def visit_FunctionDef(self, node: ast.FunctionDef):
        pass

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        pass

    def visit_ClassDef(self, node: ast.ClassDef):
        pass


class FunctionFinderVisitor(ast.NodeVisitor):
    """
    Traverses the file's AST, calculates complexity for every function/method,
    and reports any with cyclomatic complexity > 10.
    """
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.smells: List[CodeSmell] = []
        self.current_class_name = None

    def visit_ClassDef(self, node: ast.ClassDef):
        # Track if we are inside a class, to format the method scope nicely (e.g., ClassName.method_name)
        prev_class = self.current_class_name
        self.current_class_name = node.name
        self.generic_visit(node)
        self.current_class_name = prev_class

    def _analyze_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef):
        # Calculate complexity of the function's body
        comp_visitor = ComplexityVisitor()
        for child in node.body:
            comp_visitor.visit(child)
        
        complexity = comp_visitor.complexity
        threshold = 10
        if complexity > threshold:
            scope = f"{self.current_class_name}.{node.name}()" if self.current_class_name else f"{node.name}()"
            
            # Determine severity
            if complexity > 20:
                severity = "High"
            elif complexity > 15:
                severity = "High"
            else:
                severity = "Medium"
                
            description = (
                f"Cyclomatic complexity is {complexity} (threshold is {threshold}). "
                f"The function contains too many decision branches (if/loops/boolean logic) and is hard to test and maintain."
            )
            
            self.smells.append(
                CodeSmell(
                    file_path=self.file_path,
                    smell_type="Complex Method",
                    scope=scope,
                    line_number=node.lineno,
                    description=description,
                    severity=severity
                )
            )

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._analyze_function(node)
        # Continue traversing (to find any class methods or nested structures)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        self._analyze_function(node)
        self.generic_visit(node)


class ComplexMethodAnalyzer(BaseSmellAnalyzer):
    """
    Detector for the Complex Method code smell.
    Identifies methods/functions with high cyclomatic complexity (complexity > 10).
    """
    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        visitor = FunctionFinderVisitor(file_path)
        visitor.visit(tree)
        return visitor.smells
