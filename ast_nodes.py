class Node:
    pass


class Program(Node):
    def __init__(self, statements):
        self.statements = statements


class NumberLit(Node):
    def __init__(self, value):
        self.value = value


class StringLit(Node):
    def __init__(self, value):
        self.value = value


class BoolLit(Node):
    def __init__(self, value):
        self.value = value


class NilLit(Node):
    pass


class ListLit(Node):
    def __init__(self, elements):
        self.elements = elements


class Identifier(Node):
    def __init__(self, name):
        self.name = name


class LetStmt(Node):
    def __init__(self, name, value):
        self.name = name
        self.value = value


class Assign(Node):
    def __init__(self, target, value):
        self.target = target
        self.value = value


class BinOp(Node):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right


class UnaryOp(Node):
    def __init__(self, op, operand):
        self.op = op
        self.operand = operand


class LogicalOp(Node):
    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right


class IfExpr(Node):
    def __init__(self, condition, then_branch, else_branch):
        self.condition = condition
        self.then_branch = then_branch  # Block
        self.else_branch = else_branch  # Block or None


class WhileStmt(Node):
    def __init__(self, condition, body):
        self.condition = condition
        self.body = body  # Block


class Block(Node):
    def __init__(self, statements):
        self.statements = statements


class FnDecl(Node):
    def __init__(self, name, params, body):
        self.name = name
        self.params = params
        self.body = body  # Block


class FnExpr(Node):
    def __init__(self, params, body):
        self.params = params
        self.body = body


class Call(Node):
    def __init__(self, callee, args):
        self.callee = callee
        self.args = args


class Index(Node):
    def __init__(self, obj, index):
        self.obj = obj
        self.index = index


class ReturnStmt(Node):
    def __init__(self, value):
        self.value = value


class PrintStmt(Node):
    def __init__(self, args):
        self.args = args


class ExprStmt(Node):
    def __init__(self, expr):
        self.expr = expr
