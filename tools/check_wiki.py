#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the wiki's pages before they are published.

1. Every relative link (Markdown or HTML) points to a file that exists, and
   an anchor on a Markdown page points to one of its headings.
2. Every link into another Open Heavy Machinery repository's files names a
   tag (``blob/v0.4.0/...``) or a full 40-character commit SHA, never a
   branch, so a page keeps describing the code it was written against.
3. No page carries private data: local paths, machine names, serial numbers.
4. Every page except an index (``README.md``) and the contributors' guide
   (``CONTRIBUTING.md``, a file of the repository, not a page) ends its
   teaching with a "Check yourself" section and names its sources.

Exit 0 if every check passes, 1 otherwise, with one line per problem.
Usage: tools/check_wiki.py [ROOT]   (ROOT defaults to the repository root)
"""
import pathlib
import re
import sys
import unicodedata

ORG = "Open-Heavy-Machinery"
# Repositories whose files a page may link to; each link must name a tag or a full SHA.
PINNED_REPOS = ("open-crank", "open-tick", "open-rig", "open-crane")
TAG = re.compile(r"^v\d+\.\d+(\.\d+)?(-[0-9A-Za-z.]+)?$")
# A full commit SHA is as fixed as a tag; a short one could become ambiguous.
SHA = re.compile(r"^[0-9a-f]{40}$")

PRIVATE = [
    (re.compile(r"/home/"), "a local home path"),
    (re.compile(r"/tmp/"), "a local temporary path"),
    (re.compile(r"david-(asus|computer)"), "a machine name"),
    (re.compile(r"ohm-workspace"), "the private workspace"),
    (re.compile(r"session-notes"), "the private session notes"),
    (re.compile(r"2074366B5143|b158aa7_github|usb-Openlight"), "a device serial number"),
]

MD_LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
MD_IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")
HTML_REF = re.compile(r"""(?:href|src)=["']([^"']+)["']""")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")


def slug(text):
    """GitHub's heading anchor: lower case, punctuation dropped, spaces to '-'."""
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = unicodedata.normalize("NFC", text).lower()
    out = []
    for ch in text:
        if ch.isalnum() or ch in "-_":
            out.append(ch)
        elif ch == " ":
            out.append("-")
    return "".join(out)


def strip_code(lines):
    """Yield (number, line) outside fenced code blocks, inline code removed."""
    in_fence = False
    for n, line in enumerate(lines, 1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            yield n, re.sub(r"`[^`]*`", "", line)


def anchors(path, cache):
    if path not in cache:
        seen = {}
        found = set()
        for _, line in strip_code(path.read_text(encoding="utf-8").splitlines()):
            m = HEADING.match(line)
            if not m:
                continue
            s = slug(m.group(2))
            k = seen.get(s, 0)
            seen[s] = k + 1
            found.add(s if k == 0 else f"{s}-{k}")
        for m in re.finditer(r'id="([^"]+)"', path.read_text(encoding="utf-8")):
            found.add(m.group(1))
        cache[path] = found
    return cache[path]


def check_link(page, root, target, cache):
    if target.startswith(("mailto:", "#")) and not target.startswith("#"):
        return None
    if target.startswith(("http://", "https://")):
        m = re.match(rf"https://github\.com/{ORG}/([^/]+)/(blob|tree|raw)/([^/]+)/", target)
        if m and m.group(1) in PINNED_REPOS and not (TAG.match(m.group(3)) or SHA.match(m.group(3))):
            return f"link into {m.group(1)} uses '{m.group(3)}', not a tag or a full SHA: {target}"
        return None
    if target.startswith("{{"):
        return None
    path_part, _, frag = target.partition("#")
    dest = page if not path_part else (page.parent / path_part).resolve()
    if path_part.endswith("/"):
        dest = dest / "README.md"
    if not dest.exists():
        return f"broken link: {target}"
    try:
        dest.relative_to(root)
    except ValueError:
        return f"link leaves the repository: {target}"
    if frag and dest.suffix == ".md" and frag not in anchors(dest, cache):
        return f"no heading '#{frag}' in {dest.relative_to(root)}"
    return None


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else
                        pathlib.Path(__file__).resolve().parent.parent).resolve()
    pages = sorted(p for p in root.rglob("*.md")
                   if not any(part.startswith(("_", ".")) for part in p.relative_to(root).parts))
    others = sorted(p for ext in ("*.html", "*.svg", "*.yml", "*.css")
                    for p in root.rglob(ext)
                    if ".git" not in p.parts and "_site" not in p.parts)
    problems = []
    cache = {}
    for page in pages:
        rel = page.relative_to(root)
        text = page.read_text(encoding="utf-8")
        lines = text.splitlines()
        for n, line in strip_code(lines):
            for rx in (MD_LINK, MD_IMAGE, HTML_REF):
                for m in rx.finditer(line):
                    err = check_link(page, root, m.group(1), cache)
                    if err:
                        problems.append(f"{rel}:{n}: {err}")
        for n, line in enumerate(lines, 1):
            for rx, what in PRIVATE:
                if rx.search(line):
                    problems.append(f"{rel}:{n}: {what}: {line.strip()[:80]}")
        if page.name not in ("README.md", "CONTRIBUTING.md"):
            if not re.search(r"^## Check yourself\s*$", text, re.M):
                problems.append(f"{rel}: no '## Check yourself' section")
            if not re.search(r"^\*\*Sources[.:]?\*\*", text, re.M):
                problems.append(f"{rel}: no '**Sources:**' line")
    for other in others:
        rel = other.relative_to(root)
        for n, line in enumerate(other.read_text(encoding="utf-8").splitlines(), 1):
            for rx, what in PRIVATE:
                if rx.search(line):
                    problems.append(f"{rel}:{n}: {what}")
    for p in problems:
        print(p)
    print(f"check_wiki: {len(pages)} pages, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
