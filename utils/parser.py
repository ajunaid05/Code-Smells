import ast
from typing import Tuple


def read_source_file(file_path: str) -> str:
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def parse_file(file_path: str) -> Tuple[ast.AST, str]:
    """
    Reads a Python source file and parses it into an AST tree.
    
    Args:
        file_path: Absolute or relative path to the Python file.
        
    Returns:
        A tuple containing:
        - The parsed ast.AST tree object.
        - The raw string content of the file.
        
    Raises:
        SyntaxError: If the Python code is syntactically invalid.
        OSError: If there's an issue reading the file.
    """
    content = read_source_file(file_path)

    # Parse the code. This will raise a SyntaxError if the file is invalid Python
    tree = ast.parse(content, filename=file_path)
    return tree, content
