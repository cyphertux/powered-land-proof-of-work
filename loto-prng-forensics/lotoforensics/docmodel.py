"""Mini modèle de document : une même liste de blocs rendue en Markdown et en HTML autonome.

Blocs : ("h1"|"h2"|"h3", texte), ("p", texte), ("ul", [textes]), ("ol", [textes]),
("table", DataFrame, légende), ("fig", nom de fichier, légende), ("box", titre, [textes]),
("code", texte). Mise en forme en ligne : **gras**, `code`, [lien](url).
"""
from __future__ import annotations

import base64
import html
import re
from pathlib import Path

import pandas as pd

CSS = """
:root { color-scheme: light; --ink:#191919; --ink2:#666666; --rule:#e7e7e7; --accent:#257de0; --bg:#ffffff;
        --box:#f6f9fd; }
* { box-sizing: border-box; }
body { margin:0; background:#f9f9f9; color:var(--ink); font: 16px/1.55 -apple-system, "Segoe UI", Roboto,
       "Helvetica Neue", Arial, sans-serif; }
main { max-width: 980px; margin: 0 auto; background: var(--bg); padding: 48px 56px 80px; }
h1 { font-size: 30px; line-height: 1.2; margin: 0 0 8px; }
h2 { font-size: 23px; margin: 44px 0 10px; padding-top: 12px; border-top: 1px solid var(--rule); }
h3 { font-size: 18px; margin: 28px 0 8px; }
p, li { max-width: 78ch; }
.meta { color: var(--ink2); font-size: 14px; margin-bottom: 24px; }
table { border-collapse: collapse; margin: 12px 0 6px; font-size: 13.5px; width: 100%; }
th, td { border-bottom: 1px solid var(--rule); padding: 5px 8px; text-align: left; vertical-align: top; }
th { color: var(--ink2); font-weight: 600; border-bottom: 1px solid #c2c2c2; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.tablewrap { overflow-x: auto; }
caption, .caption { caption-side: bottom; text-align: left; color: var(--ink2); font-size: 13px; padding-top: 6px; }
figure { margin: 22px 0; }
figure img { width: 100%; height: auto; border: 1px solid var(--rule); }
figcaption { color: var(--ink2); font-size: 13px; margin-top: 6px; }
.box { background: var(--box); border-left: 4px solid var(--accent); padding: 14px 20px; margin: 18px 0; }
.box h4 { margin: 0 0 6px; font-size: 16px; }
code { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.9em;
       background: #f3f3f3; padding: 1px 4px; border-radius: 3px; overflow-wrap: anywhere; }
pre { background: #f6f6f6; padding: 12px 14px; overflow-x: auto; font-size: 13px; border-radius: 4px; }
pre code { background: none; padding: 0; }
a { color: #1b64be; }
nav.toc { font-size: 14px; columns: 2; margin: 10px 0 24px; }
nav.toc ol { list-style: none; padding-left: 0; margin: 0; }
nav.toc li { margin: 2px 0; }
nav.toc a { text-decoration: none; }
@media (max-width: 700px) { main { padding: 24px 18px; } nav.toc { columns: 1; } }
"""


_FR_SPACES = ((" %", "\u202f%"), (" ;", "\u202f;"), (" ?", "\u202f?"), (" !", "\u202f!"), (" :", "\u00a0:"),
              ("« ", "«\u00a0"), (" »", "\u00a0»"))


def fr_spaces(s: str) -> str:
    """Espaces insécables de la typographie française, hors segments de code entre accents graves."""
    parts = s.split("`")
    for i in range(0, len(parts), 2):
        for a, b in _FR_SPACES:
            parts[i] = parts[i].replace(a, b)
    return "`".join(parts)


def _inline_md(s: str) -> str:
    return fr_spaces(s)


def _inline_html(s: str) -> str:
    s = html.escape(fr_spaces(s), quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', s)
    return s


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _slug(text: str) -> str:
    t = re.sub(r"[^\w\s-]", "", text.lower())
    return re.sub(r"\s+", "-", t).strip("-")[:60]


def _md_table(df: pd.DataFrame, caption: str | None) -> str:
    cols = [_inline_md(str(c)) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |",
           "|" + "|".join("---:" if all(_is_num(v) for v in df[c] if pd.notna(v)) and len(df) else "---"
                          for c in df.columns) + "|"]
    for row in df.itertuples(index=False):
        out.append("| " + " | ".join("" if (isinstance(v, float) and pd.isna(v))
                                     else _inline_md(str(v)).replace("|", "\\|") for v in row) + " |")
    if caption:
        out.append("")
        out.append(f"*{_inline_md(caption)}*")
    return "\n".join(out)


NUM_RE = r"[−+\-<>≤≥~≈ ]?[\d\u202f\u00a0 ,.]+(·10[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+)?(\u202f?%)?( \(.*\))?"


def _html_table(df: pd.DataFrame, caption: str | None) -> str:
    numcol = [all(_is_num(v) or (isinstance(v, str) and re.fullmatch(NUM_RE, v.strip() or "x"))
                  for v in df[c] if not (isinstance(v, float) and pd.isna(v))) for c in df.columns]
    h = ['<div class="tablewrap"><table>']
    if caption:
        h.append(f"<caption>{_inline_html(caption)}</caption>")
    h.append("<thead><tr>" + "".join(f'<th class="{"num" if n else ""}">{_inline_html(str(c))}</th>'
                                     for c, n in zip(df.columns, numcol)) + "</tr></thead><tbody>")
    for row in df.itertuples(index=False):
        h.append("<tr>" + "".join(
            f'<td class="{"num" if n else ""}">'
            f'{"" if (isinstance(v, float) and pd.isna(v)) else _inline_html(str(v))}</td>'
            for v, n in zip(row, numcol)) + "</tr>")
    h.append("</tbody></table></div>")
    return "\n".join(h)


def to_markdown(blocks: list, fig_prefix: str = "figures/") -> str:
    out = []
    for b in blocks:
        kind = b[0]
        if kind in ("h1", "h2", "h3"):
            out.append({"h1": "# ", "h2": "## ", "h3": "### "}[kind] + _inline_md(b[1]))
        elif kind == "p":
            out.append(_inline_md(b[1]))
        elif kind == "meta":
            out.append(f"*{_inline_md(b[1])}*")
        elif kind == "ul":
            out.append("\n".join(f"- {_inline_md(x)}" for x in b[1]))
        elif kind == "ol":
            out.append("\n".join(f"{i}. {_inline_md(x)}" for i, x in enumerate(b[1], 1)))
        elif kind == "table":
            out.append(_md_table(b[1], b[2] if len(b) > 2 else None))
        elif kind == "fig":
            out.append(f"![{b[2]}]({fig_prefix}{b[1]})\n\n*{_inline_md(b[2])}*")
        elif kind == "box":
            lines = [f"> **{_inline_md(b[1])}**", ">"] + [f"> - {_inline_md(x)}" for x in b[2]]
            out.append("\n".join(lines))
        elif kind == "code":
            out.append("```bash\n" + b[1] + "\n```")
        elif kind == "toc":
            pass
    return "\n\n".join(out) + "\n"


def to_html(blocks: list, title: str, figures_dir: Path, embed_figures: bool = True,
            fig_prefix: str = "figures/", head_extra: str = "") -> str:
    """HTML autonome (figures en data: URI) ou page web dont les figures sont des fichiers voisins."""
    body = []
    heads = [(b[1], _slug(b[1])) for b in blocks if b[0] == "h2"]
    for b in blocks:
        kind = b[0]
        if kind == "h1":
            body.append(f"<h1>{_inline_html(b[1])}</h1>")
        elif kind == "h2":
            body.append(f'<h2 id="{_slug(b[1])}">{_inline_html(b[1])}</h2>')
        elif kind == "h3":
            body.append(f"<h3>{_inline_html(b[1])}</h3>")
        elif kind == "p":
            body.append(f"<p>{_inline_html(b[1])}</p>")
        elif kind == "meta":
            body.append(f'<p class="meta">{_inline_html(b[1])}</p>')
        elif kind in ("ul", "ol"):
            body.append(f"<{kind}>" + "".join(f"<li>{_inline_html(x)}</li>" for x in b[1]) + f"</{kind}>")
        elif kind == "table":
            body.append(_html_table(b[1], b[2] if len(b) > 2 else None))
        elif kind == "fig":
            p = figures_dir / b[1]
            if p.exists():
                if embed_figures:
                    src = "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()
                else:
                    src = html.escape(fig_prefix + b[1])
                body.append(f'<figure><img alt="{html.escape(b[2])}" src="{src}" loading="lazy">'
                            f"<figcaption>{_inline_html(b[2])}</figcaption></figure>")
        elif kind == "box":
            body.append(f'<div class="box"><h4>{_inline_html(b[1])}</h4><ul>'
                        + "".join(f"<li>{_inline_html(x)}</li>" for x in b[2]) + "</ul></div>")
        elif kind == "code":
            body.append(f"<pre><code>{html.escape(b[1])}</code></pre>")
        elif kind == "toc":
            body.append('<nav class="toc"><ol>' + "".join(f'<li><a href="#{s}">{_inline_html(t)}</a></li>'
                                                          for t, s in heads) + "</ol></nav>")
    return (f'<!DOCTYPE html>\n<html lang="fr"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{html.escape(title)}</title>{head_extra}<style>{CSS}</style></head>"
            f"<body><main>\n" + "\n".join(body) + "\n</main></body></html>\n")
