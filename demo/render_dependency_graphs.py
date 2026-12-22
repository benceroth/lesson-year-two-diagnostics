"""Render deterministic before/after dependency diagrams from the committed sample report.

    python demo/make_sample_report.py && python demo/render_dependency_graphs.py

Only Python's standard library is used; no network or external renderer is needed.
"""

import json
import math
import textwrap
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORT = ROOT / "sample-report"
POSITIONS = {
    "src/billing": (120, 210),
    "src/identity": (350, 65),
    "src/reporting": (350, 210),
    "src/notifications": (350, 350),
    "src/shared": (580, 210),
}
LABELS = {
    "src/billing": "Billing",
    "src/identity": "Identity",
    "src/reporting": "Reporting",
    "src/notifications": "Notifications",
    "src/shared": "Shared",
}


def _boundary(x, y, toward_x, toward_y):
    dx, dy = toward_x - x, toward_y - y
    scale = min(64 / abs(dx) if dx else math.inf, 22 / abs(dy) if dy else math.inf)
    return x + dx * scale, y + dy * scale


def _svg(title, edges, path, legend):
    nodes = sorted({node for edge in edges for node in edge[:2]})
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="450" viewBox="0 0 760 450" role="img">',
        '<title>' + escape(title) + '</title>',
        '<defs><marker id="arrow" markerWidth="9" markerHeight="7" refX="8" refY="3.5" orient="auto">',
        '<polygon points="0 0, 9 3.5, 0 7" fill="context-stroke"/></marker></defs>',
        '<rect width="100%" height="100%" fill="#fbfcfe"/>',
        '<text x="28" y="34" font-family="Arial,sans-serif" font-size="20" font-weight="bold" fill="#172b4d">'
        + title + '</text>',
    ]
    for src, dst, label, kind in edges:
        x1, y1 = POSITIONS[src]
        x2, y2 = POSITIONS[dst]
        color = "#c0392b" if kind == "cycle" else ("#2874a6" if kind == "event" else "#596780")
        dash = ' stroke-dasharray="7 6"' if kind == "event" else ""
        length = math.hypot(x2 - x1, y2 - y1)
        nx, ny = -(y2 - y1) / length, (x2 - x1) / length
        reverse_exists = any(e[0] == dst and e[1] == src for e in edges)
        bend = 28 if reverse_exists else (-110 if abs(x2 - x1) > 350 else 0)
        cx, cy = (x1 + x2) / 2 + nx * bend, (y1 + y2) / 2 + ny * bend
        sx, sy = _boundary(x1, y1, cx, cy)
        ex, ey = _boundary(x2, y2, cx, cy)
        lines.append(f'<path d="M{sx:.1f},{sy:.1f} Q{cx:.1f},{cy:.1f} {ex:.1f},{ey:.1f}" '
                     f'fill="none" stroke="{color}" stroke-width="2.4"{dash} marker-end="url(#arrow)"/>')
        side = 1 if bend > 0 else -1
        midx = .25 * sx + .5 * cx + .25 * ex + nx * side * 13
        midy = .25 * sy + .5 * cy + .25 * ey + ny * side * 13
        labels = textwrap.wrap(label, width=18)
        label_width = max(map(len, labels)) * 6 + 10
        first_y = midy - (len(labels) - 1) * 7
        lines.append(f'<rect x="{midx - label_width / 2:.1f}" y="{first_y - 11:.1f}" width="{label_width}" height="{len(labels) * 14 + 2}" fill="#fbfcfe"/>')
        for n, label_line in enumerate(labels):
            lines.append(f'<text x="{midx:.1f}" y="{first_y + n * 14:.1f}" text-anchor="middle" font-family="Arial,sans-serif" '
                         f'font-size="11" fill="{color}">{escape(label_line)}</text>')
    for node in nodes:
        x, y = POSITIONS[node]
        fill = "#fdecea" if node == "src/billing" else "#eaf2f8"
        lines.append(f'<rect x="{x - 64}" y="{y - 22}" width="128" height="44" rx="10" fill="{fill}" '
                     'stroke="#344563" stroke-width="1.5"/>')
        lines.append(f'<text x="{x}" y="{y + 5}" text-anchor="middle" font-family="Arial,sans-serif" '
                     f'font-size="14" fill="#172b4d">{LABELS[node]}</text>')
    lines += [
        '<text x="28" y="425" font-family="Arial,sans-serif" font-size="11" fill="#596780">'
        + escape(legend) + '</text>',
        '</svg>',
        '',
    ]
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main():
    report = json.loads((REPORT / "findings.json").read_text(encoding="utf-8"))
    before = []
    for edge in report["dependencies"]["edges"]:
        kind = "cycle" if edge["mutual"] else "sync"
        before.append((edge["src"], edge["dst"], f"{edge['weight']} import(s)", kind))
    after = [
        ("src/billing", "src/identity", "authorize", "sync"),
        ("src/billing", "src/notifications", "notify", "sync"),
        ("src/billing", "src/reporting", "invoice-completed event", "event"),
    ]
    _svg("Before: measured sample imports", before, REPORT / "dependencies-before.svg",
         "Arrows = measured imports, not runtime calls; red = mutual imports")
    _svg("After: proposed async Reporting boundary", after, REPORT / "dependencies-after.svg",
         "Proposal: solid = synchronous call; dashed = asynchronous event")
    print(f"Wrote dependency diagrams to {REPORT}")


if __name__ == "__main__":
    main()
