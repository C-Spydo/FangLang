from .lexer import Lexer, Token, TokenType
from .ast_nodes import (
    Program, AssignStatement, CompoundAssignStatement, PrintStatement,
    IfStatement, ForStatement, FunctionDef, ReturnStatement, TryStatement,
    RunExpression, BinaryExpression, UnaryExpression, TernaryExpression,
    Literal, Identifier, FunctionCall, MethodCall, PropertyAccess,
    IndexAccess, ArrowFunction, ListLiteral, ObjectLiteral,
    ExpressionStatement,
)
from .errors import ParseError


COMPOUND_OPS = {
    TokenType.PLUS_ASSIGN, TokenType.MINUS_ASSIGN,
    TokenType.STAR_ASSIGN, TokenType.SLASH_ASSIGN,
    TokenType.MOD_ASSIGN,
}


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def _current(self) -> Token:
        return self.tokens[self.pos]

    def _peek(self, offset=1) -> Token:
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]

    def _eat(self, tt: TokenType) -> Token:
        tok = self._current()
        if tok.type != tt:
            raise ParseError(
                f"Expected {tt.name}, got {tok.type.name} ({tok.value!r})",
                tok.line, tok.col,
            )
        self.pos += 1
        return tok

    def _match(self, *types) -> Token | None:
        if self._current().type in types:
            tok = self._current()
            self.pos += 1
            return tok
        return None

    def _at(self, *types) -> bool:
        return self._current().type in types

    def _skip_newlines(self):
        while self._at(TokenType.NEWLINE):
            self.pos += 1

    # ── Program ──

    def parse(self) -> Program:
        stmts = []
        self._skip_newlines()
        while not self._at(TokenType.EOF):
            stmts.append(self._statement())
            self._skip_newlines()
        return Program(statements=stmts)

    # ── Statements ──

    def _statement(self):
        tt = self._current().type

        if tt in (TokenType.PRINT, TokenType.CHANT):
            return self._print_stmt()
        if tt == TokenType.IF:
            return self._if_stmt()
        if tt == TokenType.FOR:
            return self._for_stmt()
        if tt in (TokenType.DEF, TokenType.FUNCTION):
            return self._func_def()
        if tt == TokenType.RETURN:
            return self._return_stmt()
        if tt == TokenType.TRY:
            return self._try_stmt()
        if tt == TokenType.LET:
            return self._let_assignment()

        if tt == TokenType.IDENT:
            nxt = self._peek().type
            if nxt == TokenType.ASSIGN:
                return self._assignment()
            if nxt in COMPOUND_OPS:
                return self._compound_assignment()
            if nxt == TokenType.COLON:
                if (self._peek(2).type == TokenType.IDENT
                        and self._peek(3).type == TokenType.ASSIGN):
                    return self._typed_assignment()

        return self._expr_stmt()

    def _let_assignment(self):
        self._eat(TokenType.LET)
        return self._assignment()

    def _assignment(self):
        tok = self._eat(TokenType.IDENT)
        self._eat(TokenType.ASSIGN)
        value = self._expression()
        self._eat(TokenType.NEWLINE)
        return AssignStatement(name=tok.value, value=value, line=tok.line)

    def _typed_assignment(self):
        tok = self._eat(TokenType.IDENT)
        self._eat(TokenType.COLON)
        type_tok = self._eat(TokenType.IDENT)
        self._eat(TokenType.ASSIGN)
        value = self._expression()
        self._eat(TokenType.NEWLINE)
        return AssignStatement(name=tok.value, value=value, type_hint=type_tok.value, line=tok.line)

    def _compound_assignment(self):
        tok = self._eat(TokenType.IDENT)
        op_tok = self._current()
        self.pos += 1
        value = self._expression()
        self._eat(TokenType.NEWLINE)
        return CompoundAssignStatement(name=tok.value, op=op_tok.value, value=value, line=tok.line)

    def _print_stmt(self):
        tok = self._match(TokenType.PRINT, TokenType.CHANT)
        value = self._expression()
        self._eat(TokenType.NEWLINE)
        return PrintStatement(value=value, line=tok.line)

    def _block(self) -> list:
        self._eat(TokenType.COLON)
        self._eat(TokenType.NEWLINE)
        self._eat(TokenType.INDENT)
        stmts = []
        while not self._at(TokenType.DEDENT, TokenType.EOF):
            self._skip_newlines()
            if self._at(TokenType.DEDENT, TokenType.EOF):
                break
            stmts.append(self._statement())
        self._eat(TokenType.DEDENT)
        return stmts

    def _if_stmt(self):
        tok = self._eat(TokenType.IF)
        condition = self._expression()
        body = self._block()
        else_body = []
        if self._match(TokenType.ELSE):
            if self._at(TokenType.IF):
                else_body = [self._if_stmt()]
            else:
                else_body = self._block()
        return IfStatement(condition=condition, body=body, else_body=else_body, line=tok.line)

    def _for_stmt(self):
        tok = self._eat(TokenType.FOR)
        var1 = self._eat(TokenType.IDENT)
        var2 = None
        if self._match(TokenType.COMMA):
            var2_tok = self._eat(TokenType.IDENT)
            var2 = var2_tok.value
        self._eat(TokenType.IN)
        iterable = self._expression()
        body = self._block()
        return ForStatement(var_name=var1.value, var_name2=var2, iterable=iterable, body=body, line=tok.line)

    def _func_def(self):
        tok = self._match(TokenType.DEF, TokenType.FUNCTION)
        name_tok = self._eat(TokenType.IDENT)
        self._eat(TokenType.LPAREN)
        params = []
        if not self._at(TokenType.RPAREN):
            params.append(self._param())
            while self._match(TokenType.COMMA):
                params.append(self._param())
        self._eat(TokenType.RPAREN)
        body = self._block()
        return FunctionDef(name=name_tok.value, params=params, body=body, line=tok.line)

    def _param(self):
        name_tok = self._eat(TokenType.IDENT)
        default = None
        if self._match(TokenType.ASSIGN):
            default = self._expression()
        return (name_tok.value, default)

    def _return_stmt(self):
        tok = self._eat(TokenType.RETURN)
        value = None
        if not self._at(TokenType.NEWLINE, TokenType.EOF, TokenType.DEDENT):
            value = self._expression()
        self._eat(TokenType.NEWLINE)
        return ReturnStatement(value=value, line=tok.line)

    def _try_stmt(self):
        tok = self._eat(TokenType.TRY)
        try_body = self._block()
        self._eat(TokenType.CATCH)
        catch_body = self._block()
        return TryStatement(try_body=try_body, catch_body=catch_body, line=tok.line)

    def _expr_stmt(self):
        tok = self._current()
        expr = self._expression()
        self._eat(TokenType.NEWLINE)
        return ExpressionStatement(expression=expr, line=tok.line)

    # ── Expressions ──

    def _expression(self):
        return self._ternary()

    def _ternary(self):
        left = self._or_expr()
        if self._at(TokenType.IF):
            self._eat(TokenType.IF)
            condition = self._or_expr()
            self._eat(TokenType.ELSE)
            false_val = self._ternary()
            return TernaryExpression(true_value=left, condition=condition, false_value=false_val, line=left.line)
        return left

    def _or_expr(self):
        left = self._and_expr()
        while self._at(TokenType.OR):
            op = self._eat(TokenType.OR)
            right = self._and_expr()
            left = BinaryExpression(left, "or", right, line=op.line)
        return left

    def _and_expr(self):
        left = self._equality()
        while self._at(TokenType.AND):
            op = self._eat(TokenType.AND)
            right = self._equality()
            left = BinaryExpression(left, "and", right, line=op.line)
        return left

    def _equality(self):
        left = self._comparison()
        while self._at(TokenType.EQ, TokenType.NEQ):
            op = self._current(); self.pos += 1
            right = self._comparison()
            left = BinaryExpression(left, op.value, right, line=op.line)
        return left

    def _comparison(self):
        left = self._addition()
        while self._at(TokenType.GT, TokenType.LT, TokenType.GTE, TokenType.LTE):
            op = self._current(); self.pos += 1
            right = self._addition()
            left = BinaryExpression(left, op.value, right, line=op.line)
        return left

    def _addition(self):
        left = self._multiplication()
        while self._at(TokenType.PLUS, TokenType.MINUS):
            op = self._current(); self.pos += 1
            right = self._multiplication()
            left = BinaryExpression(left, op.value, right, line=op.line)
        return left

    def _multiplication(self):
        left = self._unary()
        while self._at(TokenType.STAR, TokenType.SLASH, TokenType.MOD):
            op = self._current(); self.pos += 1
            right = self._unary()
            left = BinaryExpression(left, op.value, right, line=op.line)
        return left

    def _unary(self):
        if self._at(TokenType.MINUS):
            op = self._current(); self.pos += 1
            return UnaryExpression("-", self._unary(), line=op.line)
        if self._at(TokenType.NOT):
            op = self._current(); self.pos += 1
            return UnaryExpression("not", self._unary(), line=op.line)
        return self._postfix()

    def _postfix(self):
        expr = self._primary()
        while True:
            if self._at(TokenType.DOT):
                self._eat(TokenType.DOT)
                name_tok = self._eat(TokenType.IDENT)
                if self._at(TokenType.LPAREN):
                    self._eat(TokenType.LPAREN)
                    args = self._arg_list()
                    self._eat(TokenType.RPAREN)
                    expr = MethodCall(object=expr, method=name_tok.value, args=args, line=name_tok.line)
                else:
                    expr = PropertyAccess(object=expr, property=name_tok.value, line=name_tok.line)
            elif self._at(TokenType.LBRACKET):
                self._eat(TokenType.LBRACKET)
                index = self._expression()
                self._eat(TokenType.RBRACKET)
                expr = IndexAccess(object=expr, index=index, line=expr.line)
            elif self._at(TokenType.LPAREN) and isinstance(expr, Identifier):
                self._eat(TokenType.LPAREN)
                args = self._arg_list()
                self._eat(TokenType.RPAREN)
                expr = FunctionCall(name=expr.name, args=args, line=expr.line)
            else:
                break
        return expr

    def _primary(self):
        tok = self._current()

        if tok.type == TokenType.RUN:
            return self._run_expr()

        if tok.type in (TokenType.NUMBER, TokenType.STRING,
                        TokenType.TRUE, TokenType.FALSE, TokenType.NULL):
            self.pos += 1
            return Literal(value=tok.value, line=tok.line)

        if tok.type == TokenType.IDENT:
            if self._peek().type == TokenType.ARROW:
                self.pos += 1
                self._eat(TokenType.ARROW)
                body = self._expression()
                return ArrowFunction(params=[tok.value], body=body, line=tok.line)
            self.pos += 1
            return Identifier(name=tok.value, line=tok.line)

        if tok.type == TokenType.LPAREN:
            if self._is_arrow_params():
                return self._multi_arrow()
            self._eat(TokenType.LPAREN)
            expr = self._expression()
            self._eat(TokenType.RPAREN)
            return expr

        if tok.type == TokenType.LBRACKET:
            return self._list_literal()

        if tok.type == TokenType.LBRACE:
            return self._object_literal()

        raise ParseError(
            f"Unexpected token: {tok.type.name} ({tok.value!r})",
            tok.line, tok.col,
        )

    def _is_arrow_params(self):
        saved = self.pos
        try:
            if self.tokens[self.pos].type != TokenType.LPAREN:
                return False
            self.pos += 1
            if self._at(TokenType.RPAREN):
                self.pos += 1
                return self._at(TokenType.ARROW)
            if not self._at(TokenType.IDENT):
                return False
            self.pos += 1
            while self._at(TokenType.COMMA):
                self.pos += 1
                if not self._at(TokenType.IDENT):
                    return False
                self.pos += 1
            if not self._at(TokenType.RPAREN):
                return False
            self.pos += 1
            return self._at(TokenType.ARROW)
        finally:
            self.pos = saved

    def _multi_arrow(self):
        tok = self._eat(TokenType.LPAREN)
        params = []
        if not self._at(TokenType.RPAREN):
            params.append(self._eat(TokenType.IDENT).value)
            while self._match(TokenType.COMMA):
                params.append(self._eat(TokenType.IDENT).value)
        self._eat(TokenType.RPAREN)
        self._eat(TokenType.ARROW)
        body = self._expression()
        return ArrowFunction(params=params, body=body, line=tok.line)

    def _run_expr(self):
        tok = self._eat(TokenType.RUN)
        runtime_map = {
            TokenType.PYTHON: "python",
            TokenType.PHP: "php",
            TokenType.JAVASCRIPT: "javascript",
            TokenType.RUBY: "ruby",
        }
        if self._current().type in runtime_map:
            runtime = runtime_map[self._current().type]
            self.pos += 1
        else:
            raise ParseError("Expected 'python', 'php', 'javascript', or 'ruby' after 'run'", tok.line, tok.col)
        self._eat(TokenType.COLON)
        self._eat(TokenType.NEWLINE)
        code_tok = self._eat(TokenType.FOREIGN_CODE)
        return RunExpression(runtime=runtime, code=code_tok.value, line=tok.line)

    def _arg_list(self) -> list:
        args = []
        if not self._at(TokenType.RPAREN):
            args.append(self._expression())
            while self._match(TokenType.COMMA):
                if self._at(TokenType.RPAREN):
                    break
                args.append(self._expression())
        return args

    def _list_literal(self):
        tok = self._eat(TokenType.LBRACKET)
        elements = []
        if not self._at(TokenType.RBRACKET):
            elements.append(self._expression())
            while self._match(TokenType.COMMA):
                if self._at(TokenType.RBRACKET):
                    break
                elements.append(self._expression())
        self._eat(TokenType.RBRACKET)
        return ListLiteral(elements=elements, line=tok.line)

    def _object_literal(self):
        tok = self._eat(TokenType.LBRACE)
        pairs = []
        if not self._at(TokenType.RBRACE):
            key = self._eat(TokenType.STRING)
            self._eat(TokenType.COLON)
            val = self._expression()
            pairs.append((key.value, val))
            while self._match(TokenType.COMMA):
                if self._at(TokenType.RBRACE):
                    break
                key = self._eat(TokenType.STRING)
                self._eat(TokenType.COLON)
                val = self._expression()
                pairs.append((key.value, val))
        self._eat(TokenType.RBRACE)
        return ObjectLiteral(pairs=pairs, line=tok.line)


def parse_source(source: str) -> Program:
    lexer = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    return parser.parse()
