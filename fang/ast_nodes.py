from dataclasses import dataclass, field
from typing import Any


@dataclass
class Program:
    statements: list = field(default_factory=list)


@dataclass
class AssignStatement:
    name: str
    value: Any
    type_hint: str = None
    line: int = 0


@dataclass
class CompoundAssignStatement:
    name: str
    op: str
    value: Any
    line: int = 0


@dataclass
class PrintStatement:
    value: Any
    line: int = 0


@dataclass
class IfStatement:
    condition: Any
    body: list = field(default_factory=list)
    else_body: list = field(default_factory=list)
    line: int = 0


@dataclass
class ForStatement:
    var_name: str
    var_name2: str = None
    iterable: Any = None
    body: list = field(default_factory=list)
    line: int = 0


@dataclass
class FunctionDef:
    name: str
    params: list = field(default_factory=list)
    body: list = field(default_factory=list)
    line: int = 0


@dataclass
class ReturnStatement:
    value: Any = None
    line: int = 0


@dataclass
class TryStatement:
    try_body: list = field(default_factory=list)
    catch_body: list = field(default_factory=list)
    line: int = 0


@dataclass
class RunExpression:
    runtime: str
    code: str
    line: int = 0


@dataclass
class BinaryExpression:
    left: Any
    op: str
    right: Any
    line: int = 0


@dataclass
class UnaryExpression:
    op: str
    operand: Any
    line: int = 0


@dataclass
class TernaryExpression:
    true_value: Any
    condition: Any
    false_value: Any
    line: int = 0


@dataclass
class Literal:
    value: Any
    line: int = 0


@dataclass
class Identifier:
    name: str
    line: int = 0


@dataclass
class FunctionCall:
    name: str
    args: list = field(default_factory=list)
    line: int = 0


@dataclass
class MethodCall:
    object: Any
    method: str
    args: list = field(default_factory=list)
    line: int = 0


@dataclass
class PropertyAccess:
    object: Any
    property: str
    line: int = 0


@dataclass
class IndexAccess:
    object: Any
    index: Any
    line: int = 0


@dataclass
class ArrowFunction:
    params: list = field(default_factory=list)
    body: Any = None
    line: int = 0


@dataclass
class ListLiteral:
    elements: list = field(default_factory=list)
    line: int = 0


@dataclass
class ObjectLiteral:
    pairs: list = field(default_factory=list)
    line: int = 0


@dataclass
class ExpressionStatement:
    expression: Any
    line: int = 0
