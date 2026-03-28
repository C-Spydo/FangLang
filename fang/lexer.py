import textwrap
from enum import Enum, auto
from .errors import LexerError


class TokenType(Enum):
    NUMBER = auto()
    STRING = auto()
    TRUE = auto()
    FALSE = auto()
    NULL = auto()

    IDENT = auto()
    LET = auto()
    PRINT = auto()
    CHANT = auto()
    IF = auto()
    ELSE = auto()
    FOR = auto()
    IN = auto()
    RUN = auto()
    PYTHON = auto()
    PHP = auto()
    JAVASCRIPT = auto()
    RUBY = auto()
    DEF = auto()
    FUNCTION = auto()
    RETURN = auto()
    TRY = auto()
    CATCH = auto()
    AND = auto()
    OR = auto()
    NOT = auto()

    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    MOD = auto()
    GT = auto()
    LT = auto()
    GTE = auto()
    LTE = auto()
    EQ = auto()
    NEQ = auto()
    ASSIGN = auto()
    PLUS_ASSIGN = auto()
    MINUS_ASSIGN = auto()
    STAR_ASSIGN = auto()
    SLASH_ASSIGN = auto()
    MOD_ASSIGN = auto()
    ARROW = auto()

    LPAREN = auto()
    RPAREN = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    LBRACE = auto()
    RBRACE = auto()
    COMMA = auto()
    COLON = auto()
    DOT = auto()

    NEWLINE = auto()
    INDENT = auto()
    DEDENT = auto()
    FOREIGN_CODE = auto()
    EOF = auto()


KEYWORDS = {
    "let": TokenType.LET,
    "print": TokenType.PRINT,
    "chant": TokenType.CHANT,
    "if": TokenType.IF,
    "else": TokenType.ELSE,
    "for": TokenType.FOR,
    "in": TokenType.IN,
    "run": TokenType.RUN,
    "python": TokenType.PYTHON,
    "php": TokenType.PHP,
    "javascript": TokenType.JAVASCRIPT,
    "js": TokenType.JAVASCRIPT,
    "ruby": TokenType.RUBY,
    "rb": TokenType.RUBY,
    "def": TokenType.DEF,
    "function": TokenType.FUNCTION,
    "return": TokenType.RETURN,
    "true": TokenType.TRUE,
    "false": TokenType.FALSE,
    "null": TokenType.NULL,
    "try": TokenType.TRY,
    "catch": TokenType.CATCH,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "not": TokenType.NOT,
}


class Token:
    __slots__ = ("type", "value", "line", "col")

    def __init__(self, type_: TokenType, value, line: int, col: int):
        self.type = type_
        self.value = value
        self.line = line
        self.col = col

    def __repr__(self):
        return f"Token({self.type.name}, {self.value!r}, L{self.line})"


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.lines = source.split("\n")
        self.line_idx = 0
        self.line_content = ""
        self.col = 0
        self.tokens: list[Token] = []
        self.indent_stack = [0]
        self.bracket_depth = 0
        self.pending_foreign = False
        self.foreign_base_indent = 0

    @property
    def line_num(self):
        return self.line_idx + 1

    def _ch(self):
        if self.col < len(self.line_content):
            return self.line_content[self.col]
        return None

    def _peek(self, n=1):
        p = self.col + n
        if p < len(self.line_content):
            return self.line_content[p]
        return None

    def _advance(self):
        ch = self.line_content[self.col]
        self.col += 1
        return ch

    def _skip_spaces(self):
        while self.col < len(self.line_content) and self.line_content[self.col] in (" ", "\t", "\r"):
            self.col += 1

    def _emit(self, tt, value, line=None, col=None):
        self.tokens.append(Token(tt, value, line or self.line_num, col or (self.col + 1)))

    # ── String reading ──

    def _read_string(self, quote):
        start_line = self.line_num
        if self._peek() == quote and self._peek(2) == quote:
            return self._read_triple_string(quote)
        self._advance()
        buf = []
        while self.col < len(self.line_content):
            ch = self._ch()
            if ch == "\\":
                self._advance()
                esc = self._ch()
                if esc is None:
                    raise LexerError("Unterminated string escape", start_line)
                buf.append({"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'", "$": "$"}.get(esc, esc))
                self._advance()
            elif ch == quote:
                self._advance()
                return "".join(buf)
            else:
                buf.append(ch)
                self._advance()
        raise LexerError("Unterminated string", start_line)

    def _read_triple_string(self, quote):
        start_line = self.line_num
        self._advance(); self._advance(); self._advance()
        buf = []
        while True:
            while self.col < len(self.line_content):
                if self._ch() == quote and self._peek() == quote and self._peek(2) == quote:
                    self._advance(); self._advance(); self._advance()
                    return "".join(buf)
                if self._ch() == "\\":
                    self._advance()
                    esc = self._ch()
                    if esc is not None:
                        buf.append({"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'", "$": "$"}.get(esc, esc))
                        self._advance()
                else:
                    buf.append(self._advance())
            self.line_idx += 1
            if self.line_idx >= len(self.lines):
                raise LexerError("Unterminated triple-quoted string", start_line)
            buf.append("\n")
            self.line_content = self.lines[self.line_idx]
            self.col = 0
        raise LexerError("Unterminated triple-quoted string", start_line)

    def _read_number(self):
        buf = []
        has_dot = False
        while self.col < len(self.line_content):
            ch = self._ch()
            if ch == "." and not has_dot and self._peek() and self._peek().isdigit():
                has_dot = True
                buf.append(ch)
                self._advance()
            elif ch and ch.isdigit():
                buf.append(ch)
                self._advance()
            else:
                break
        s = "".join(buf)
        return float(s) if has_dot else int(s)

    def _read_ident(self):
        buf = []
        while self.col < len(self.line_content):
            ch = self._ch()
            if ch and (ch.isalnum() or ch == "_"):
                buf.append(ch)
                self._advance()
            else:
                break
        return "".join(buf)

    # ── Indentation ──

    def _handle_indent(self, indent):
        curr = self.indent_stack[-1]
        if indent > curr:
            self.indent_stack.append(indent)
            self._emit(TokenType.INDENT, None)
        elif indent < curr:
            while self.indent_stack[-1] > indent:
                self.indent_stack.pop()
                self._emit(TokenType.DEDENT, None)
            if self.indent_stack[-1] != indent:
                raise LexerError("Inconsistent indentation", self.line_num)

    # ── Foreign code capture ──

    def _check_run_trigger(self, indent):
        n = len(self.tokens)
        if n < 4:
            return
        if (self.tokens[-1].type == TokenType.NEWLINE
                and self.tokens[-2].type == TokenType.COLON
                and self.tokens[-3].type in (TokenType.PYTHON, TokenType.PHP, TokenType.JAVASCRIPT, TokenType.RUBY)
                and self.tokens[-4].type == TokenType.RUN):
            self.pending_foreign = True
            self.foreign_base_indent = indent

    def _capture_foreign(self):
        foreign_lines = []
        while self.line_idx < len(self.lines):
            raw_line = self.lines[self.line_idx]
            stripped = raw_line.lstrip()
            indent = len(raw_line) - len(stripped)
            if not stripped:
                foreign_lines.append("")
                self.line_idx += 1
                continue
            if indent <= self.foreign_base_indent:
                break
            foreign_lines.append(raw_line)
            self.line_idx += 1
        while foreign_lines and not foreign_lines[-1].strip():
            foreign_lines.pop()
        code = textwrap.dedent("\n".join(foreign_lines))
        self._emit(TokenType.FOREIGN_CODE, code)
        self._emit(TokenType.NEWLINE, "\n")
        self.pending_foreign = False

    # ── Single token ──

    def _tokenize_one(self):
        ch = self._ch()
        ln = self.line_num
        col = self.col + 1

        if ch in ('"', "'"):
            val = self._read_string(ch)
            self.tokens.append(Token(TokenType.STRING, val, ln, col))
            return

        if ch.isdigit():
            val = self._read_number()
            self.tokens.append(Token(TokenType.NUMBER, val, ln, col))
            return

        if ch.isalpha() or ch == "_":
            word = self._read_ident()
            tt = KEYWORDS.get(word, TokenType.IDENT)
            val = word
            if tt == TokenType.TRUE:
                val = True
            elif tt == TokenType.FALSE:
                val = False
            elif tt == TokenType.NULL:
                val = None
            self.tokens.append(Token(tt, val, ln, col))
            return

        nx = self._peek()

        two_char = {
            ("=", "="): TokenType.EQ,
            ("!", "="): TokenType.NEQ,
            (">", "="): TokenType.GTE,
            ("<", "="): TokenType.LTE,
            ("=", ">"): TokenType.ARROW,
            ("+", "="): TokenType.PLUS_ASSIGN,
            ("-", "="): TokenType.MINUS_ASSIGN,
            ("*", "="): TokenType.STAR_ASSIGN,
            ("/", "="): TokenType.SLASH_ASSIGN,
            ("%", "="): TokenType.MOD_ASSIGN,
        }
        if (ch, nx) in two_char:
            tt = two_char[(ch, nx)]
            val = ch + nx
            self._advance(); self._advance()
            self.tokens.append(Token(tt, val, ln, col))
            return

        simple = {
            "+": TokenType.PLUS, "-": TokenType.MINUS,
            "*": TokenType.STAR, "/": TokenType.SLASH, "%": TokenType.MOD,
            ">": TokenType.GT, "<": TokenType.LT,
            "=": TokenType.ASSIGN, ",": TokenType.COMMA,
            ":": TokenType.COLON, ".": TokenType.DOT,
        }
        if ch in simple:
            self._advance()
            self.tokens.append(Token(simple[ch], ch, ln, col))
            return

        openers = {"(": TokenType.LPAREN, "[": TokenType.LBRACKET, "{": TokenType.LBRACE}
        if ch in openers:
            self.bracket_depth += 1
            self._advance()
            self.tokens.append(Token(openers[ch], ch, ln, col))
            return

        closers = {")": TokenType.RPAREN, "]": TokenType.RBRACKET, "}": TokenType.RBRACE}
        if ch in closers:
            self.bracket_depth = max(0, self.bracket_depth - 1)
            self._advance()
            self.tokens.append(Token(closers[ch], ch, ln, col))
            return

        if ch == "!":
            self._advance()
            self.tokens.append(Token(TokenType.NOT, "!", ln, col))
            return

        raise LexerError(f"Unexpected character: {ch!r}", ln, col)

    # ── Main tokenize ──

    def tokenize(self) -> list[Token]:
        while self.line_idx < len(self.lines):
            raw_line = self.lines[self.line_idx]
            stripped = raw_line.lstrip()
            indent = len(raw_line) - len(stripped)

            if not stripped:
                self.line_idx += 1
                continue

            if stripped.startswith("//") or stripped.startswith("#"):
                self.line_idx += 1
                continue

            if self.pending_foreign:
                if indent > self.foreign_base_indent:
                    self._capture_foreign()
                    continue
                else:
                    self.pending_foreign = False

            if self.bracket_depth == 0:
                self._handle_indent(indent)

            self.line_content = stripped
            self.col = 0

            while self.col < len(self.line_content):
                self._skip_spaces()
                if self.col >= len(self.line_content):
                    break
                ch = self._ch()
                if ch == "/" and self._peek() == "/":
                    break
                if ch == "#":
                    break
                if ch == ";":
                    self._advance()
                    if self.bracket_depth == 0:
                        self._emit(TokenType.NEWLINE, ";")
                    continue
                self._tokenize_one()

            if self.bracket_depth == 0:
                if not self.tokens or self.tokens[-1].type != TokenType.NEWLINE:
                    self._emit(TokenType.NEWLINE, "\n")

            self._check_run_trigger(indent)
            self.line_idx += 1

        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self._emit(TokenType.DEDENT, None)

        self.tokens.append(Token(TokenType.EOF, None, self.line_num, 0))
        return self.tokens
