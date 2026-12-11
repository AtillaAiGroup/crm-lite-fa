"""Built-in Persian RTL web UI (stdlib ``http.server`` only)."""
from __future__ import annotations

import html
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .fa import fa_digits, format_toman, parse_number
from .store import STAGES, CrmStore

CSS = """
*{box-sizing:border-box}body{margin:0;font-family:Tahoma,'Segoe UI',sans-serif;background:#fff8f1;color:#2b2118}
header{background:linear-gradient(135deg,#ff7a00,#ff9e2c);color:#fff;padding:28px 20px}
header h1{margin:0;font-size:28px}header p{margin:6px 0 0;opacity:.92}
main{max-width:1080px;margin:0 auto;padding:20px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin-bottom:20px}
.card{background:#fff;border:1px solid #ffe3c2;border-top:4px solid #ff7a00;border-radius:14px;padding:16px;box-shadow:0 2px 10px #0000000d}
.card b{font-size:24px;display:block;color:#e65100}.card span{color:#7a6a5c;font-size:13px}
section{background:#fff;border:1px solid #ffe3c2;border-radius:14px;padding:18px;margin-bottom:18px}
h2{margin:0 0 14px;font-size:19px;color:#e65100}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:9px 8px;border-bottom:1px solid #f3e7da;text-align:right;vertical-align:top}
th{color:#7a6a5c}.badge{background:#fff1e0;color:#e65100;border-radius:20px;padding:2px 10px;font-size:12px;white-space:nowrap}
.overdue{color:#c62828;font-weight:bold}form.inline{display:flex;gap:8px;flex-wrap:wrap}
input,select,textarea{padding:9px 11px;border:1px solid #f0d9bf;border-radius:9px;font-family:inherit;background:#fffdfa}
button{background:#ff7a00;color:#fff;border:0;border-radius:9px;padding:9px 18px;cursor:pointer;font-family:inherit}
button:hover{background:#e65100}.muted{color:#8a7a6b;font-size:13px}.note{font-size:13px;color:#5d4c3d}
.pipeline{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.stage{background:#fff8f1;border:1px dashed #ffb26b;border-radius:12px;padding:12px;text-align:center}
.stage b{display:block;font-size:22px;color:#e65100}footer{text-align:center;color:#8a7a6b;padding:18px;font-size:13px}
footer a{color:#e65100}
"""


def _e(value: object) -> str:
    return html.escape(str(value), quote=True)


def render_dashboard(store: CrmStore, search: str = "", stage: str = "") -> str:
    stats = store.stats()
    customers = store.list_customers(search=search, stage=stage)
    overdue = store.overdue_followups()
    upcoming = store.list_followups()
    notes = {c.id: store.list_notes(c.id)[:2] for c in customers}
    by_stage: dict[str, int] = stats["by_stage"]  # type: ignore[assignment]
    stage_options = "".join(
        f'<option value="{_e(s)}"{" selected" if s == stage else ""}>{_e(s)}</option>' for s in STAGES)
    customer_options = "".join(
        f'<option value="{c.id}">{_e(c.name)}</option>' for c in store.list_customers())
    rows = "".join(
        f"<tr><td><b>{_e(c.name)}</b><br><span class=muted>{_e(c.company)}</span></td>"
        f"<td dir=ltr>{_e(fa_digits(c.phone))}</td><td><span class=badge>{_e(c.stage)}</span></td>"
        f"<td>{_e(format_toman(c.value_toman))}</td>"
        f"<td class=note>{'<br>'.join(_e(n.body) for n in notes[c.id]) or '—'}</td></tr>"
        for c in customers) or '<tr><td colspan=5 class=muted>مشتری‌ای یافت نشد.</td></tr>'
    fu_rows = "".join(
        f"<tr><td>{_e(f.customer_name)}</td><td>{_e(f.title)}</td>"
        f"<td class={'overdue' if f.is_overdue() else ''}>{_e(fa_digits(f.due_date))}"
        f"{' (عقب‌افتاده)' if f.is_overdue() else ''}</td>"
        f"<td><form method=post action=/followups/{f.id}/done><button>انجام شد ✓</button></form></td></tr>"
        for f in upcoming) or '<tr><td colspan=4 class=muted>پیگیری بازی وجود ندارد.</td></tr>'
    return f"""<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CRM سبک کسب‌وکار | AtillAI</title><style>{CSS}</style></head><body>
<header><h1>🤝 CRM سبک کسب‌وکار</h1><p>مشتری، مرحله فروش و پیگیری‌ها — ساده، فارسی و بدون وابستگی</p></header>
<main>
<div class="cards">
<div class="card"><b>{fa_digits(stats['total_customers'])}</b><span>کل مشتری‌ها</span></div>
<div class="card"><b>{_e(format_toman(int(stats['pipeline_value_toman'])))}</b><span>ارزش معاملات باز</span></div>
<div class="card"><b>{_e(format_toman(int(stats['won_value_toman'])))}</b><span>معاملات برنده</span></div>
<div class="card"><b>{fa_digits(stats['overdue'])}</b><span>پیگیری عقب‌افتاده</span></div>
<div class="card"><b>{fa_digits(stats['due_today'])}</b><span>پیگیری امروز</span></div>
</div>
<section><h2>قیف فروش</h2><div class="pipeline">
{''.join(f'<div class="stage"><b>{fa_digits(by_stage[s])}</b>{_e(s)}</div>' for s in STAGES)}
</div></section>
<section><h2>مشتری‌ها</h2>
<form class="inline" method="get" action="/">
<input name="q" value="{_e(search)}" placeholder="جست‌وجو: نام، شرکت، تلفن…">
<select name="stage"><option value="">همه مراحل</option>{stage_options}</select>
<button>جست‌وجو</button></form><br>
<table><tr><th>نام / شرکت</th><th>تلفن</th><th>مرحله</th><th>ارزش معامله</th><th>یادداشت‌ها</th></tr>{rows}</table>
</section>
<section><h2>افزودن مشتری</h2>
<form class="inline" method="post" action="/customers">
<input name="name" required placeholder="نام مشتری *"><input name="company" placeholder="شرکت">
<input name="phone" placeholder="تلفن"><input name="email" placeholder="ایمیل">
<select name="stage">{''.join(f'<option>{_e(s)}</option>' for s in STAGES)}</select>
<input name="value_toman" placeholder="ارزش معامله (تومان)"><button>افزودن مشتری</button></form>
</section>
<section><h2>پیگیری‌ها {f'<span class="overdue">({fa_digits(len(overdue))} عقب‌افتاده)</span>' if overdue else ''}</h2>
<table><tr><th>مشتری</th><th>عنوان</th><th>سررسید</th><th></th></tr>{fu_rows}</table><br>
<form class="inline" method="post" action="/followups">
<select name="customer_id">{customer_options}</select>
<input name="title" required placeholder="عنوان پیگیری">
<input name="due_date" type="date" required value="{date.today().isoformat()}">
<button>افزودن پیگیری</button></form>
</section>
<section><h2>افزودن یادداشت</h2>
<form class="inline" method="post" action="/notes">
<select name="customer_id">{customer_options}</select>
<input name="body" required placeholder="متن یادداشت…" size="50"><button>ثبت یادداشت</button></form>
</section>
</main><footer>ساخته‌شده با ❤️ توسط <a href="https://atillai.ir">AtillAI</a> — نسخه حرفه‌ای و سازمانی در atillai.ir</footer>
</body></html>"""


def make_handler(store: CrmStore) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:  # keep console quiet
            pass

        def _send(self, body: str, status: int = 200) -> None:
            data = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            if parsed.path != "/":
                self._send("<h1>404</h1>", 404); return
            qs = parse_qs(parsed.query)
            self._send(render_dashboard(store, qs.get("q", [""])[0], qs.get("stage", [""])[0]))

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length") or 0)
            form = {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode("utf-8")).items()}
            try:
                if self.path == "/customers":
                    store.add_customer(form.get("name", ""), form.get("phone", ""),
                                       form.get("email", ""), form.get("company", ""),
                                       form.get("stage", "سرنخ"),
                                       parse_number(form["value_toman"]) if form.get("value_toman") else 0)
                elif self.path == "/followups":
                    store.add_followup(int(form["customer_id"]), form.get("title", ""), form["due_date"])
                elif self.path == "/notes":
                    store.add_note(int(form["customer_id"]), form.get("body", ""))
                elif self.path.startswith("/followups/") and self.path.endswith("/done"):
                    store.complete_followup(int(self.path.split("/")[2]))
                else:
                    self._send("<h1>404</h1>", 404); return
            except (ValueError, KeyError) as exc:
                self._send(f"<p dir=rtl>خطا: {_e(exc)}</p><a href='/'>بازگشت</a>", 400); return
            self.send_response(303); self.send_header("Location", "/"); self.end_headers()

    return Handler


def make_server(store: CrmStore, host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(store))


def serve(store: CrmStore, host: str = "127.0.0.1", port: int = 8000) -> None:
    server = make_server(store, host, port)
    print(f"CRM سبک در http://{host}:{server.server_address[1]} در حال اجراست (Ctrl+C برای توقف)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
