"""Minimal KiCad S-expression reader/writer (no dependencies).

Atoms are ``str`` (bare symbols and numbers) or ``Q`` (quoted strings),
so a round trip keeps KiCad's quoting.  Lists are Python lists.
"""
from __future__ import annotations


class Q(str):
    """A quoted string atom."""


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def parse(text: str):
    toks = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c in "()":
            toks.append(c)
            i += 1
        elif c == '"':
            j = i + 1
            buf = []
            while text[j] != '"':
                if text[j] == "\\":
                    nxt = text[j + 1]
                    buf.append({"n": "\n", "t": "\t"}.get(nxt, nxt))
                    j += 2
                else:
                    buf.append(text[j])
                    j += 1
            toks.append(Q("".join(buf)))
            i = j + 1
        else:
            j = i
            while j < n and text[j] not in ' \t\r\n()"':
                j += 1
            toks.append(text[i:j])
            i = j
    stack = [[]]
    for t in toks:
        if t == "(" and not isinstance(t, Q):
            stack.append([])
        elif t == ")" and not isinstance(t, Q):
            top = stack.pop()
            stack[-1].append(top)
        else:
            stack[-1].append(t)
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError("unbalanced s-expression")
    return stack[0][0]


def dumps(node, indent: int = 0) -> str:
    """KiCad-like layout: nested lists on their own tab-indented lines."""
    if not isinstance(node, list):
        return f'"{_esc(node)}"' if isinstance(node, Q) else str(node)
    head = []
    rest = []
    for el in node:
        if isinstance(el, list) and not (el and el[0] == "xy"):
            rest.append(el)
        elif rest:
            rest.append(el)
        else:
            head.append(el)
    s = "(" + " ".join(dumps(h) for h in head)
    if rest:
        pad = "\t" * (indent + 1)
        for el in rest:
            s += "\n" + pad + dumps(el, indent + 1)
        s += "\n" + "\t" * indent + ")"
    else:
        s += ")"
    return s


def find(node, key):
    """First direct child list whose head is ``key``."""
    for el in node:
        if isinstance(el, list) and el and el[0] == key:
            return el
    return None


def find_all(node, key):
    return [el for el in node if isinstance(el, list) and el and el[0] == key]


def walk(node, key):
    """All nested lists (any depth) whose head is ``key``."""
    out = []
    stack = [node]
    while stack:
        cur = stack.pop()
        if isinstance(cur, list):
            if cur and cur[0] == key:
                out.append(cur)
            stack.extend(reversed(cur))
    return out


def prop(node, name):
    for p in find_all(node, "property"):
        if p[1] == name:
            return str(p[2])
    return None
