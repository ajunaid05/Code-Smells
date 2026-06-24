import os


def normalize_path(path: str) -> str:
    return os.path.normcase(os.path.abspath(path))
