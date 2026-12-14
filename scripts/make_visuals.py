#!/usr/bin/env python3
"""Regenerate docs/assets/{results,architecture}.svg (stdlib only).

The results chart is computed live from the package's own demo seed
(``CrmStore.seed_demo``) in an in-memory database at a fixed reference
date, so every number shown is exactly what ``atillai-crm demo`` creates.
Run:  python3 scripts/make_visuals.py
"""
from __future__ import annotations

import sys
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from atillai_crm_lite.store import STAGES, CrmStore  # noqa: E402

REF = date(2026, 12, 14)  # fixed so overdue/due-today counts are reproducible
OUT = ROOT / "docs" / "assets"
FONT = "'Segoe UI', Tahoma, 'Noto Sans Arabic', sans-serif"
STAGE_EN = {"سرنخ": "Lead", "در حال مذاکره": "Negotiating", "پیشنهاد": "Proposal",
            "برنده": "Won", "از دست رفته": "Lost"}
COLORS = ["#2dd4bf", "#38bdf8", "#818cf8", "#f59e0b", "#64748b"]


def results_svg() -> str:
    store = CrmStore(":memory:")
    store.seed_demo(REF)
    stats = store.stats(REF)
    customers = store.list_customers()
    value = {s: sum(c.value_toman for c in customers if c.stage == s) for s in STAGES}
    count = stats["by_stage"]
    vmax = max(value.values()) or 1
    followups = sorted(store.list_followups(today=REF), key=lambda f: f.due_date)

    rows = []
    for i, stage in enumerate(STAGES):
        y = 168 + i * 62
        w = max(6.0, 400 * value[stage] / vmax)
        x = 540 - w / 2  # funnel centred on x=540, width ∝ deal value
        rows.append(
            f'<text x="300" y="{y + 30}" text-anchor="end" font-size="21" '
            f'font-weight="600" fill="#e2e8f0">{escape(stage)}</text>'
            f'<text x="300" y="{y + 52}" text-anchor="end" font-size="14" '
            f'fill="#94a3b8">{STAGE_EN[stage]}</text>'
            f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="46" rx="10" '
            f'fill="{COLORS[i]}" opacity="0.92"/>'
            f'<text x="755" y="{y + 30}" font-size="19" fill="#e2e8f0">'
            f'{value[stage] / 1e6:g}M تومان · n={count[stage]}'
            f'</text>'
        )

    # follow-up timeline: offset in days from the reference date
    offs = [(date.fromisoformat(f.due_date) - REF).days for f in followups]
    lo, hi = min(offs + [0]) - 1, max(offs + [0]) + 1
    tx = lambda d: 330 + (d - lo) / (hi - lo) * 560  # noqa: E731
    dots = "".join(
        f'<circle cx="{tx(o):.0f}" cy="598" r="9" fill="'
        f'{"#f87171" if o < 0 else "#f59e0b" if o == 0 else "#2dd4bf"}"/>'
        f'<text x="{tx(o):.0f}" y="630" text-anchor="middle" font-size="14" '
        f'fill="#cbd5e1">{o:+d}d</text>'
        for o in offs
    )
    kpis = [
        ("Open pipeline", f"{stats['pipeline_value_toman'] / 1e6:g}M تومان"),
        ("Won", f"{stats['won_value_toman'] / 1e6:g}M تومان"),
        ("Overdue follow-ups", str(stats["overdue"])),
        ("Due today", str(stats["due_today"])),
    ]
    kpi_svg = "".join(
        f'<text x="1052" y="{196 + i * 78}" text-anchor="middle" font-size="15" '
        f'fill="#94a3b8">{label}</text>'
        f'<text x="1052" y="{230 + i * 78}" text-anchor="middle" font-size="27" '
        f'font-weight="700" fill="#f8fafc">{val}</text>'
        for i, (label, val) in enumerate(kpis)
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="675" viewBox="0 0 1200 675" font-family="{FONT}">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#0b1f2a"/><stop offset="1" stop-color="#12303d"/></linearGradient></defs>
<rect width="1200" height="675" fill="url(#bg)"/>
<text x="56" y="66" font-size="34" font-weight="700" fill="#f8fafc">Sales pipeline by stage</text>
<text x="56" y="100" font-size="17" fill="#94a3b8">Demo seed data — CrmStore.seed_demo() · {stats['total_customers']} sample customers · reference date {REF.isoformat()} · bar width ∝ deal value</text>
{''.join(rows)}
<rect x="960" y="150" width="184" height="330" rx="16" fill="#ffffff" opacity="0.06"/>
{kpi_svg}
<text x="56" y="568" font-size="18" font-weight="600" fill="#e2e8f0">Follow-ups</text>
<text x="56" y="594" font-size="14" fill="#94a3b8">days from reference date</text>
<line x1="{tx(lo):.0f}" y1="598" x2="{tx(hi):.0f}" y2="598" stroke="#475569" stroke-width="3" stroke-linecap="round"/>
<line x1="{tx(0):.0f}" y1="578" x2="{tx(0):.0f}" y2="618" stroke="#f59e0b" stroke-width="2" stroke-dasharray="4 4"/>
{dots}
<text x="1144" y="650" text-anchor="end" font-size="13" fill="#64748b">scripts/make_visuals.py</text>
</svg>
'''


def _box(x, y, w, h, title, sub, fill, stroke="#2dd4bf"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.5"/>'
            f'<text x="{x + w / 2}" y="{y + 36}" text-anchor="middle" font-size="20" '
            f'font-weight="700" fill="#f8fafc">{title}</text>'
            f'<text x="{x + w / 2}" y="{y + 62}" text-anchor="middle" font-size="14" '
            f'fill="#a5b4c4">{sub}</text>')


def architecture_svg() -> str:
    arrow = ('<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
             'markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" '
             'fill="#2dd4bf"/></marker></defs>')
    lines = "".join(
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#2dd4bf" stroke-width="2.5" marker-end="url(#a)"/>'
        for x1, y1, x2, y2 in [(318, 215, 408, 300), (318, 395, 408, 340),
                               (712, 320, 812, 320)]
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="675" viewBox="0 0 1200 675" font-family="{FONT}">
{arrow}
<rect width="1200" height="675" fill="#0b1f2a"/>
<text x="56" y="66" font-size="34" font-weight="700" fill="#f8fafc">Architecture</text>
<text x="56" y="100" font-size="17" fill="#94a3b8">Zero runtime dependencies — Python standard library only, one SQLite file</text>
{_box(64, 168, 254, 92, "CLI · cli.py", "atillai-crm (argparse)", "#12303d")}
{_box(64, 350, 254, 92, "Web UI · web.py", "http.server · Persian RTL", "#12303d", "#f59e0b")}
{_box(412, 262, 300, 116, "CrmStore · store.py", "customers · pipeline stages · notes · follow-ups", "#0f3a3a")}
{_box(816, 262, 300, 116, "SQLite database", "crm-lite.db — one portable file", "#1e293b", "#818cf8")}
{_box(412, 516, 300, 84, "fa.py", "Persian digits · Toman formatting/parsing", "#12303d", "#38bdf8")}
{lines}
<line x1="560" y1="378" x2="560" y2="512" stroke="#38bdf8" stroke-width="2" stroke-dasharray="6 5"/>
<text x="560" y="500" text-anchor="middle" font-size="14" fill="#94a3b8">Persian formatting helper — used by CLI + web UI</text>
<text x="1144" y="650" text-anchor="end" font-size="13" fill="#64748b">atillai_crm_lite</text>
</svg>
'''


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.svg").write_text(results_svg(), encoding="utf-8")
    (OUT / "architecture.svg").write_text(architecture_svg(), encoding="utf-8")
    print("wrote", OUT / "results.svg", "and", OUT / "architecture.svg")
