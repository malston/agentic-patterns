"""Draw the expense_approval README diagram in a light and a dark version.

Use it when a stage, a route or a policy number shown in the diagram changes,
instead of editing the SVGs by hand. Green is plain code, amber is a model
call, red is anything that goes to a person, dashed is outside the system. Both
versions share one layout; only the colours differ. The README tags them
#gh-light-mode-only and #gh-dark-mode-only, so GitHub shows the one matching
the viewer's theme.

    uv run python scripts/draw_expense_approval.py          # writes into the case folder
    uv run python scripts/draw_expense_approval.py OUT_DIR  # writes both somewhere else

The numbers in the boxes come from the case's policy.toml, so rerun this after
changing the policy.
"""

import argparse
import tomllib
from html import escape
from pathlib import Path

W, H = 960, 1250
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
# One layout, two palettes. Each kind is (fill, border, dash).
THEMES = {
    "light": {
        "page": "#FFFFFF",
        "rule": "#D8DCE0",
        "rule_soft": "#E3E6E9",
        "ink": "#1F2328",
        "muted": "#5B636B",
        "edge": "#3A3F44",
        "fail": "#A83A3A",
        "code": ("#E4F1EC", "#2F7A66", ""),
        "model": ("#FCEEDB", "#B5752A", ""),
        "person": ("#F8E3E3", "#A83A3A", ""),
        "outside": ("#FFFFFF", "#6B7177", "4 3"),
    },
    "dark": {
        "page": "#0D1117",
        "rule": "#30363D",
        "rule_soft": "#21262D",
        "ink": "#E6EDF3",
        "muted": "#9198A1",
        "edge": "#9198A1",
        "fail": "#F47067",
        "code": ("#11261F", "#3FB68B", ""),
        "model": ("#2B200F", "#D29922", ""),
        "person": ("#2D1517", "#F47067", ""),
        "outside": ("#0D1117", "#6E7681", "4 3"),
    },
}

ROOT = Path(__file__).parents[1]
CASE_DIR = ROOT / "src" / "agentic_patterns" / "cases" / "expense_approval"
with (CASE_DIR / "policy.toml").open("rb") as f:
    POLICY = tomllib.load(f)
REVIEW_OVER = f"${POLICY['review_over']:g}"
RECEIPT_OVER = f"${POLICY['receipt_required_over']:g}"
TIMEOUT = f"{POLICY['review_timeout_hours']} h"
AUTONOMY = POLICY["autonomy"]
LIMITS = " · ".join(f"{k} ${v:g}" for k, v in POLICY["limits"].items())
SECTIONS = ", ".join(POLICY["sections"])

out = []


def use(theme):
    """Point the drawing helpers at one theme's colours."""
    global PAGE, RULE, RULE_SOFT, INK, MUTED, EDGE, FAIL, STYLE
    t = THEMES[theme]
    PAGE, RULE, RULE_SOFT = t["page"], t["rule"], t["rule_soft"]
    INK, MUTED, EDGE, FAIL = t["ink"], t["muted"], t["edge"], t["fail"]
    STYLE = {kind: t[kind] for kind in ("code", "model", "person", "outside")}


def marker(name, color):
    return (
        f'<marker id="{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
    )


def add(s):
    out.append(s)


def text(x, y, s, size=12, weight=400, fill=None, anchor="middle", font=SANS):
    fill = fill or INK
    add(
        f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>'
    )


def box(x, y, w, h, kind, title, lines=(), align="middle", title_size=13.5):
    fill, stroke, dash = STYLE[kind]
    d = f' stroke-dasharray="{dash}"' if dash else ""
    add(
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{stroke}" stroke-width="1.3"{d}/>'
    )
    tx = x + w / 2 if align == "middle" else x + 16
    total = 17 + 15 * len(lines)
    top = y + (h - total) / 2 + 13
    text(tx, top, title, size=title_size, weight=600, anchor=align)
    for i, line in enumerate(lines):
        text(tx, top + 19 + 15 * i, line, size=11.5, fill=MUTED, anchor=align)


def path(points, color=None, dash="", arrow=True):
    color = color or EDGE
    d = " ".join(("M" if i == 0 else "L") + f"{x},{y}" for i, (x, y) in enumerate(points))
    marker = ' marker-end="url(#fail)"' if color == FAIL and arrow else (' marker-end="url(#arrow)"' if arrow else "")
    dd = f' stroke-dasharray="{dash}"' if dash else ""
    add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.3"{dd}{marker}/>')


def label(x, y, s, color=None, anchor="start"):
    text(x, y, s, size=11, fill=color or MUTED, anchor=anchor, font=MONO)


def draw(theme):
    """The whole diagram as SVG text in one theme."""
    use(theme)
    out.clear()
    add(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-label="Expense approval: hard rules in code, one model judgement, code decides the route">'
    )
    add("<defs>" + marker("arrow", EDGE) + marker("fail", FAIL) + "</defs>")
    add(f'<rect x="0" y="0" width="{W}" height="{H}" rx="10" fill="{PAGE}"/>')

    # Legend
    lx, ly = 48, 32
    for kind, name in (
        ("code", "Plain code"),
        ("model", "Model call"),
        ("person", "Goes to a person"),
        ("outside", "Outside the system"),
    ):
        fill, stroke, dash = STYLE[kind]
        d = f' stroke-dasharray="{dash}"' if dash else ""
        add(
            f'<rect x="{lx}" y="{ly - 11}" width="18" height="13" rx="3" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.3"{d}/>'
        )
        text(lx + 26, ly, name, size=13, anchor="start")
        lx += 34 + len(name) * 7.2
    add(
        f'<line x1="{lx}" y1="{ly - 4}" x2="{lx + 22}" y2="{ly - 4}" '
        f'stroke="{FAIL}" stroke-width="2" stroke-dasharray="5 3"/>'
    )
    text(lx + 30, ly, "Failure path", size=13, anchor="start")

    # Diagram card
    add(f'<rect x="28" y="62" width="{W - 56}" height="850" rx="10" fill="{PAGE}" stroke="{RULE}"/>')

    L, R = 110, 580
    C = (L + R) // 2
    RL, RR = 650, 905
    BH = 64
    y_in, y_rules, y_judge, y_route, y_out, y_end = 90, 200, 310, 440, 570, 740

    box(L, y_in, R - L, BH, "outside", "Expense request", ["amount · vendor · category · memo · receipt text"])
    path([(C, y_in + BH), (C, y_rules)])
    label(C + 10, y_in + BH + 27, "Expense")
    box(
        L,
        y_rules,
        R - L,
        BH,
        "code",
        "hard_rules",
        [f"vendor blocklist · category limit · receipt over {RECEIPT_OVER}"],
    )
    path([(C, y_rules + BH), (C, y_judge)])
    label(C + 10, y_rules + BH + 27, "RuleChecked, no hard reject")
    box(L, y_judge, R - L, BH, "model", "judge", ["approve · reject · unsure, one policy section, exact quotes"])
    path([(C, y_judge + BH), (C, y_route)])
    label(C + 10, y_judge + BH + 37, "Judged")
    box(
        L,
        y_route,
        R - L,
        BH,
        "code",
        "route",
        ["quotes in memo or receipt · section exists · then the autonomy setting"],
    )

    # Hard reject skips the model
    sx = L - 30
    path([(L, y_rules + 32), (sx, y_rules + 32), (sx, y_route + 32), (L, y_route + 32)])
    for i, word in enumerate(("hard", "reject:", "no model", "call")):
        label(sx - 6, y_judge + 12 + 15 * i, word, anchor="end")

    # Outcomes
    ow, gap = 108, 16
    xs = [L + i * (ow + gap) for i in range(4)]
    split = y_route + BH + 28
    path([(C, y_route + BH), (C, split)], arrow=False)
    path([(xs[0] + ow / 2, split), (xs[3] + ow / 2, split)], arrow=False)
    for x in xs:
        path([(x + ow / 2, split), (x + ow / 2, y_out)])
    OH = 104
    box(xs[0], y_out, ow, OH, "code", "reject", ["a hard rule, or", "the model's reject", "with a section"])
    box(xs[1], y_out, ow, OH, "code", "approve", ["auto mode only", f"at or under {REVIEW_OVER}"])
    box(xs[2], y_out, ow, OH, "person", "approve_suggested", ["suggest mode:", "a person confirms"], title_size=11)
    box(
        xs[3],
        y_out,
        ow,
        OH,
        "person",
        "escalated",
        ["unsure · bad quote", "unknown section", f"over {REVIEW_OVER} (auto)", "model refused"],
    )

    # Ends
    cw = xs[1] + ow - xs[0]
    for x in xs[:2]:
        path([(x + ow / 2, y_out + OH), (x + ow / 2, y_end)])
    box(xs[0], y_end, cw, BH, "code", "completed", ["DecisionSet, no person"])
    for x in xs[2:]:
        path([(x + ow / 2, y_out + OH), (x + ow / 2, y_end)])
    box(xs[2], y_end, cw, BH, "person", "Temporal review wait", ["reviewed, or timed out", f"after {TIMEOUT}"])
    box(RL, y_end, RR - RL, BH, "outside", "Reviewer", ["review <id> approve | reject"])
    path([(RL, y_end + 32), (xs[3] + ow, y_end + 32)])
    label((xs[3] + ow + RL) / 2, y_end + 25, "signal", anchor="middle")

    # Policy
    py = y_route - 32
    box(
        RL,
        py,
        RR - RL,
        128,
        "outside",
        "Customer policy (policy.toml)",
        [f"autonomy {AUTONOMY} · review over {REVIEW_OVER}", LIMITS, f"sections {SECTIONS}", "vendor blocklist"],
        align="start",
    )
    px = RL - 20
    path([(RL, py + 20), (px, py + 20), (px, y_rules + 32), (R, y_rules + 32)])
    label(R + 8, y_rules + 24, "limits")
    path([(RL, y_route + 52), (R, y_route + 52)])
    label(R + 8, y_route + 44, "rules")

    # Model call failures
    fy = y_judge - 102
    path([(R, y_judge + 32), (RL + 50, y_judge + 32), (RL + 50, fy + 84)], color=FAIL, dash="5 3")
    label(RL + 58, y_judge + 14, "API error · refusal", color=FAIL)
    box(
        RL,
        fy,
        RR - RL,
        84,
        "outside",
        "Model call fails",
        ["retryable: Temporal retries", "otherwise the run fails", "refusal: escalates"],
        align="start",
    )

    # Footer
    for i, line in enumerate(
        [
            "The judge is the only model call, and it only runs when no hard rule fired. Code checks every quote",
            "and the cited section, then the customer's autonomy setting decides whether an approval lands or",
            f"waits for a person. Policy today: autonomy {AUTONOMY}, so every approval waits for a review on Temporal.",
        ]
    ):
        text(L - 60, y_end + BH + 48 + 21 * i, line, size=13.5, fill=MUTED, anchor="start")

    # Who decides what
    ty = 960
    text(48, ty, "Who decides what", size=20, weight=700, anchor="start")
    rows = [
        ("Hard rules", [("code", "code")], "Dollar limits and blocklists are not the model's call (P13)."),
        ("Judge the expense", [("model", "model")], "Memos are free text. It answers a category, not a number (P25)."),
        (
            "Check the judgement",
            [("code", "code")],
            "Each quote must be in the memo or receipt; the section must exist.",
        ),
        ("Apply autonomy", [("code", "code")], "The customer's setting decides if an approval lands (P6)."),
        (
            "Confirm or settle",
            [("person", "person")],
            "Approvals in suggest mode and every escalation wait on Temporal (P29).",
        ),
    ]
    top, rh = ty + 22, 40
    add(
        f'<rect x="28" y="{top}" width="{W - 56}" height="{rh * (len(rows) + 1)}" '
        f'rx="10" fill="{PAGE}" stroke="{RULE}"/>'
    )
    for i, head in enumerate(("Step", "Done by", "Why")):
        text((44, 210, 300)[i], top + 26, head, size=14, weight=600, anchor="start")
    for r, (step, by, why) in enumerate(rows):
        y = top + rh * (r + 1)
        add(f'<line x1="28" y1="{y}" x2="{W - 28}" y2="{y}" stroke="{RULE_SOFT}"/>')
        text(44, y + 26, step, size=14, anchor="start")
        for word, kind in by:
            text(210, y + 26, word, size=13, fill=STYLE[kind][1], anchor="start", font=MONO)
        text(300, y + 26, why, size=13.5, fill=INK, anchor="start")

    add("</svg>")
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "out_dir",
        nargs="?",
        type=Path,
        default=CASE_DIR,
        help="folder to write pipeline.svg and pipeline-dark.svg into (default: the case folder)",
    )
    out_dir = parser.parse_args().out_dir
    for theme, name in (("light", "pipeline.svg"), ("dark", "pipeline-dark.svg")):
        target = out_dir / name
        target.write_text(draw(theme))
        print(f"wrote {target}")


if __name__ == "__main__":
    main()
