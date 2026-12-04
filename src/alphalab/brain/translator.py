"""Translate local DSL field references into BRAIN FASTEXPR identifiers."""

from __future__ import annotations

import ast
import keyword
import re
from collections.abc import Mapping
from textwrap import dedent

from alphalab.dsl import AlphaParseError, operators

# Shared price/group fields and published US fundamentals used in the guides.
_COMMON_FIELDS = (
    "open high low close volume vwap returns adv20 cap sharesout sector industry subindustry exchange "
    "assets liabilities sales income equity cash cashflow_op cogs operating_income capex dividend "
    "debt_lt debt_st inventory assets_curr liabilities_curr ppent receivable goodwill "
    "sga_expense pretax_income income_tax depre_amort"
).split()
_FIELD_MAP = {
    **dict.fromkeys(_COMMON_FIELDS),
    "revenue": "sales",
    "cashflow": "cashflow_op",
    "cash_st": "cash",
    "cashflow_dividends": "dividend",
}
_OPERATOR_MAP = {
    "ts_std": "ts_std_dev", "and_": "and", "or_": "or", "not_": "not",
    "lt": "less", "le": "less_equal", "gt": "greater", "ge": "greater_equal",
    "eq": "equal", "ne": "not_equal",
}
_BINARY_CALLS = {ast.Pow: "power", ast.BitAnd: "and", ast.BitOr: "or"}
_IDENTIFIER = re.compile(r"[a-zA-Z_][a-zA-Z_0-9]*\Z")


def _operator_call(name: str, *args: ast.expr) -> ast.Call:
    return ast.Call(func=ast.Name(id=name, ctx=ast.Load()), args=list(args), keywords=[])


class _FieldTranslator(ast.NodeTransformer):
    def __init__(self, fields: Mapping[str, str | None]) -> None:
        self.fields = fields
        self.locals: set[str] = set()

    def visit_Assign(self, node: ast.Assign) -> ast.Assign:
        if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
            raise AlphaParseError("Use a single variable name in a FASTEXPR assignment")
        node.value = self.visit(node.value)
        self.locals.add(node.targets[0].id)
        return node

    def visit_Name(self, node: ast.Name) -> ast.Name:
        name = node.id
        if name not in self.locals:
            if name not in self.fields:
                raise AlphaParseError(f"No BRAIN field mapping for {name!r}")
            target = self.fields[name] or name
            if target in self.locals:
                raise AlphaParseError(f"BRAIN field {target!r} is already bound as a variable")
            node.id = target
        return node

    def visit_BinOp(self, node: ast.BinOp) -> ast.expr:
        name = _BINARY_CALLS.get(type(node.op))
        if name is not None:
            return _operator_call(name, self.visit(node.left), self.visit(node.right))
        return self.generic_visit(node)

    def visit_IfExp(self, node: ast.IfExp) -> ast.Call:
        return _operator_call("if_else", self.visit(node.test), self.visit(node.body), self.visit(node.orelse))

    def visit_UnaryOp(self, node: ast.UnaryOp) -> ast.expr:
        if isinstance(node.op, ast.Invert):
            return _operator_call("not", self.visit(node.operand))
        return self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant) -> ast.expr:
        if isinstance(node.value, bool):
            return ast.Name(id=str(node.value).lower(), ctx=ast.Load())
        return node

    def visit_Call(self, node: ast.Call) -> ast.Call:
        func = node.func
        if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name) and func.value.id == "ops":
            name = func.attr
        elif isinstance(func, ast.Name):
            name = func.id
        else:
            raise AlphaParseError("Use a named FASTEXPR operator")
        if name not in operators.__all__ or name in self.locals:
            raise AlphaParseError(f"Unknown BRAIN operator {name!r}")
        node.func = ast.Name(id=_OPERATOR_MAP.get(name, name), ctx=ast.Load())
        node.args = [self.visit(arg) for arg in node.args]
        node.keywords = [self.visit(arg) for arg in node.keywords]
        return node


def translate(expression: str, field_mapping: Mapping[str, str] | None = None) -> str:
    """Return FASTEXPR with translated fields and operator spellings.

    Supply account-specific BRAIN field identifiers with ``field_mapping``.
    A local field without a known identifier raises ``AlphaParseError``.
    Assignments are processed in source order so only input references are mapped.
    """
    overrides = dict(field_mapping or {})
    for name, target in overrides.items():
        if not _IDENTIFIER.fullmatch(target) or keyword.iskeyword(target):
            raise AlphaParseError(f"Invalid BRAIN identifier {target!r} for field {name!r}")
    try:
        tree = ast.parse(dedent(expression).strip(), mode="exec")
    except SyntaxError as exc:
        raise AlphaParseError(f"Invalid expression syntax: {exc}") from exc
    if not tree.body or any(not isinstance(stmt, (ast.Assign, ast.Expr)) for stmt in tree.body):
        raise AlphaParseError("Use FASTEXPR assignments followed by an expression")
    translated = _FieldTranslator(_FIELD_MAP | overrides).visit(tree)
    return ";\n".join(ast.unparse(stmt) for stmt in translated.body)
