"""Build the okfignore test vectors and check the git-compatible ones against git.

Usage: python -I -X utf8 okfignore_vectors.py <out.json>
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

INC, IGN, OUT = "included", "ignored", "outside"


def case(id_, note, text, path, expect, *, is_dir=False, blocks=None, git=True):
    c = {"id": id_, "note": note, "text": text}
    if blocks is not None:
        c["blocks"] = blocks
    c |= {"path": path, "is_dir": is_dir, "expect": expect, "git_compatible": git}
    return c


CASES = [
    case("comment-skipped", "A line starting with # is a comment.", "# Templates/\n", "Templates/a.md", INC),
    case("blank-lines", "Blank lines are skipped.", "\n\nDrafts/\n\n", "Drafts/a.md", IGN),
    case("escaped-hash", "\\# at the start is a literal #.", "\\#draft.md\n", "#draft.md", IGN),
    case("name-any-depth", "No slash except at the end: matches a folder of that name at any depth.", "Templates/\n", "Projects/Templates/a.md", IGN),
    case("name-at-root", "The same pattern matches at the root.", "Templates/\n", "Templates/a.md", IGN),
    case("dir-only-skips-file", "A trailing / matches folders only, not a file of that name.", "Templates/\n", "Templates", INC),
    case("dir-only-matches-dir", "A trailing / matches the folder itself.", "Templates/\n", "Templates", IGN, is_dir=True),
    case("leading-slash-anchors", "A leading / anchors to the vault root.", "/Templates/\n", "Projects/Templates/a.md", INC),
    case("leading-slash-root", "An anchored pattern matches at the root.", "/Templates/\n", "Templates/a.md", IGN),
    case("middle-slash-anchors", "A slash in the middle anchors too.", "Notes/Drafts\n", "Archive/Notes/Drafts/a.md", INC),
    case("middle-slash-root", "An anchored pattern with a middle slash matches from the root.", "Notes/Drafts\n", "Notes/Drafts/a.md", IGN),
    case("star-one-segment", "* matches within one segment.", "Notes/*.md\n", "Notes/a.md", IGN),
    case("star-no-slash", "* does not cross /.", "Notes/*.md\n", "Notes/Sub/a.md", INC),
    case("star-dots", "* matches dots in a name.", "*.md\n", "a.b.md", IGN),
    case("question-one-char", "? matches one character.", "Draft?.md\n", "Draft1.md", IGN),
    case("question-not-two", "? does not match two characters.", "Draft?.md\n", "Draft10.md", INC),
    case("question-no-slash", "? does not match /.", "Notes?a.md\n", "Notes/a.md", INC),
    case("leading-doublestar", "A leading **/ matches in any folder.", "**/Archive\n", "a/b/Archive/x.md", IGN),
    case("leading-doublestar-root", "A leading **/ also matches at the root.", "**/Archive\n", "Archive/x.md", IGN),
    case("trailing-doublestar", "A trailing /** matches everything inside.", "Archive/**\n", "Archive/x/y.md", IGN),
    case("trailing-doublestar-negation", "A trailing /** ignores the contents, not the folder, so ! can re-include a file.", "Archive/**\n!Archive/Keep.md\n", "Archive/Keep.md", INC),
    case("middle-doublestar-zero", "/**/ matches zero folders.", "a/**/b.md\n", "a/b.md", IGN),
    case("middle-doublestar-many", "/**/ matches several folders.", "a/**/b.md\n", "a/x/y/b.md", IGN),
    case("other-doublestar-is-star", "** elsewhere acts like *.", "foo**bar.md\n", "fooXbar.md", IGN),
    case("other-doublestar-no-slash", "** elsewhere does not cross /.", "foo**bar.md\n", "foo/xbar.md", INC),
    case("negation", "! re-includes a path an earlier rule ignored.", "*.md\n!Keep.md\n", "Keep.md", INC),
    case("negation-others", "Other paths stay ignored.", "*.md\n!Keep.md\n", "Other.md", IGN),
    case("negation-under-ignored-folder", "A file can't be re-included when its parent folder is ignored.", "Archive/\n!Archive/Keep.md\n", "Archive/Keep.md", IGN),
    case("negation-with-folder-contents", "Ignoring a folder's contents, not the folder, lets ! work.", "Archive/*\n!Archive/Keep.md\n", "Archive/Keep.md", INC),
    case("last-match-wins", "The last matching rule wins.", "!a.md\na.md\n", "a.md", IGN),
    case("escaped-bang", "\\! at the start is a literal !.", "\\!important.md\n", "!important.md", IGN),
    case("trailing-space-trimmed", "Unescaped trailing spaces are trimmed (spaces only, as in git; a trailing tab is kept).", "Drafts.md   \n", "Drafts.md", IGN),
    case("escaped-trailing-space", "An escaped trailing space is kept: any other backslashed character is itself.", "Drafts.md\\ \n", "Drafts.md ", IGN),
    case("crlf", "CRLF line endings are accepted.", "Drafts/\r\nTemplates/\r\n", "Templates/a.md", IGN),
    case("no-final-newline", "The last line needs no newline.", "Drafts/", "Drafts/a.md", IGN),
    case("case-sensitive", "Matching is case-sensitive on every OS.", "templates/\n", "Templates/a.md", INC),
    case("escaped-star", "\\* is a literal *.", "a\\*.md\n", "ab.md", INC),
    case("literal-brackets", "DIVERGES FROM GIT: [ and ] are literal; git would read a character class.", "[Archive]/\n", "[Archive]/a.md", IGN, git=False),
    case("literal-brackets-no-class", "DIVERGES FROM GIT: [Archive]/ does not match the one-letter folder A/.", "[Archive]/\n", "A/a.md", INC, git=False),
    case("escaped-brackets", "\\[ and \\] are literal too; this form also means the same in git.", "\\[Archive\\]/\n", "[Archive]/a.md", IGN),
    case("decoded-paths", "Patterns match decoded paths; %20 in a pattern is literal text.", "Some%20Note.md\n", "Some Note.md", INC),
    case("non-ascii", "Non-ASCII names match as written (NFC).", "Café/\n", "Café/a.md", IGN),
    case("nfd-path-nfc-pattern", "Paths are NFC-normalized: a decomposed (NFD) path matches a composed (NFC) pattern.", "Café/\n", "Café/a.md", IGN, git=False),
    case("nfc-path-nfd-pattern", "Patterns are NFC-normalized too: a composed path matches a decomposed pattern.", "Café/\n", "Café/a.md", IGN, git=False),
    case("dot-path-outside", "Dot-paths are outside the bundle (§3.2) whatever the rules say.", "", ".obsidian/app.json", OUT, git=False),
    case("dot-path-nested", "A dot-segment anywhere in the path puts it outside.", "", "Notes/.hidden/a.md", OUT, git=False),
    case("dot-path-no-negation", "! can't bring a dot-path back.", "!.obsidian/\n", ".obsidian/app.json", OUT, git=False),
    case("order-note-overrides-dotfile", "Config blocks come after the dot-file, so a later block rule wins.", "Drafts/\n", "Drafts/a.md", INC, blocks=["!Drafts/\n"], git=False),
    case("order-note-ignores", "A block rule can ignore what the dot-file doesn't mention.", "", "Drafts/a.md", IGN, blocks=["Drafts/\n"], git=False),
    case("order-blocks-in-sequence", "Blocks are read in path order, then block order; the last match wins.", "", "a.md", IGN, blocks=["!a.md\n", "a.md\n"], git=False),
]

ERRORS = [
    {"id": "lone-bang", "note": "A ! with nothing after it is reported and skipped.", "text": "Drafts/\n!\nTemplates/\n", "error_lines": [2]},
    {"id": "trailing-backslash", "note": "A line ending in an unescaped backslash is reported and skipped.", "text": "Drafts\\\nTemplates/\n", "error_lines": [1]},
    {"id": "only-slash", "note": "A line that is only / is reported and skipped.", "text": "/\nTemplates/\n", "error_lines": [1]},
    {"id": "good-lines-still-apply", "note": "Lines around a bad one still apply.", "text": "!\nTemplates/\n", "error_lines": [1], "path": "Templates/a.md", "is_dir": False, "expect": IGN},
]


def git_says(c: dict) -> str:
    """Ask git whether a path is ignored by the case's rules, in a throwaway repo."""
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "core.ignorecase", "false"], check=True)
        (repo / ".gitignore").write_bytes((c["text"] + "".join(c.get("blocks", []))).encode("utf-8"))
        target = repo / c["path"]
        if c["is_dir"]:
            target.mkdir(parents=True)
            code = subprocess.run(["git", "-C", str(repo), "check-ignore", "-q", c["path"] + "/"]).returncode
            return IGN if code == 0 else INC
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"")
        out = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--others", "--ignored", "--exclude-standard"],
                             capture_output=True, check=True).stdout.decode("utf-8")
        return IGN if c["path"] in out.split("\0") else INC


def main() -> int:
    out = Path(sys.argv[1])
    bad = 0
    for c in CASES:
        if not c["git_compatible"]:
            continue
        if c["path"].endswith(" ") and sys.platform == "win32":
            print(f"SKIP {c['id']}: Windows can't make a file name ending in a space")
            continue
        got = git_says(c)
        if got != c["expect"]:
            bad += 1
            print(f"MISMATCH {c['id']}: expect {c['expect']}, git says {got}")
    doc = {
        "format": "okfignore-test-vectors",
        "version": 1,
        "status": "approved",
        "semantics": {
            "text": "the root .okfignore file's raw text",
            "blocks": "the okfignore fenced blocks of the config notes, in reading order, after the dot-file",
            "path": "decoded, vault-relative POSIX path",
            "normalization": "paths and patterns are compared after Unicode NFC normalization; matching is case-sensitive on every OS",
            "error_lines": "1-based line numbers, within text, of the lines reported as invalid and skipped",
            "encoding": "non-ASCII characters are written as \\u escapes, so NFC and NFD forms stay distinguishable",
            "expect": "included | ignored (the path or a parent folder is ignored) | outside (a dot-path, never in the bundle)",
            "git_compatible": "true when git, with core.ignorecase=false, gives the same answer",
        },
        "cases": CASES,
        "errors": ERRORS,
    }
    out.write_text(json.dumps(doc, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
    print(f"{len(CASES)} cases, {len(ERRORS)} error cases, {bad} git mismatch(es)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
