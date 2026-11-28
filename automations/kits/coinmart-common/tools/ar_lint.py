# -*- coding: utf-8 -*-
"""COINMART — the Arabic gate (owner 2026-11-29: «به هیچ عنوان فارسی ... فقط و فقط زبان عربی»).
Fails (exit 1) on any Persian-only letter (پ چ ژ گ ک ی ۀ), any Persian digit (۰-۹) or any Arabic-Indic
digit (٠-٩: this page writes numbers with 0-9 only) in the given files or folders (.txt .md .json .html
.js .css .srt .vtt) and in --text strings. Run it on out/ and build/ (and your HTML) before delivery.
  PY -I COMMON/tools/ar_lint.py out build/words.json [--text "..."]"""
import os
import re
import sys

BAD = re.compile(r"[پچژگکیۀ۰-۹٠-٩]")
NAMES = {"پ": "Persian pe", "چ": "Persian che", "ژ": "Persian zhe", "گ": "Persian gaf", "ک": "Persian kaf (use ك)",
         "ی": "Persian yeh (use ي or ى)", "ۀ": "Persian heh-yeh"}
EXT = (".txt", ".md", ".json", ".html", ".htm", ".js", ".css", ".srt", ".vtt")


def scan(label: str, text: str, out: list[str]) -> None:
    for n, line in enumerate(text.splitlines(), 1):
        for m in BAD.finditer(line):
            c = m.group(0)
            why = NAMES.get(c, "Persian/Arabic-Indic digit (use 0-9)")
            out.append(f"{label}:{n}: «{c}» {why}: …{line[max(0, m.start() - 20):m.end() + 20]}…")


def main(argv: list[str]) -> int:
    out: list[str] = []
    args = list(argv)
    while args:
        a = args.pop(0)
        if a == "--text" and args:
            scan("text", args.pop(0), out)
        elif os.path.isdir(a):
            for root, _, files in os.walk(a):
                for f in sorted(files):
                    if f.lower().endswith(EXT):
                        p = os.path.join(root, f)
                        scan(p, open(p, encoding="utf-8", errors="replace").read(), out)
        elif os.path.isfile(a):
            scan(a, open(a, encoding="utf-8", errors="replace").read(), out)
    for line in out[:200]:
        print(line)
    print(f"ar_lint: {'FAIL ' + str(len(out)) if out else 'OK'}")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
