"""Small Markdown to HTML converter for the two methodology documents (headings, paragraphs, lists, tables, code)."""

from __future__ import annotations

import html
import re


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9äöüß]+", "-", re.sub(r"[`*]", "", s).lower()).strip("-")


def inline(s: str, link) -> str:
    codes: list[str] = []

    def keep(m):
        codes.append(f"<code>{html.escape(m[1])}</code>")
        return f"\0{len(codes) - 1}\0"

    s = html.escape(re.sub(r"`([^`]+)`", keep, s), quote=False)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{html.escape(link(m[2]))}">{m[1]}</a>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?!\w)", r"<em>\1</em>", s)
    return re.sub(r"\0(\d+)\0", lambda m: codes[int(m[1])], s)


def convert(text: str, link=lambda u: u) -> tuple[str, list[tuple[str, str]]]:
    """Returns the HTML without the document title and the list of (id, heading) of all second-level headings."""
    out, toc, lines, i = [], [], text.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
        elif ln.startswith("```"):
            j = next(k for k in range(i + 1, len(lines)) if lines[k].startswith("```"))
            out.append("<pre><code>" + html.escape("\n".join(lines[i + 1:j])) + "</code></pre>")
            i = j + 1
        elif m := re.match(r"(#{1,4}) (.+)", ln):
            n, t = len(m[1]), inline(m[2], link)
            if n > 1:
                out.append(f'<h{n} id="{slug(m[2])}">{t}</h{n}>')
            if n == 2:
                toc.append((slug(m[2]), re.sub(r"<[^>]+>", "", t)))
            i += 1
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in re.split(r"(?<!\\)\|", lines[i].strip().strip("|"))])
                i += 1
            right = [c.endswith(":") for c in rows[1]]
            cell = lambda tag, r: "".join(f'<{tag}{" class=r" if right[k] else ""}>{inline(c, link)}</{tag}>' for k, c in enumerate(r))
            head = f"<thead><tr>{cell('th', rows[0])}</tr></thead>" if any(rows[0]) else ""
            out.append(f'<div class="scroll"><table class="t md">{head}<tbody>' + "".join(f"<tr>{cell('td', r)}</tr>" for r in rows[2:]) + "</tbody></table></div>")
        elif re.match(r"(-|\d+\.) ", ln):
            tag, items = ("ul" if ln.startswith("-") else "ol"), []
            while i < len(lines) and lines[i].strip():
                if m := re.match(r"(?:-|\d+\.) (.+)", lines[i]): items.append(m[1])
                else: items[-1] += " " + lines[i].strip()
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x, link)}</li>" for x in items) + f"</{tag}>")
        else:
            p = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#{1,4} |\||```|(-|\d+\.) )", lines[i]):
                p.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(p), link)}</p>")
    return "\n".join(out), toc
