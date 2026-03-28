class FangError(Exception):
    def __init__(self, message, line=None, col=None):
        self.line = line
        self.col = col
        loc = f" at line {line}" if line else ""
        if col:
            loc += f", col {col}"
        super().__init__(f"{message}{loc}")


class LexerError(FangError):
    pass


class ParseError(FangError):
    pass


class RuntimeError_(FangError):
    pass


class BridgeError(FangError):
    pass


class ReturnSignal(Exception):
    """Used internally to unwind the stack on return statements."""
    def __init__(self, value):
        self.value = value
