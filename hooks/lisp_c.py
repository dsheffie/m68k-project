"""MkDocs hook: show each Nqthm (```lisp) block next to a C-like rendering.

The C-like side is generated at build time from the Lisp itself, so it can't
drift from the spec text the formal-spec repo quotes. It is a reading aid,
not a compiler: values stay untyped, `if` becomes if/else (or ?: inside an
expression), `let` becomes assignments, the arithmetic and comparison
primitives become infix operators, quoted symbols become strings, and every
other function stays a call with `-` spelled `_`. A block that does not parse
is left as Lisp only.
"""

import re

# ---------------------------------------------------------------------------
# Reader
# ---------------------------------------------------------------------------


class Sym(str):
    pass


class Quote:
    def __init__(self, x):
        self.x = x


class List(list):
    line0 = line1 = 0


TOKEN = re.compile(r"\s+|;[^\n]*|[()']|[^\s()';]+")


def read_all(text):
    """Parse text into (forms, comments); comments are (line, text)."""
    toks, comments, line = [], [], 1
    for m in TOKEN.finditer(text):
        t = m.group()
        if t.isspace():
            line += t.count("\n")
        elif t.startswith(";"):
            comments.append((line, t.lstrip(";").strip()))
        else:
            toks.append((t, line))
    pos = 0

    def form():
        nonlocal pos
        if pos >= len(toks):
            raise ValueError("unexpected end")
        t, ln = toks[pos]
        pos += 1
        if t == "(":
            lst = List()
            lst.line0 = ln
            while True:
                if pos >= len(toks):
                    raise ValueError("unclosed (")
                if toks[pos][0] == ")":
                    lst.line1 = toks[pos][1]
                    pos += 1
                    return lst
                lst.append(form())
        if t == ")":
            raise ValueError("unexpected )")
        if t == "'":
            return Quote(form())
        return Sym(t)

    forms = []
    while pos < len(toks):
        forms.append(form())
    return forms, comments


# ---------------------------------------------------------------------------
# Expressions
# ---------------------------------------------------------------------------

INFIX = {"plus": "+", "difference": "-", "times": "*", "quotient": "/",
         "remainder": "%", "equal": "==", "lessp": "<", "leq": "<=",
         "greaterp": ">", "geq": ">=", "and": "&&", "or": "||"}
ASSOC = {"+", "*", "&&", "||"}
PREC = {"?:": 0, "||": 1, "&&": 2, "==": 3, "!=": 3, "<": 4, "<=": 4, ">": 4,
        ">=": 4, "<<": 5, "+": 6, "-": 6, "*": 7, "/": 7, "%": 7, "!": 8}
WIDTH = 64


def name(s):
    if s == "t":
        return "true"
    if s == "f":
        return "false"
    if s == "nil":
        return "nil"
    return s.replace("-", "_").replace("&", "_")


# Lisp's convention: a trailing p marks a predicate (evenp, mc-haltp,
# long-readp, add-addr-modep1). These read as is_even, is_mc_halt, ... The
# names in the spec that end in p but are not predicates end in one of these
# words.
NOT_PRED = {"group", "subgroup", "disp", "loop", "sp", "map", "app", "exp",
            "temp", "tmp"}
PRED = re.compile(r"^(.*?)p(\d*)$")


def fname(f):
    """A function's name: a predicate reads as is_<name>."""
    last = re.split(r"[-&]", f)[-1]
    m = PRED.match(f)
    if m and len(last) >= 3 and re.sub(r"\d+$", "", last) not in NOT_PRED \
            and m.group(1)[-1:] not in ("-", "&", ""):
        return "is_" + name(m.group(1)) + m.group(2)
    return name(f)


def flat(e):
    """Render e on one line; returns (text, op) where op is its infix
    operator (for parenthesising) or None."""
    if isinstance(e, Quote):
        x = e.x
        if isinstance(x, Sym):
            return '"%s"' % x, None
        return "'" + flat(x)[0], None
    if isinstance(e, Sym):
        return (e if e[:1].isdigit() or e == "..." else name(e)), None
    if not e:
        return "nil", None
    f, args = e[0], e[1:]
    if isinstance(f, Sym):
        if f in INFIX and len(args) >= 2:
            op = INFIX[f]
            parts = [paren(a, op) for a in args]
            return (" %s " % op).join(parts), op
        if f == "not" and len(args) == 1:
            a = args[0]
            if isinstance(a, List) and len(a) == 3 and a[0] == "equal":
                return "%s != %s" % (paren(a[1], "!="), paren(a[2], "!=")), "!="
            return "!" + paren(args[0], "!"), None
        if f == "zerop" and len(args) == 1:
            return "%s == 0" % paren(args[0], "=="), "=="
        if f == "sub1" and len(args) == 1:
            return "%s - 1" % paren(args[0], "-"), "-"
        if f == "add1" and len(args) == 1:
            return "%s + 1" % paren(args[0], "+"), "+"
        if f == "minus" and len(args) == 1:
            return "-" + paren(args[0], "!"), None
        if f == "exp" and len(args) == 2 and args[0] == "2":
            return "1 << %s" % paren(args[1], "<<"), "<<"
        if f == "if" and len(args) == 3:
            c, a, b = (paren(x, "?:") for x in args)
            return "%s ? %s : %s" % (c, a, b), "?:"
        return "%s(%s)" % (fname(f), ", ".join(flat(a)[0] for a in args)), None
    return "(%s)(%s)" % (flat(f)[0], ", ".join(flat(a)[0] for a in args)), None


def paren(e, outer):
    s, op = flat(e)
    if op is None or (op == outer and op in ASSOC) or PREC[op] > PREC[outer]:
        return s
    return "(" + s + ")"


def expr(e, col, base):
    """Render e starting at column col, breaking a long call one argument per
    line (indented from base) and a long +, && or || chain one operand per
    line. Returns a list of lines (the first without indentation)."""
    s, _ = flat(e)
    if col + len(s) <= WIDTH or not isinstance(e, List) or not e:
        return [s]
    f, args = e[0], e[1:]
    if not isinstance(f, Sym) or not args:
        return [s]
    if f in INFIX and INFIX[f] in ASSOC:
        op = INFIX[f]

        def chain(x):
            if isinstance(x, List) and len(x) >= 3 and x[0] == f:
                return [y for a in x[1:] for y in chain(a)]
            return [x]
        out = []
        for i, a in enumerate(chain(e)):
            t = paren(a, op)
            out.append(t if i == 0 else " " * (base + 4) + op + " " + t)
        return out
    if f in INFIX or f in ("not", "zerop", "sub1", "add1", "minus", "exp", "if"):
        return [s]
    out = [fname(f) + "("]
    for i, a in enumerate(args):
        sub = expr(a, base + 4, base + 4)
        sub[-1] += "," if i < len(args) - 1 else ")"
        out.append(" " * (base + 4) + sub[0])
        out.extend(sub[1:])
    return out


# ---------------------------------------------------------------------------
# Statements
# ---------------------------------------------------------------------------


class Out:
    def __init__(self, comments):
        self.lines = []
        self.comments = sorted(comments)

    def take_comments(self, e):
        """Comments on the lines e spans, removed from the pool."""
        if not isinstance(e, List):
            return []
        got = [c for c in self.comments if e.line0 <= c[0] <= e.line1]
        self.comments = [c for c in self.comments if c not in got]
        return [t for _, t in got]

    def emit(self, ind, text, comments=()):
        tail = "".join("  // " + c for c in comments)
        if ind + len(text) + len(tail) > WIDTH + 6:
            # too long with the comment beside it: put it on the line above
            for c in comments:
                self.lines.append(" " * ind + "// " + c)
            tail = ""
        self.lines.append(" " * ind + text + tail)


def stmt(out, e, ind, ret="return "):
    if isinstance(e, Sym) and e == "...":
        out.emit(ind, "...")
        return
    if isinstance(e, List) and e and isinstance(e[0], Sym):
        f = e[0]
        if f == "if" and len(e) == 4:
            c = flat(e[1])[0]
            out.emit(ind, "if (%s) {" % c)
            stmt(out, e[2], ind + 4)
            alt = e[3]
            while isinstance(alt, List) and len(alt) == 4 and alt[0] == "if":
                out.emit(ind, "} else if (%s) {" % flat(alt[1])[0])
                stmt(out, alt[2], ind + 4)
                alt = alt[3]
            out.emit(ind, "} else {")
            stmt(out, alt, ind + 4)
            out.emit(ind, "}")
            return
        if f == "let" and len(e) == 3 and isinstance(e[1], List):
            for b in e[1]:
                if isinstance(b, List) and len(b) == 2:
                    lines = expr(b[1], ind + len(name(b[0])) + 3, ind)
                    lines[0] = "%s = %s" % (name(b[0]), lines[0])
                    lines[-1] += ";"
                    cm = out.take_comments(b)
                    out.emit(ind, lines[0], cm if len(lines) == 1 else ())
                    for ln in lines[1:]:
                        out.lines.append(ln)
                    if len(lines) > 1 and cm:
                        out.lines[-1] += "".join("  // " + c for c in cm)
            stmt(out, e[2], ind)
            return
    lines = expr(e, ind + len(ret), ind)
    lines[0] = ret + lines[0]
    lines[-1] += ";"
    cm = out.take_comments(e) if isinstance(e, List) else []
    out.emit(ind, lines[0], cm if len(lines) == 1 else ())
    out.lines.extend(lines[1:])
    if len(lines) > 1 and cm:
        out.lines[-1] += "".join("  // " + c for c in cm)


def toplevel(out, e):
    if (isinstance(e, List) and len(e) >= 4 and e[0] == "defn"
            and isinstance(e[2], List)):
        params = ", ".join(name(p) for p in e[2])
        body = e[3]
        hints = e[4:]
        if isinstance(body, (Sym, Quote)) or (isinstance(body, List) and
                                              len(flat(body)[0]) < 30 and
                                              body and body[0] not in ("if", "let")):
            # one-liner: a constant or a short expression
            cm = out.take_comments(e)
            out.emit(0, "%s(%s) { return %s; }" % (fname(e[1]), params, flat(body)[0]), cm)
        else:
            out.emit(0, "%s(%s) {" % (fname(e[1]), params))
            stmt(out, body, 4)
            out.emit(0, "}")
        for h in hints:
            out.emit(0, "// " + hint_text(h))
        return
    stmt(out, e, 0, ret="")


def hint_text(h):
    """((lessp (count n))) says count(n) decreases on every recursive call:
    Nqthm's termination argument, not part of the function."""
    if isinstance(h, List) and len(h) == 1:
        h = h[0]
    if isinstance(h, List) and len(h) == 2 and h[0] == "lessp":
        return "Nqthm hint: %s decreases, so it terminates" % flat(h[1])[0]
    return "Nqthm hint: " + flat(h)[0]


def to_c(src):
    forms, comments = read_all(src)
    out = Out(comments)
    for i, e in enumerate(forms):
        if i and isinstance(e, List) and isinstance(forms[i - 1], List) and \
                e.line0 > forms[i - 1].line1 + 1:
            out.lines.append("")
        elif i and isinstance(e, List) and len(e) > 1 and e[0] == "defn" and \
                len(flat(e)[0]) > 40:
            out.lines.append("")
        toplevel(out, e)
    return "\n".join(out.lines)


# ---------------------------------------------------------------------------
# The hook
# ---------------------------------------------------------------------------

FENCE = re.compile(r"^```lisp[ \t]*\n(.*?)\n```[ \t]*$", re.S | re.M)


def on_page_markdown(markdown, page, **kwargs):
    if FENCE.search(markdown):
        # Two code columns need the width the right-hand table of contents
        # would take; the left navigation stays.
        hide = page.meta.setdefault("hide", [])
        if "toc" not in hide:
            hide.append("toc")

    def repl(m):
        src = m.group(1)
        try:
            c = to_c(src)
        except (ValueError, IndexError):
            return m.group(0)
        return ('<div class="lisp-c" markdown>\n<div markdown>\n\n'
                '<p class="lisp-c-label">Nqthm, as written</p>\n\n'
                "```lisp\n%s\n```\n\n</div>\n<div markdown>\n\n"
                '<p class="lisp-c-label">C-like reading (generated)</p>\n\n'
                "```c\n%s\n```\n\n</div>\n</div>" % (src, c))
    return FENCE.sub(repl, markdown)
