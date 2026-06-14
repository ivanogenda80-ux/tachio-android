from ast_nodes import *


class TachioError(Exception):
    pass


class ReturnException(Exception):
    def __init__(self, value):
        self.value = value


class Environment:
    def __init__(self, parent=None):
        self.vars = {}
        self.parent = parent

    def define(self, name, value):
        self.vars[name] = value

    def get(self, name):
        env = self
        while env is not None:
            if name in env.vars:
                return env.vars[name]
            env = env.parent
        raise TachioError(f"Undefined variable '{name}'")

    def set(self, name, value):
        env = self
        while env is not None:
            if name in env.vars:
                env.vars[name] = value
                return
            env = env.parent
        raise TachioError(f"Undefined variable '{name}'")


class TachioFunction:
    def __init__(self, name, params, body, closure):
        self.name = name
        self.params = params
        self.body = body
        self.closure = closure

    def call(self, interpreter, args):
        if len(args) != len(self.params):
            raise TachioError(
                f"Function '{self.name}' expects {len(self.params)} args, got {len(args)}"
            )
        env = Environment(self.closure)
        for param, arg in zip(self.params, args):
            env.define(param, arg)
        try:
            return interpreter.exec_block(self.body, env)
        except ReturnException as r:
            return r.value

    def __repr__(self):
        return f"<fn {self.name or 'anonymous'}>"


def stringify(value):
    if value is None:
        return "nil"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, list):
        return "[" + ", ".join(stringify(v) for v in value) + "]"
    return str(value)


def is_truthy(value):
    if value is None or value is False:
        return False
    return True


class Interpreter:
    def __init__(self):
        self.globals = Environment()
        self.setup_builtins()

    def setup_builtins(self):
        self.globals.define("len", lambda *a: self._builtin_len(*a))
        self.globals.define("push", lambda *a: self._builtin_push(*a))
        self.globals.define("range", lambda *a: self._builtin_range(*a))
        self.globals.define("str", lambda v: stringify(v))
        self.globals.define("int", lambda v: int(v))
        self.globals.define("float", lambda v: float(v))

    def _builtin_len(self, value):
        return len(value)

    def _builtin_push(self, lst, value):
        if not isinstance(lst, list):
            raise TachioError("push() expects a list")
        lst.append(value)
        return lst

    def _builtin_range(self, *args):
        return list(range(*args))

    # ---- driver ----
    def run(self, program):
        result = None
        for stmt in program.statements:
            result = self.exec_stmt(stmt, self.globals)
        return result

    # ---- statement execution ----
    def exec_stmt(self, node, env):
        if isinstance(node, LetStmt):
            value = self.eval(node.value, env)
            env.define(node.name, value)
            return None

        if isinstance(node, FnDecl):
            fn = TachioFunction(node.name, node.params, node.body, env)
            env.define(node.name, fn)
            return None

        if isinstance(node, ReturnStmt):
            value = self.eval(node.value, env) if node.value is not None else None
            raise ReturnException(value)

        if isinstance(node, PrintStmt):
            values = [self.eval(a, env) for a in node.args]
            print(" ".join(stringify(v) for v in values))
            return None

        if isinstance(node, WhileStmt):
            while is_truthy(self.eval(node.condition, env)):
                self.exec_block(node.body, Environment(env))
            return None

        if isinstance(node, ExprStmt):
            return self.eval(node.expr, env)

        raise TachioError(f"Unknown statement node: {type(node).__name__}")

    def exec_block(self, block, env):
        """Execute a block's statements, returning the value of the last
        expression statement (block-as-expression semantics)."""
        result = None
        for stmt in block.statements:
            result = self.exec_stmt(stmt, env)
        return result

    # ---- expression evaluation ----
    def eval(self, node, env):
        if isinstance(node, NumberLit):
            return node.value

        if isinstance(node, StringLit):
            return node.value

        if isinstance(node, BoolLit):
            return node.value

        if isinstance(node, NilLit):
            return None

        if isinstance(node, ListLit):
            return [self.eval(e, env) for e in node.elements]

        if isinstance(node, Identifier):
            return env.get(node.name)

        if isinstance(node, Assign):
            value = self.eval(node.value, env)
            if isinstance(node.target, Identifier):
                env.set(node.target.name, value)
            elif isinstance(node.target, Index):
                obj = self.eval(node.target.obj, env)
                idx = self.eval(node.target.index, env)
                obj[idx] = value
            return value

        if isinstance(node, UnaryOp):
            val = self.eval(node.operand, env)
            if node.op == "-":
                return -val
            if node.op == "not":
                return not is_truthy(val)
            raise TachioError(f"Unknown unary operator {node.op}")

        if isinstance(node, BinOp):
            return self.eval_binop(node, env)

        if isinstance(node, LogicalOp):
            left = self.eval(node.left, env)
            if node.op == "and":
                if not is_truthy(left):
                    return left
                return self.eval(node.right, env)
            else:  # or
                if is_truthy(left):
                    return left
                return self.eval(node.right, env)

        if isinstance(node, IfExpr):
            if is_truthy(self.eval(node.condition, env)):
                return self.exec_block(node.then_branch, Environment(env))
            elif node.else_branch is not None:
                if isinstance(node.else_branch, IfExpr):
                    return self.eval(node.else_branch, env)
                return self.exec_block(node.else_branch, Environment(env))
            return None

        if isinstance(node, Block):
            return self.exec_block(node, Environment(env))

        if isinstance(node, FnExpr):
            return TachioFunction(None, node.params, node.body, env)

        if isinstance(node, Call):
            return self.eval_call(node, env)

        if isinstance(node, Index):
            obj = self.eval(node.obj, env)
            idx = self.eval(node.index, env)
            try:
                return obj[idx]
            except (IndexError, KeyError, TypeError) as e:
                raise TachioError(f"Index error: {e}")

        raise TachioError(f"Unknown expression node: {type(node).__name__}")

    def eval_binop(self, node, env):
        left = self.eval(node.left, env)
        right = self.eval(node.right, env)
        op = node.op

        if op == "+":
            if isinstance(left, str) or isinstance(right, str):
                return stringify(left) + stringify(right)
            if isinstance(left, list) and isinstance(right, list):
                return left + right
            return left + right
        if op == "-":
            return left - right
        if op == "*":
            return left * right
        if op == "/":
            if right == 0:
                raise TachioError("Division by zero")
            if isinstance(left, int) and isinstance(right, int) and left % right == 0:
                return left // right
            return left / right
        if op == "%":
            return left % right
        if op == "==":
            return left == right
        if op == "!=":
            return left != right
        if op == "<":
            return left < right
        if op == ">":
            return left > right
        if op == "<=":
            return left <= right
        if op == ">=":
            return left >= right

        raise TachioError(f"Unknown binary operator {op}")

    def eval_call(self, node, env):
        callee = self.eval(node.callee, env)
        args = [self.eval(a, env) for a in node.args]

        if isinstance(callee, TachioFunction):
            return callee.call(self, args)
        if callable(callee):
            return callee(*args)

        raise TachioError(f"'{stringify(callee)}' is not callable")
