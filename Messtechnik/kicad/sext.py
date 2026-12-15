"""Kleiner S-Expression-Parser fuer KiCad-Dateien (kicad_sym / kicad_sch)."""

import re

TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', re.S)


def parse(text):
    stack = [[]]
    for tok in TOKEN.findall(text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            node = stack.pop()
            stack[-1].append(node)
        elif tok.startswith('"'):
            stack[-1].append(tok[1:-1].replace('\\"', '"').replace("\\\\", "\\"))
        else:
            stack[-1].append(tok)
    return stack[0][0]


def find(node, key, depth=None):
    """Alle Kinderknoten mit Erstsymbol key."""
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == key]


def first(node, key, default=None):
    for c in node[1:]:
        if isinstance(c, list) and c and c[0] == key:
            return c
    return default


def value(node, key, index=1, default=None):
    c = first(node, key)
    if c is None or len(c) <= index:
        return default
    return c[index]


def symbols(path):
    """Alle Symbole einer .kicad_sym / lib_symbols-Sektion als {name: knoten}."""
    root = parse(open(path, encoding="utf-8").read())
    lib = first(root, "lib_symbols") or root
    out = {}
    for sym in find(lib, "symbol"):
        out[sym[1]] = sym
    return out


def pins(sym):
    """Pinliste eines Symbols: [(nummer, name, x, y, winkel, laenge, typ), ...]"""
    out = []
    for unit in find(sym, "symbol"):          # Untereinheiten wie R_0_1
        for pin in find(unit, "pin"):
            at = first(pin, "at")
            length = float(value(pin, "length", 1, 0))
            number = value(pin, "number", 1, "?")
            name = value(pin, "name", 1, "?")
            out.append((number, name, float(at[1]), float(at[2]),
                        float(at[3]), length, pin[1]))
    return out


def graphics(sym):
    """Grafikobjekte (rectangle/polyline/circle/arc) aller Untereinheiten."""
    out = []
    for unit in find(sym, "symbol"):
        for kind in ("rectangle", "polyline", "circle", "arc"):
            for g in find(unit, kind):
                out.append((kind, g))
    return out
