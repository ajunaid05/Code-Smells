import ast
import itertools
from collections import defaultdict
from typing import List, Tuple, Dict, Set
from analyzer.base_analyzer import BaseSmellAnalyzer, CodeSmell

class FunctionParamCollector(ast.NodeVisitor):
    """
    Collects functions/methods and their list of parameter names from a single file's AST.
    """
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.functions: List[Tuple[str, str, int, List[str]]] = []
        self.current_class_name = None

    def visit_ClassDef(self, node: ast.ClassDef):
        prev_class = self.current_class_name
        self.current_class_name = node.name
        self.generic_visit(node)
        self.current_class_name = prev_class

    def _collect_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef):
        # Extract parameter names, ignoring 'self' and 'cls'
        params = [
            arg.arg for arg in node.args.args 
            if arg.arg not in ('self', 'cls')
        ]
        
        # Format the scope/function name
        func_name = f"{self.current_class_name}.{node.name}" if self.current_class_name else node.name
        self.functions.append((self.file_path, func_name, node.lineno, params))

    def visit_FunctionDef(self, node: ast.FunctionDef):
        self._collect_function(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        self._collect_function(node)
        self.generic_visit(node)


class DataClumpsAnalyzer(BaseSmellAnalyzer):
    """
    Detector for the Data Clumps code smell.
    Identifies groups of 3 or more parameters that are repeatedly passed together 
    to multiple functions or methods.
    """
    def __init__(self):
        super().__init__()
        # List to store all collected functions across all scanned files
        # Elements are: (file_path, func_name, line_number, parameter_list)
        self.all_functions: List[Tuple[str, str, int, List[str]]] = []

    def reset(self):
        self.all_functions.clear()

    def analyze(self, file_path: str, tree: ast.AST, content: str) -> List[CodeSmell]:
        # Collect all functions in this file
        collector = FunctionParamCollector(file_path)
        collector.visit(tree)
        self.all_functions.extend(collector.functions)
        return []  # Data Clumps can only be analyzed globally in finalize()

    def finalize(self) -> List[CodeSmell]:
        smells: List[CodeSmell] = []
        
        # 1. Map each possible parameter group (size >= 3) to the functions that contain it
        # Key: tuple of sorted parameter names
        # Value: list of tuples (file_path, func_name, line_number)
        clump_occurrences: Dict[Tuple[str, ...], List[Tuple[str, str, int]]] = defaultdict(list)
        
        for file_path, func_name, line, params in self.all_functions:
            if len(params) < 3:
                continue
            
            # Generate all combinations of parameters of size 3 and greater
            for r in range(3, len(params) + 1):
                for comb in itertools.combinations(params, r):
                    sorted_comb = tuple(sorted(comb))
                    clump_occurrences[sorted_comb].append((file_path, func_name, line))

        # 2. Filter for clumps that appear in 2 or more functions
        repeated_clumps = {
            clump: funcs for clump, funcs in clump_occurrences.items()
            if len(funcs) >= 2
        }

        if not repeated_clumps:
            return []

        # 3. Remove redundant sub-clumps.
        # If clump A is a subset of clump B, and A appears in a subset of the functions of B,
        # then reporting A is redundant because A is fully contained within the larger clump B.
        sorted_clumps = sorted(repeated_clumps.keys(), key=len, reverse=True)
        redundant_clumps: Set[Tuple[str, ...]] = set()

        for i, larger_clump in enumerate(sorted_clumps):
            if larger_clump in redundant_clumps:
                continue
            
            larger_funcs = set(repeated_clumps[larger_clump])
            larger_set = set(larger_clump)
            
            # Check smaller clumps to see if they are fully explained by this larger clump
            for smaller_clump in sorted_clumps[i + 1:]:
                smaller_set = set(smaller_clump)
                if smaller_set.issubset(larger_set):
                    smaller_funcs = set(repeated_clumps[smaller_clump])
                    # If the smaller clump does not appear in any functions outside the larger clump's functions
                    if smaller_funcs.issubset(larger_funcs):
                        redundant_clumps.add(smaller_clump)

        # 4. Generate CodeSmell objects for the remaining valid clumps
        for clump in sorted_clumps:
            if clump in redundant_clumps:
                continue

            funcs = repeated_clumps[clump]
            clump_str = ", ".join(clump)
            
            # Create a summary of all functions sharing this clump
            func_summaries = [f"'{f_name}()' (Line {line} in {f_path.split('/')[-1].split('\\')[-1]})" for f_path, f_name, line in funcs]
            shared_functions_desc = "; ".join(func_summaries)
            
            description = (
                f"Data Clump detected! The parameter group ({clump_str}) is repeated across "
                f"{len(funcs)} functions: {shared_functions_desc}. "
                f"Consider encapsulating these parameters into a new class or data structure (e.g., dataclass)."
            )

            # Raise a smell at the location of each function involved
            for file_path, func_name, line in funcs:
                # Severity increases with group size or repetition count
                severity = "High" if len(clump) > 4 or len(funcs) > 3 else "Medium"
                
                smells.append(
                    CodeSmell(
                        file_path=file_path,
                        smell_type="Data Clump",
                        scope=f"{func_name}()",
                        line_number=line,
                        description=description,
                        severity=severity
                    )
                )

        return smells
