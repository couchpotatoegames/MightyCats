#!/usr/bin/env python3
"""Grober Syntax-Check für den Inline-JavaScript-Teil von index.html.

Zählt Klammern und Backticks unter Berücksichtigung von Strings, Template-
Literalen, Regex-Literalen und Kommentaren. Ersetzt keinen echten Parser,
fängt aber die üblichen Strukturfehler ab (und läuft ohne Node).

Aufruf:  python3 tools/check-syntax.py
"""
import pathlib
import sys

root = pathlib.Path(__file__).resolve().parent.parent
src = (root / "index.html").read_text(encoding="utf-8")

start = src.index("<script>") + len("<script>")
end = src.index("</script>", start)
code = src[start:end]

stack = []          # offene Klammern: (Zeichen, Zeile)
modes = ["code"]    # code, single, double, template, tmplexpr, linecomment, blockcomment, regex, regexclass
prev = ""           # letztes signifikantes Zeichen (für Regex-Erkennung)
line = 1
i, n = 0, len(code)
pairs = {"(": ")", "[": "]", "{": "}"}


def fail(msg):
    print(f"FEHLER in Zeile {line}: {msg}")
    sys.exit(1)


while i < n:
    c = code[i]
    mode = modes[-1]

    if c == "\n":
        line += 1

    if mode == "code":
        if c == "/" and i + 1 < n and code[i + 1] == "/":
            modes.append("linecomment"); i += 2; continue
        if c == "/" and i + 1 < n and code[i + 1] == "*":
            modes.append("blockcomment"); i += 2; continue
        if c == "'":
            modes.append("single"); i += 1; continue
        if c == '"':
            modes.append("double"); i += 1; continue
        if c == "`":
            modes.append("template"); i += 1; continue
        if c == "/" and (prev == "" or prev in "(,=:[!&|?{};+-*%<>~^"):
            modes.append("regex"); i += 1; continue
        if c in "([{":
            stack.append((c, line)); prev = c; i += 1; continue
        if c in ")]}":
            if not stack:
                fail(f"schließende Klammer {c} ohne Gegenstück")
            opening, opened_at = stack.pop()
            if pairs[opening] != c:
                fail(f"erwartet {pairs[opening]}, bekomme {c} (geöffnet in Zeile {opened_at})")
            prev = c; i += 1; continue
        if not c.isspace():
            prev = c
        i += 1; continue

    if mode in ("single", "double"):
        quote = "'" if mode == "single" else '"'
        if c == "\\":
            i += 2; continue
        if c == quote:
            modes.pop(); prev = "x"
        i += 1; continue

    if mode == "template":
        if c == "\\":
            i += 2; continue
        if c == "`":
            modes.pop(); prev = "x"; i += 1; continue
        if c == "$" and i + 1 < n and code[i + 1] == "{":
            stack.append(("{", line)); modes.append("tmplexpr"); i += 2; continue
        i += 1; continue

    if mode == "tmplexpr":
        if c == "{":
            stack.append(("{", line)); i += 1; continue
        if c == "}":
            if not stack:
                fail("schließende } in Template-Ausdruck ohne Gegenstück")
            stack.pop(); modes.pop(); i += 1; continue
        if c == "`":
            modes.append("template"); i += 1; continue
        if c == "/" and i + 1 < n and code[i + 1] == "/":
            modes.append("linecomment"); i += 2; continue
        if c == "/" and i + 1 < n and code[i + 1] == "*":
            modes.append("blockcomment"); i += 2; continue
        if c in "'\"":
            modes.append("single" if c == "'" else "double"); i += 1; continue
        if c in "([":
            stack.append((c, line)); i += 1; continue
        if c in ")]":
            if not stack:
                fail("schließende Klammer ohne Gegenstück")
            opening, _ = stack.pop()
            if pairs[opening] != c:
                fail(f"erwartet {pairs[opening]}, bekomme {c}")
            i += 1; continue
        i += 1; continue

    if mode == "linecomment":
        if c == "\n":
            modes.pop()
        i += 1; continue

    if mode == "blockcomment":
        if c == "*" and i + 1 < n and code[i + 1] == "/":
            modes.pop(); modes.pop(); i += 2; continue
        i += 1; continue

    if mode == "regex":
        if c == "\\":
            i += 2; continue
        if c == "[":
            modes.append("regexclass"); i += 1; continue
        if c == "/":
            modes.pop(); prev = "x"; i += 1
            while i < n and code[i].isalpha():
                i += 1
            continue
        i += 1; continue

    if mode == "regexclass":
        if c == "\\":
            i += 2; continue
        if c == "]":
            modes.pop()
        i += 1; continue

if stack:
    print("FEHLER: offene Klammern:", ", ".join(f"{c} (Zeile {l})" for c, l in stack))
    sys.exit(1)
if any(m != "code" for m in modes):
    print("FEHLER: offener String/Kommentar:", modes)
    sys.exit(1)

print(f"OK – {line} Zeilen JavaScript, alle Klammern geschlossen.")
