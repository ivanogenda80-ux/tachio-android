KEYWORDS = {"let", "fn", "if", "else", "while", "return", "true", "false", "nil", "print", "and", "or", "not"}

class Token:
    def __init__(self, type_, value, line):
        self.type = type_
        self.value = value
        self.line = line

    def __repr__(self):
        return f"Token({self.type!r}, {self.value!r})"


SYMBOLS = [
    ("==", "EQ"), ("!=", "NEQ"), ("<=", "LTE"), (">=", "GTE"),
    ("&&", "AND"), ("||", "OR"),
    ("+", "PLUS"), ("-", "MINUS"), ("*", "STAR"), ("/", "SLASH"), ("%", "PERCENT"),
    ("=", "ASSIGN"), ("<", "LT"), (">", "GT"),
    ("(", "LPAREN"), (")", "RPAREN"),
    ("{", "LBRACE"), ("}", "RBRACE"),
    ("[", "LBRACKET"), ("]", "RBRACKET"),
    (",", "COMMA"), (";", "SEMI"), (":", "COLON"),
]


def tokenize(source):
    tokens = []
    i = 0
    line = 1
    n = len(source)
    while i < n:
        c = source[i]

        if c == "\n":
            line += 1
            i += 1
            continue

        if c in " \t\r":
            i += 1
            continue

        # comments
        if c == "#":
            while i < n and source[i] != "\n":
                i += 1
            continue

        # numbers
        if c.isdigit():
            start = i
            while i < n and source[i].isdigit():
                i += 1
            if i < n and source[i] == "." and i + 1 < n and source[i+1].isdigit():
                i += 1
                while i < n and source[i].isdigit():
                    i += 1
                tokens.append(Token("NUMBER", float(source[start:i]), line))
            else:
                tokens.append(Token("NUMBER", int(source[start:i]), line))
            continue

        # strings
        if c == '"':
            i += 1
            start = i
            buf = []
            while i < n and source[i] != '"':
                if source[i] == "\\" and i + 1 < n:
                    nxt = source[i+1]
                    esc = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(nxt, nxt)
                    buf.append(esc)
                    i += 2
                    continue
                buf.append(source[i])
                i += 1
            i += 1  # closing quote
            tokens.append(Token("STRING", "".join(buf), line))
            continue

        # identifiers / keywords
        if c.isalpha() or c == "_":
            start = i
            while i < n and (source[i].isalnum() or source[i] == "_"):
                i += 1
            word = source[start:i]
            if word in KEYWORDS:
                tokens.append(Token(word.upper(), word, line))
            else:
                tokens.append(Token("IDENT", word, line))
            continue

        # symbols (longest match first)
        matched = False
        for sym, tname in SYMBOLS:
            if source.startswith(sym, i):
                tokens.append(Token(tname, sym, line))
                i += len(sym)
                matched = True
                break
        if matched:
            continue

        raise SyntaxError(f"Unexpected character {c!r} at line {line}")

    tokens.append(Token("EOF", None, line))
    return tokens
