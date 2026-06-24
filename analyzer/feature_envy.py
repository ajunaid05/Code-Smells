import ast
from typing import List, Dict
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell

class AttributeAccessVisitor(ast.NodeVisitor):
    """
    Traverses a method's AST to count attribute and method accesses on 'self' 
    versus other objects.
    """
    def __init__(self):
        self.self_accesses = 0
        self.other_accesses: Dict[str, int] = {}

    def visit_Attribute(self, node: ast.Attribute):
        # Determine the root object being accessed
        root = node.value
        while isinstance(root, ast.Attribute):
            root = root.value
            
        if isinstance(root, ast.Name):
            obj_name = root.id
            if obj_name == 'self':
                self.self_accesses += 1
            else:
                self.other_accesses[obj_name] = self.other_accesses.get(obj_name, 0) + 1
        
        self.generic_visit(node)

    # Do not walk into nested functions, async functions, or classes
    # as they represent different scopes.
    def visit_FunctionDef(self, node: ast.FunctionDef):
        pass

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        pass

    def visit_ClassDef(self, node: ast.ClassDef):
        pass


class FeatureEnvyVisitor(ast.NodeVisitor):
    """
    Traverses class definitions to analyze class methods for Feature Envy.
    """
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.smells: List[CodeSmell] = []
        self.current_class_name = None

    def visit_ClassDef(self, node: ast.ClassDef):
        prev_class = self.current_class_name
        self.current_class_name = node.name
        self.generic_visit(node)
        self.current_class_name = prev_class

    def _check_envy(self, node: ast.FunctionDef | ast.AsyncFunctionDef):
        if not self.current_class_name:
            return  # Ignore functions outside of classes

        visitor = AttributeAccessVisitor()
        for child in node.body:
            visitor.visit(child)

        # Look for objects that are envied
        for obj_name, other_count in visitor.other_accesses.items():
            # If the method accesses the other object's fields/methods more than self's,
            # and that count is at least 3 (configurable threshold)
            threshold = 3
            if other_count > visitor.self_accesses and other_count >= threshold:
                description = (
                    f"Method '{node.name}' accesses attributes/methods of '{obj_name}' "
                    f"{other_count} times, but accesses 'self' only {visitor.self_accesses} times. "
                    f"Consider moving this method to the class of '{obj_name}'."
                )
                scope = f"{self.current_class_name}.{node.name}()"
                self.smells.append(
                    CodeSmell(
                        file_path=self.file_path,
                        smell_type="Feature Envy",
                        scope=scope,
                        line_number=node.lineno,
                        description=description,
                        severity="High" if other_count >= 5 else "Medium"
                    )
                )

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._check_envy(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        self._check_envy(node)
        self.generic_visit(node)


class FeatureEnvyAnalyzer(BaseSmellAnalyzer):
    """
    Detector for the Feature Envy code smell.
    Identifies methods that are more interested in another class/object than their own.
    """
    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        visitor = FeatureEnvyVisitor(file_path)
        visitor.visit(tree)
        return visitor.smells
