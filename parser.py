from lexer import tokenize
from ast_nodes import *


class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    # ---- helpers ----
    def peek(self, offset=0):
        return self.tokens[self.pos + offset]

    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def check(self, type_):
        return self.peek().type == type_

    def match(self, *types):
        if self.peek().type in types:
            return self.advance()
        return None

    def expect(self, type_, msg=None):
        if self.check(type_):
            return self.advance()
        tok = self.peek()
        raise ParseError(msg or f"Expected {type_} but got {tok.type} ({tok.value!r}) at line {tok.line}")

    def skip_semis(self):
        while self.match("SEMI"):
            pass

    # ---- entry point ----
    def parse_program(self):
        statements = []
        self.skip_semis()
        while not self.check("EOF"):
            statements.append(self.statement())
            self.skip_semis()
        return Program(statements)

    # ---- statements ----
    def statement(self):
        if self.check("LET"):
            return self.let_stmt()
        if self.check("FN") and self.peek(1).type == "IDENT":
            return self.fn_decl()
        if self.check("RETURN"):
            return self.return_stmt()
        if self.check("PRINT"):
            return self.print_stmt()
        if self.check("WHILE"):
            return self.while_stmt()
        # if-as-statement, blocks, expr statements all flow through expr
        expr = self.expression()
        self.skip_semis()
        return ExprStmt(expr)

    def let_stmt(self):
        self.expect("LET")
        name = self.expect("IDENT").value
        self.expect("ASSIGN")
        value = self.expression()
        self.skip_semis()
        return LetStmt(name, value)

    def fn_decl(self):
        self.expect("FN")
        name = self.expect("IDENT").value
        self.expect("LPAREN")
        params = self.param_list()
        self.expect("RPAREN")
        body = self.block()
        return FnDecl(name, params, body)

    def param_list(self):
        params = []
        if not self.check("RPAREN"):
            params.append(self.expect("IDENT").value)
            while self.match("COMMA"):
                params.append(self.expect("IDENT").value)
        return params

    def return_stmt(self):
        self.expect("RETURN")
        value = None
        if not self.check("SEMI") and not self.check("RBRACE") and not self.check("EOF"):
            value = self.expression()
        self.skip_semis()
        return ReturnStmt(value)

    def print_stmt(self):
        self.expect("PRINT")
        self.expect("LPAREN")
        args = []
        if not self.check("RPAREN"):
            args.append(self.expression())
            while self.match("COMMA"):
                args.append(self.expression())
        self.expect("RPAREN")
        self.skip_semis()
        return PrintStmt(args)

    def while_stmt(self):
        self.expect("WHILE")
        cond = self.expression()
        body = self.block()
        return WhileStmt(cond, body)

    def block(self):
        self.expect("LBRACE")
        statements = []
        self.skip_semis()
        while not self.check("RBRACE"):
            statements.append(self.statement())
            self.skip_semis()
        self.expect("RBRACE")
        return Block(statements)

    # ---- expressions (precedence climbing) ----
    def expression(self):
        return self.assignment()

    def assignment(self):
        expr = self.logic_or()
        if self.check("ASSIGN"):
            self.advance()
            value = self.assignment()
            if isinstance(expr, (Identifier, Index)):
                return Assign(expr, value)
            raise ParseError("Invalid assignment target")
        return expr

    def logic_or(self):
        expr = self.logic_and()
        while self.check("OR"):
            self.advance()
            right = self.logic_and()
            expr = LogicalOp("or", expr, right)
        return expr

    def logic_and(self):
        expr = self.equality()
        while self.check("AND"):
            self.advance()
            right = self.equality()
            expr = LogicalOp("and", expr, right)
        return expr

    def equality(self):
        expr = self.comparison()
        while self.peek().type in ("EQ", "NEQ"):
            op = self.advance().value
            right = self.comparison()
            expr = BinOp(op, expr, right)
        return expr

    def comparison(self):
        expr = self.additive()
        while self.peek().type in ("LT", "GT", "LTE", "GTE"):
            op = self.advance().value
            right = self.additive()
            expr = BinOp(op, expr, right)
        return expr

    def additive(self):
        expr = self.multiplicative()
        while self.peek().type in ("PLUS", "MINUS"):
            op = self.advance().value
            right = self.multiplicative()
            expr = BinOp(op, expr, right)
        return expr

    def multiplicative(self):
        expr = self.unary()
        while self.peek().type in ("STAR", "SLASH", "PERCENT"):
            op = self.advance().value
            right = self.unary()
            expr = BinOp(op, expr, right)
        return expr

    def unary(self):
        if self.peek().type in ("MINUS", "NOT"):
            op = self.advance().value
            operand = self.unary()
            return UnaryOp(op, operand)
        return self.call_or_index()

    def call_or_index(self):
        expr = self.primary()
        while True:
            if self.check("LPAREN"):
                self.advance()
                args = []
                if not self.check("RPAREN"):
                    args.append(self.expression())
                    while self.match("COMMA"):
                        args.append(self.expression())
                self.expect("RPAREN")
                expr = Call(expr, args)
            elif self.check("LBRACKET"):
                self.advance()
                index = self.expression()
                self.expect("RBRACKET")
                expr = Index(expr, index)
            else:
                break
        return expr

    def primary(self):
        tok = self.peek()

        if tok.type == "NUMBER":
            self.advance()
            return NumberLit(tok.value)

        if tok.type == "STRING":
            self.advance()
            return StringLit(tok.value)

        if tok.type == "TRUE":
            self.advance()
            return BoolLit(True)

        if tok.type == "FALSE":
            self.advance()
            return BoolLit(False)

        if tok.type == "NIL":
            self.advance()
            return NilLit()

        if tok.type == "IDENT":
            self.advance()
            return Identifier(tok.value)

        if tok.type == "LPAREN":
            self.advance()
            expr = self.expression()
            self.expect("RPAREN")
            return expr

        if tok.type == "LBRACKET":
            self.advance()
            elements = []
            if not self.check("RBRACKET"):
                elements.append(self.expression())
                while self.match("COMMA"):
                    elements.append(self.expression())
            self.expect("RBRACKET")
            return ListLit(elements)

        if tok.type == "IF":
            return self.if_expr()

        if tok.type == "FN":
            return self.fn_expr()

        if tok.type == "LBRACE":
            return self.block()

        raise ParseError(f"Unexpected token {tok.type} ({tok.value!r}) at line {tok.line}")

    def if_expr(self):
        self.expect("IF")
        cond = self.expression()
        then_branch = self.block()
        else_branch = None
        if self.match("ELSE"):
            if self.check("IF"):
                else_branch = self.if_expr()
            else:
                else_branch = self.block()
        return IfExpr(cond, then_branch, else_branch)

    def fn_expr(self):
        self.expect("FN")
        self.expect("LPAREN")
        params = self.param_list()
        self.expect("RPAREN")
        body = self.block()
        return FnExpr(params, body)


def parse(source):
    tokens = tokenize(source)
    return Parser(tokens).parse_program()
