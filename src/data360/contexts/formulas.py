"""Formula builder: syntax validation, data-type checks, business preview, eval."""

from __future__ import annotations

import ast
import operator
import re
from decimal import Decimal
from typing import Any

from data360.domain.contexts import Formula

ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
}
ALLOWED_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
ALLOWED_CMP = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}
ALLOWED_BOOL = {ast.And: all, ast.Or: any}
SAFE_NAMES = {"min", "max", "abs", "round"}

IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class FormulaError(ValueError):
    pass


def extract_identifiers(expression: str) -> list[str]:
    tree = ast.parse(expression, mode="eval")
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id not in SAFE_NAMES:
            names.append(node.id)
    # Preserve order, unique
    seen: set[str] = set()
    out: list[str] = []
    for n in names:
        if n not in seen:
            seen.add(n)
            out.append(n)
    return out


def _eval_node(node: ast.AST, env: dict[str, Any]) -> Any:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body, env)
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in SAFE_NAMES:
            return {"min": min, "max": max, "abs": abs, "round": round}[node.id]
        if node.id not in env:
            raise FormulaError(f"Unknown identifier: {node.id}")
        return env[node.id]
    if isinstance(node, ast.BinOp):
        op = ALLOWED_BINOPS.get(type(node.op))
        if op is None:
            raise FormulaError(f"Operator not allowed: {type(node.op).__name__}")
        return op(_eval_node(node.left, env), _eval_node(node.right, env))
    if isinstance(node, ast.UnaryOp):
        op = ALLOWED_UNARY.get(type(node.op))
        if op is None:
            raise FormulaError(f"Unary operator not allowed: {type(node.op).__name__}")
        return op(_eval_node(node.operand, env))
    if isinstance(node, ast.Compare):
        left = _eval_node(node.left, env)
        for op_node, comparator in zip(node.ops, node.comparators, strict=True):
            op = ALLOWED_CMP.get(type(op_node))
            if op is None:
                raise FormulaError(f"Comparison not allowed: {type(op_node).__name__}")
            right = _eval_node(comparator, env)
            if not op(left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.BoolOp):
        reducer = ALLOWED_BOOL.get(type(node.op))
        if reducer is None:
            raise FormulaError("Boolean operator not allowed")
        return reducer(bool(_eval_node(v, env)) for v in node.values)
    if isinstance(node, ast.IfExp):
        return (
            _eval_node(node.body, env)
            if _eval_node(node.test, env)
            else _eval_node(node.orelse, env)
        )
    if isinstance(node, ast.Call):
        func = _eval_node(node.func, env)
        if func not in (min, max, abs, round):
            raise FormulaError("Only min/max/abs/round calls are allowed")
        args = [_eval_node(a, env) for a in node.args]
        return func(*args)
    raise FormulaError(f"Unsupported expression node: {type(node).__name__}")


def validate_expression(
    expression: str,
    *,
    known_attributes: dict[str, str] | None = None,
    result_type: str = "decimal",
) -> tuple[list[str], list[str]]:
    """Return (errors, warnings). known_attributes maps name -> data_type."""
    errors: list[str] = []
    warnings: list[str] = []
    if not expression or not expression.strip():
        return (["Formula expression is empty"], warnings)
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        return ([f"Syntax error: {exc.msg}"], warnings)
    try:
        # Dry-run with ones for numeric attrs (avoid DivisionUndefined on / formulas)
        env: dict[str, Any] = {}
        for name in extract_identifiers(expression):
            dtype = (known_attributes or {}).get(name, "decimal")
            if known_attributes is not None and name not in known_attributes:
                errors.append(f"Unknown attribute or constant: {name}")
            if dtype in {"boolean", "bool"}:
                env[name] = False
            elif dtype in {"string", "str"}:
                env[name] = ""
            else:
                env[name] = Decimal("1")
        if errors:
            return errors, warnings
        value = _eval_node(tree, env)
        if result_type == "boolean" and not isinstance(value, bool):
            warnings.append(
                "Result type is boolean but expression did not evaluate to bool in dry-run"
            )
        if result_type == "decimal" and isinstance(value, bool):
            warnings.append("Result type is decimal but expression looks boolean")
    except FormulaError as exc:
        errors.append(str(exc))
    except Exception as exc:
        errors.append(f"Validation failed: {exc}")
    return errors, warnings


def business_preview(expression: str, term_labels: dict[str, str] | None = None) -> str:
    labels = term_labels or {}
    preview = expression
    for ident in sorted(extract_identifiers(expression), key=len, reverse=True):
        label = labels.get(ident, ident.replace("_", " "))
        preview = re.sub(rf"\b{re.escape(ident)}\b", label, preview)
    return preview


def _coerce_numeric(value: Any) -> Any:
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    if isinstance(value, str):
        try:
            return Decimal(value)
        except Exception:
            return value
    return value


def evaluate(expression: str, env: dict[str, Any]) -> Any:
    tree = ast.parse(expression, mode="eval")
    coerced = {k: _coerce_numeric(v) for k, v in env.items()}
    return _eval_node(tree, coerced)


def enrich_formula(formula: Formula, term_labels: dict[str, str] | None = None) -> Formula:
    ids = extract_identifiers(formula.expression)
    preview = business_preview(formula.expression, term_labels)
    return formula.model_copy(
        update={
            "input_attributes": ids or formula.input_attributes,
            "preview": preview,
            "business_expression": preview,
        }
    )
