import ast
import builtins
import math

import pandas as pd


SAFE_BUILTINS = {"abs", "min", "max", "len", "round", "int", "float", "str", "sum"}
MAX_CODE_CHARS = 4000
MAX_AST_NODES = 300
SAFE_PANDAS_CALLS = {
    "DataFrame",
    "Series",
    "concat",
    "crosstab",
    "cut",
    "isna",
    "notna",
    "pivot_table",
    "qcut",
    "to_datetime",
    "to_numeric",
    "to_timedelta",
}
BLOCKED_ATTRIBUTE_CALLS = {
    "ExcelFile",
    "HDFStore",
    "eval",
    "exec",
    "input",
    "open",
    "query",
    "read_csv",
    "read_excel",
    "read_feather",
    "read_html",
    "read_json",
    "read_orc",
    "read_parquet",
    "read_pickle",
    "read_sql",
    "read_xml",
    "savefig",
    "show",
    "to_csv",
    "to_excel",
    "to_feather",
    "to_hdf",
    "to_html",
    "to_json",
    "to_orc",
    "to_parquet",
    "to_pickle",
    "to_sql",
    "to_xml",
}
ALLOWED_NODES = (
    ast.Module,
    ast.Expr,
    ast.Assign,
    ast.Call,
    ast.Name,
    ast.Load,
    ast.Store,
    ast.Constant,
    ast.BinOp,
    ast.UnaryOp,
    ast.BoolOp,
    ast.Compare,
    ast.If,
    ast.Subscript,
    ast.Dict,
    ast.List,
    ast.Tuple,
    ast.Attribute,
    ast.keyword,
    ast.Slice,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.FloorDiv,
    ast.Mod,
    ast.Pow,
    ast.BitAnd,
    ast.BitOr,
    ast.Invert,
    ast.USub,
    ast.UAdd,
    ast.Not,
    ast.And,
    ast.Or,
    ast.Eq,
    ast.NotEq,
    ast.Lt,
    ast.LtE,
    ast.Gt,
    ast.GtE,
    ast.In,
    ast.NotIn,
)


def _assigns_result(tree: ast.AST) -> bool:
    return any(
        isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "result" for target in node.targets)
        for node in ast.walk(tree)
    )


def _is_local_assignment_target(target: ast.AST) -> bool:
    if isinstance(target, ast.Name):
        return True
    if isinstance(target, (ast.Tuple, ast.List)):
        return all(_is_local_assignment_target(element) for element in target.elts)
    return False


def validate_code(code: str) -> None:
    if not isinstance(code, str) or len(code) > MAX_CODE_CHARS:
        raise ValueError("Analysis code exceeds the supported size")

    tree = ast.parse(code)
    if sum(1 for _ in ast.walk(tree)) > MAX_AST_NODES:
        raise ValueError("Analysis code is too complex")
    if not _assigns_result(tree):
        raise ValueError("Analysis code must assign its final output to result")

    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_NODES):
            raise ValueError(f"Unsupported syntax: {type(node).__name__}")
        if isinstance(node, ast.Assign) and not all(_is_local_assignment_target(target) for target in node.targets):
            raise ValueError("Analysis code cannot modify the loaded dataframe")
        if isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Name):
                if func.id not in SAFE_BUILTINS:
                    raise ValueError(f"Unsupported function call: {func.id}")
            elif isinstance(func, ast.Attribute):
                if (
                    func.attr.startswith("__")
                    or func.attr.startswith(("print_", "read_", "save", "to_"))
                    or func.attr in BLOCKED_ATTRIBUTE_CALLS
                ):
                    if isinstance(func.value, ast.Name) and func.value.id == "pd" and func.attr in SAFE_PANDAS_CALLS:
                        pass
                    else:
                        raise ValueError("Disallowed attribute access")
                if any(keyword.arg == "inplace" for keyword in node.keywords):
                    raise ValueError("Disallowed attribute access")
                if isinstance(func.value, ast.Name) and func.value.id == "pd" and func.attr not in SAFE_PANDAS_CALLS:
                    raise ValueError(f"Unsupported pandas function: pd.{func.attr}")
        if isinstance(node, ast.Name) and node.id in {"__builtins__", "open", "exec", "eval"}:
            raise ValueError("Disallowed name")
        if isinstance(node, ast.Attribute):
            if node.attr.startswith("__") or node.attr in {"__class__", "__globals__", "io"}:
                raise ValueError("Disallowed attribute")
            if isinstance(node.value, ast.Name) and node.value.id == "pd" and node.attr not in SAFE_PANDAS_CALLS:
                raise ValueError(f"Unsupported pandas attribute: pd.{node.attr}")


def execute_code(code: str, df: pd.DataFrame):
    validate_code(code)
    namespace = {"pd": pd, "math": math, "df": df, "__builtins__": {}}
    namespace.update({name: getattr(builtins, name) for name in SAFE_BUILTINS})
    exec(code, namespace, namespace)
    return namespace.get("result")
