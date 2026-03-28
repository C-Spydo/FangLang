import re
import json as _json

from .ast_nodes import (
    Program, AssignStatement, CompoundAssignStatement, PrintStatement,
    IfStatement, ForStatement, FunctionDef, ReturnStatement, TryStatement,
    RunExpression, BinaryExpression, UnaryExpression, TernaryExpression,
    Literal, Identifier, FunctionCall, MethodCall, PropertyAccess,
    IndexAccess, ArrowFunction, ListLiteral, ObjectLiteral,
    ExpressionStatement,
)
from .bridge import run_python, run_php, run_javascript, run_ruby
from .errors import RuntimeError_, ReturnSignal


class FangFunction:
    """Represents a user-defined or arrow function at runtime."""
    __slots__ = ("params", "body", "closure_env", "name", "is_arrow")

    def __init__(self, params, body, closure_env, name=None, is_arrow=False):
        self.params = params
        self.body = body
        self.closure_env = closure_env
        self.name = name
        self.is_arrow = is_arrow

    def __repr__(self):
        if self.name:
            return f"<function {self.name}>"
        return "<arrow function>"


class Environment:
    def __init__(self, parent=None):
        self.store: dict = {}
        self.parent = parent

    def get(self, name: str, line: int = 0):
        if name in self.store:
            return self.store[name]
        if self.parent:
            return self.parent.get(name, line)
        raise RuntimeError_(f"Undefined variable: '{name}'", line)

    def set(self, name: str, value):
        self.store[name] = value

    def update(self, name: str, value, line: int = 0):
        """Update an existing variable in the nearest scope that has it."""
        if name in self.store:
            self.store[name] = value
            return
        if self.parent:
            self.parent.update(name, value, line)
            return
        self.store[name] = value

    def all_vars(self) -> dict:
        merged = {}
        if self.parent:
            merged.update(self.parent.all_vars())
        merged.update(self.store)
        return merged


# ── Built-in functions ──

def _builtin_range(args, line):
    if len(args) == 1:
        return list(range(int(args[0])))
    if len(args) == 2:
        return list(range(int(args[0]), int(args[1])))
    if len(args) == 3:
        return list(range(int(args[0]), int(args[1]), int(args[2])))
    raise RuntimeError_("range() takes 1-3 arguments", line)


def _builtin_len(args, line):
    if len(args) != 1:
        raise RuntimeError_("len() takes 1 argument", line)
    v = args[0]
    if isinstance(v, (list, str, dict)):
        return len(v)
    raise RuntimeError_(f"len() not supported for {type(v).__name__}", line)


def _builtin_str(args, line):
    if len(args) != 1:
        raise RuntimeError_("str() takes 1 argument", line)
    return format_value(args[0])


def _builtin_int(args, line):
    if len(args) != 1:
        raise RuntimeError_("int() takes 1 argument", line)
    try:
        return int(args[0])
    except (ValueError, TypeError):
        raise RuntimeError_(f"Cannot convert {args[0]!r} to int", line)


def _builtin_float(args, line):
    if len(args) != 1:
        raise RuntimeError_("float() takes 1 argument", line)
    try:
        return float(args[0])
    except (ValueError, TypeError):
        raise RuntimeError_(f"Cannot convert {args[0]!r} to float", line)


def _builtin_type(args, line):
    if len(args) != 1:
        raise RuntimeError_("type() takes 1 argument", line)
    v = args[0]
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, (int, float)):
        return "number"
    if isinstance(v, str):
        return "string"
    if isinstance(v, list):
        return "list"
    if isinstance(v, dict):
        return "object"
    if isinstance(v, FangFunction):
        return "function"
    return "unknown"


def _builtin_push(args, line):
    if len(args) != 2:
        raise RuntimeError_("push() takes 2 arguments (list, item)", line)
    if not isinstance(args[0], list):
        raise RuntimeError_("push() first argument must be a list", line)
    args[0].append(args[1])
    return args[0]


def _builtin_keys(args, line):
    if len(args) != 1:
        raise RuntimeError_("keys() takes 1 argument", line)
    if not isinstance(args[0], dict):
        raise RuntimeError_("keys() argument must be an object", line)
    return list(args[0].keys())


def _builtin_values(args, line):
    if len(args) != 1:
        raise RuntimeError_("values() takes 1 argument", line)
    if not isinstance(args[0], dict):
        raise RuntimeError_("values() argument must be an object", line)
    return list(args[0].values())


BUILTINS = {
    "range": _builtin_range,
    "len": _builtin_len,
    "str": _builtin_str,
    "int": _builtin_int,
    "float": _builtin_float,
    "type": _builtin_type,
    "push": _builtin_push,
    "keys": _builtin_keys,
    "values": _builtin_values,
}


# ── Interpreter ──

class Interpreter:
    def __init__(self, output_fn=None):
        self.env = Environment()
        self.output_fn = output_fn or print

    def run(self, program: Program):
        for stmt in program.statements:
            self._exec(stmt)

    def _exec(self, node):
        if isinstance(node, AssignStatement):
            val = self._eval(node.value)
            self.env.set(node.name, val)

        elif isinstance(node, CompoundAssignStatement):
            old = self.env.get(node.name, node.line)
            rhs = self._eval(node.value)
            ops = {
                "+=": lambda a, b: a + b,
                "-=": lambda a, b: a - b,
                "*=": lambda a, b: a * b,
                "/=": lambda a, b: a / b,
                "%=": lambda a, b: a % b,
            }
            fn = ops.get(node.op)
            if fn is None:
                raise RuntimeError_(f"Unknown compound operator: {node.op}", node.line)
            if node.op == "+=" and isinstance(old, str):
                self.env.set(node.name, old + format_value(rhs))
            elif node.op == "+=" and isinstance(old, list):
                old.append(rhs)
                self.env.set(node.name, old)
            else:
                self.env.set(node.name, _numeric_op(old, rhs, fn, node.op, node.line))

        elif isinstance(node, PrintStatement):
            val = self._eval(node.value)
            self.output_fn(format_value(val))

        elif isinstance(node, IfStatement):
            if _is_truthy(self._eval(node.condition)):
                for s in node.body:
                    self._exec(s)
            else:
                for s in node.else_body:
                    self._exec(s)

        elif isinstance(node, ForStatement):
            iterable = self._eval(node.iterable)
            if node.var_name2:
                if isinstance(iterable, dict):
                    for k, v in iterable.items():
                        self.env.set(node.var_name, k)
                        self.env.set(node.var_name2, v)
                        for s in node.body:
                            self._exec(s)
                elif isinstance(iterable, list):
                    for i, v in enumerate(iterable):
                        self.env.set(node.var_name, i)
                        self.env.set(node.var_name2, v)
                        for s in node.body:
                            self._exec(s)
                else:
                    raise RuntimeError_(f"Cannot iterate key/value over {type(iterable).__name__}", node.line)
            else:
                if isinstance(iterable, dict):
                    iterable = list(iterable.keys())
                if isinstance(iterable, str):
                    iterable = list(iterable)
                if not isinstance(iterable, list):
                    raise RuntimeError_(f"Cannot iterate over {type(iterable).__name__}", node.line)
                for item in iterable:
                    self.env.set(node.var_name, item)
                    for s in node.body:
                        self._exec(s)

        elif isinstance(node, FunctionDef):
            func = FangFunction(
                params=node.params,
                body=node.body,
                closure_env=self.env,
                name=node.name,
            )
            self.env.set(node.name, func)

        elif isinstance(node, ReturnStatement):
            val = self._eval(node.value) if node.value else None
            raise ReturnSignal(val)

        elif isinstance(node, TryStatement):
            try:
                for s in node.try_body:
                    self._exec(s)
            except ReturnSignal:
                raise
            except Exception as e:
                self.env.set("__error__", str(e))
                for s in node.catch_body:
                    self._exec(s)

        elif isinstance(node, ExpressionStatement):
            self._eval(node.expression)

        else:
            raise RuntimeError_(f"Unknown statement: {type(node).__name__}", getattr(node, "line", 0))

    # ── Eval ──

    def _eval(self, node):
        if isinstance(node, Literal):
            val = node.value
            if isinstance(val, str) and "$" in val:
                return self._interpolate(val, node.line)
            return val

        if isinstance(node, Identifier):
            return self.env.get(node.name, node.line)

        if isinstance(node, BinaryExpression):
            return self._eval_binary(node)

        if isinstance(node, UnaryExpression):
            operand = self._eval(node.operand)
            if node.op == "-":
                if not isinstance(operand, (int, float)):
                    raise RuntimeError_(f"Cannot negate {type(operand).__name__}", node.line)
                return -operand
            if node.op == "not":
                return not _is_truthy(operand)

        if isinstance(node, TernaryExpression):
            if _is_truthy(self._eval(node.condition)):
                return self._eval(node.true_value)
            return self._eval(node.false_value)

        if isinstance(node, FunctionCall):
            return self._eval_call(node)

        if isinstance(node, MethodCall):
            return self._eval_method(node)

        if isinstance(node, PropertyAccess):
            obj = self._eval(node.object)
            if isinstance(obj, dict):
                if node.property in obj:
                    return obj[node.property]
                raise RuntimeError_(f"Key '{node.property}' not found", node.line)
            if isinstance(obj, list) and node.property == "length":
                return len(obj)
            if isinstance(obj, str) and node.property == "length":
                return len(obj)
            raise RuntimeError_(f"Cannot access property '{node.property}' on {type(obj).__name__}", node.line)

        if isinstance(node, IndexAccess):
            obj = self._eval(node.object)
            idx = self._eval(node.index)
            if isinstance(obj, list):
                if not isinstance(idx, int):
                    raise RuntimeError_("List index must be an integer", node.line)
                if idx < 0 or idx >= len(obj):
                    raise RuntimeError_(f"Index {idx} out of range", node.line)
                return obj[idx]
            if isinstance(obj, dict):
                key = idx
                if key not in obj:
                    raise RuntimeError_(f"Key {key!r} not found", node.line)
                return obj[key]
            if isinstance(obj, str):
                if not isinstance(idx, int):
                    raise RuntimeError_("String index must be an integer", node.line)
                return obj[idx]
            raise RuntimeError_(f"Cannot index {type(obj).__name__}", node.line)

        if isinstance(node, RunExpression):
            env_vars = self.env.all_vars()
            clean = {k: v for k, v in env_vars.items() if not isinstance(v, FangFunction)}
            runners = {
                "python": run_python,
                "php": run_php,
                "javascript": run_javascript,
                "ruby": run_ruby,
            }
            runner = runners.get(node.runtime)
            if runner is None:
                raise RuntimeError_(f"Unknown runtime: {node.runtime}", node.line)
            return runner(node.code, clean, node.line)

        if isinstance(node, ArrowFunction):
            return FangFunction(
                params=[(p, None) for p in node.params],
                body=node.body,
                closure_env=self.env,
                is_arrow=True,
            )

        if isinstance(node, ListLiteral):
            return [self._eval(e) for e in node.elements]

        if isinstance(node, ObjectLiteral):
            return {k: self._eval(v) for k, v in node.pairs}

        raise RuntimeError_(f"Unknown expression: {type(node).__name__}", getattr(node, "line", 0))

    def _eval_binary(self, node: BinaryExpression):
        if node.op == "and":
            left = self._eval(node.left)
            return left if not _is_truthy(left) else self._eval(node.right)
        if node.op == "or":
            left = self._eval(node.left)
            return left if _is_truthy(left) else self._eval(node.right)

        left = self._eval(node.left)
        right = self._eval(node.right)

        if node.op == "+":
            if isinstance(left, str) or isinstance(right, str):
                return format_value(left) + format_value(right)
            if isinstance(left, list) and isinstance(right, list):
                return left + right
            return _numeric_op(left, right, lambda a, b: a + b, "+", node.line)
        if node.op == "-":
            return _numeric_op(left, right, lambda a, b: a - b, "-", node.line)
        if node.op == "*":
            if isinstance(left, str) and isinstance(right, int):
                return left * right
            if isinstance(left, int) and isinstance(right, str):
                return right * left
            return _numeric_op(left, right, lambda a, b: a * b, "*", node.line)
        if node.op == "/":
            if right == 0:
                raise RuntimeError_("Division by zero", node.line)
            return _numeric_op(left, right, lambda a, b: a / b, "/", node.line)
        if node.op == "%":
            if right == 0:
                raise RuntimeError_("Modulo by zero", node.line)
            return _numeric_op(left, right, lambda a, b: a % b, "%", node.line)

        if node.op == "==":
            return left == right
        if node.op == "!=":
            return left != right
        if node.op == ">":
            return left > right
        if node.op == "<":
            return left < right
        if node.op == ">=":
            return left >= right
        if node.op == "<=":
            return left <= right

        raise RuntimeError_(f"Unknown operator: {node.op}", node.line)

    def _eval_call(self, node: FunctionCall):
        if node.name in BUILTINS:
            args = [self._eval(a) for a in node.args]
            return BUILTINS[node.name](args, node.line)

        val = self.env.get(node.name, node.line)
        if isinstance(val, FangFunction):
            args = [self._eval(a) for a in node.args]
            return self._call_function(val, args, node.line)

        raise RuntimeError_(f"'{node.name}' is not callable", node.line)

    def _call_function(self, func: FangFunction, args: list, line: int = 0):
        env = Environment(parent=func.closure_env)
        for i, (pname, default) in enumerate(func.params):
            if i < len(args):
                env.set(pname, args[i])
            elif default is not None:
                old_env = self.env
                self.env = env
                env.set(pname, self._eval(default))
                self.env = old_env
            else:
                raise RuntimeError_(f"Missing argument '{pname}' for {func}", line)

        old_env = self.env
        self.env = env
        result = None
        try:
            if func.is_arrow:
                result = self._eval(func.body)
            else:
                try:
                    for stmt in func.body:
                        self._exec(stmt)
                except ReturnSignal as rs:
                    result = rs.value
        finally:
            self.env = old_env
        return result

    def _eval_method(self, node: MethodCall):
        obj = self._eval(node.object)
        args = [self._eval(a) for a in node.args]
        method = node.method
        line = node.line

        if isinstance(obj, list):
            return self._list_method(obj, method, args, line)
        if isinstance(obj, str):
            return self._str_method(obj, method, args, line)
        if isinstance(obj, dict):
            return self._dict_method(obj, method, args, line)

        raise RuntimeError_(f"No method '{method}' on {type(obj).__name__}", line)

    def _list_method(self, lst, method, args, line):
        if method == "map":
            if not args or not isinstance(args[0], FangFunction):
                raise RuntimeError_("map() requires a function argument", line)
            return [self._call_function(args[0], [item], line) for item in lst]
        if method == "filter":
            if not args or not isinstance(args[0], FangFunction):
                raise RuntimeError_("filter() requires a function argument", line)
            return [item for item in lst if _is_truthy(self._call_function(args[0], [item], line))]
        if method == "reduce":
            if not args or not isinstance(args[0], FangFunction):
                raise RuntimeError_("reduce() requires a function argument", line)
            fn = args[0]
            if len(args) > 1:
                acc = args[1]
                items = lst
            else:
                if not lst:
                    raise RuntimeError_("reduce() on empty list with no initial value", line)
                acc = lst[0]
                items = lst[1:]
            for item in items:
                acc = self._call_function(fn, [acc, item], line)
            return acc
        if method == "push":
            if len(args) != 1:
                raise RuntimeError_("push() takes 1 argument", line)
            lst.append(args[0])
            return lst
        if method == "pop":
            if not lst:
                raise RuntimeError_("pop() on empty list", line)
            return lst.pop()
        if method == "join":
            sep = args[0] if args else ""
            return sep.join(format_value(x) for x in lst)
        if method == "contains":
            if len(args) != 1:
                raise RuntimeError_("contains() takes 1 argument", line)
            return args[0] in lst
        if method == "len" or method == "length":
            return len(lst)
        if method == "reverse":
            lst.reverse()
            return lst
        if method == "sort":
            lst.sort()
            return lst
        if method == "slice":
            start = int(args[0]) if args else 0
            end = int(args[1]) if len(args) > 1 else len(lst)
            return lst[start:end]
        raise RuntimeError_(f"No method '{method}' on list", line)

    def _str_method(self, s, method, args, line):
        if method == "upper":
            return s.upper()
        if method == "lower":
            return s.lower()
        if method == "trim":
            return s.strip()
        if method == "split":
            sep = args[0] if args else None
            return s.split(sep)
        if method == "contains":
            if len(args) != 1:
                raise RuntimeError_("contains() takes 1 argument", line)
            return args[0] in s
        if method == "replace":
            if len(args) != 2:
                raise RuntimeError_("replace() takes 2 arguments", line)
            return s.replace(str(args[0]), str(args[1]))
        if method == "starts_with":
            return s.startswith(str(args[0])) if args else False
        if method == "ends_with":
            return s.endswith(str(args[0])) if args else False
        if method == "len" or method == "length":
            return len(s)
        raise RuntimeError_(f"No method '{method}' on string", line)

    def _dict_method(self, d, method, args, line):
        if method == "keys":
            return list(d.keys())
        if method == "values":
            return list(d.values())
        if method == "has":
            if len(args) != 1:
                raise RuntimeError_("has() takes 1 argument", line)
            return args[0] in d
        if method == "get":
            if not args:
                raise RuntimeError_("get() takes 1-2 arguments", line)
            return d.get(args[0], args[1] if len(args) > 1 else None)
        raise RuntimeError_(f"No method '{method}' on object", line)

    # ── String interpolation ──

    def _interpolate(self, s: str, line: int) -> str:
        def _replace(m):
            parts = m.group(1).split(".")
            try:
                val = self.env.get(parts[0], line)
                for attr in parts[1:]:
                    if isinstance(val, dict) and attr in val:
                        val = val[attr]
                    elif isinstance(val, (list, str)) and attr in ("length", "len"):
                        val = len(val)
                    else:
                        return m.group(0)
                return format_value(val)
            except RuntimeError_:
                return m.group(0)
        return re.sub(r"\$([a-zA-Z_][a-zA-Z0-9_]*(?:\.[a-zA-Z_][a-zA-Z0-9_]*)*)", _replace, s)


# ── Helpers ──

def _is_truthy(val) -> bool:
    if val is None:
        return False
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return val != 0
    if isinstance(val, str):
        return len(val) > 0
    if isinstance(val, list):
        return len(val) > 0
    return True


def format_value(val) -> str:
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, float) and val == int(val):
        return str(int(val))
    if isinstance(val, (list, dict)):
        return _json.dumps(val)
    if isinstance(val, FangFunction):
        return repr(val)
    return str(val)


def _numeric_op(left, right, fn, op_name, line):
    if not isinstance(left, (int, float)) or not isinstance(right, (int, float)):
        raise RuntimeError_(
            f"Cannot apply '{op_name}' to {type(left).__name__} and {type(right).__name__}",
            line,
        )
    result = fn(left, right)
    if isinstance(result, float) and result == int(result) and op_name not in ("/", "%"):
        return int(result)
    return result
