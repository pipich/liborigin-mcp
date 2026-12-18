# **************************************************************************** #
# Project: liborigin-mcp
# License: GNU GPL Version 3 (see LICENSE)
# Copyright (C) by the authors:
#     2026 Vitaliy Pipich <v.pipich@fz-juelich.de>
# Description: file headers (QtiSAS's): project, license, authors from git, description
# **************************************************************************** #
"""The header of every file of liborigin-mcp's own (not cpp/, upstream liborigin): python ci/headers.py [--fix]

The authors are the authors of the file's lines (git blame), each with the year of their first commit of it
(git log --follow), as QtiSAS's scripts/fileheader.py does; the description is the file's own. Without --fix, the
files whose header differs are listed with the header they need (exit 1); with --fix, the headers are written:
a file without one gets it, its description from the first line of its docstring (or comment).
Lines not committed yet count as the git user's.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "liborigin-mcp"
LICENSE = "GNU GPL Version 3 (see LICENSE)"
PATTERNS = ("*.py", "*.cpp", "*.h", "CMakeLists.txt")
SKIP = ("cpp/", "python/liborigin/docs/")
AUTHORS = {}  # git name → the name and e-mail for headers, e.g. {"vp": ("Vitaliy Pipich", "v.pipich@...")}
RULE = "*" * 78


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def files():
    names = git("ls-files", *PATTERNS).split()
    return [n for n in names if not n.startswith(SKIP)]


def me():
    return git("config", "user.name").strip(), git("config", "user.email").strip()


def authors(name):
    """[(year, author, email)] of the file's lines."""
    blame = git("blame", "-w", "--line-porcelain", "--", name)
    found = {}
    for author, mail in re.findall(r"^author (.*)\nauthor-mail <(.*)>", blame, re.M):
        if author == "Not Committed Yet":
            author, mail = me()
        found.setdefault(author, mail)
    years = {}
    for line in git("log", "--follow", "--format=%an\t%ad", "--date=format:%Y", "--", name).splitlines():
        author, year = line.split("\t")
        years[author] = min(year, years.get(author, year))
    this_year = git("log", "-1", "--format=%ad", "--date=format:%Y").strip()
    result = []
    for author, mail in found.items():
        shown, shown_mail = AUTHORS.get(author, (author, mail))
        result.append((years.get(author, this_year), shown, shown_mail))
    return sorted(result)


def style(name):
    return "c" if name.endswith((".cpp", ".h")) else "hash"


def render(name, description):
    lines = [f"Project: {PROJECT}", f"License: {LICENSE}", "Copyright (C) by the authors:"]
    lines += [f"    {year} {author} <{mail}>" for year, author, mail in authors(name)]
    lines.append(f"Description: {description}")
    if style(name) == "c":
        return "/" + RULE + "\n" + "\n".join(lines) + "\n " + RULE + "/\n"
    return "# " + RULE[:76] + " #\n" + "".join(f"# {line}\n" for line in lines) + "# " + RULE[:76] + " #\n"


def split(name, text):
    """(header or "", description or None, the rest)."""
    if style(name) == "c":
        match = re.match(r"/\*{78}\n(.*?)\n \*{78}/\n", text, re.S)
    else:
        match = re.match(r"# \*{76} #\n((?:# .*\n)*?)# \*{76} #\n", text)
    if not match:
        return "", None, text
    found = re.search(r"Description: (.*)", match.group(1))
    return match.group(0), found.group(1).strip() if found else None, text[match.end() :]


def first_line(name, text):
    """A description for a file without a header: its docstring's (or first comment's) first line."""
    found = re.match(r'\s*(?:"""|//|#)\s*(.+)', text)
    line = found.group(1) if found else Path(name).stem
    line = re.split(r"(?<=[a-z)])\. |:  ", line)[0].rstrip('."')
    return line[:90].rsplit(" ", 1)[0] + " ..." if len(line) > 90 else line


def main():
    fix = "--fix" in sys.argv[1:]
    wrong = 0
    for name in files():
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        header, description, rest = split(name, text)
        expected = render(name, description or first_line(name, rest))
        if header == expected:
            continue
        wrong += 1
        if fix:
            path.write_text(expected + rest, encoding="utf-8")
            print(f"headers: {name} written")
        else:
            print(f"headers: {name} needs:\n{expected}")
    if wrong and not fix:
        print(f"headers: {wrong} files; python ci/headers.py --fix writes them")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
