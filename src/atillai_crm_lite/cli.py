"""Command-line interface: ``atillai-crm``."""
from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from .fa import fa_digits, format_toman, parse_number
from .store import STAGES, CrmStore
from .web import serve


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="atillai-crm", description="CRM سبک کسب‌وکار (AtillAI)")
    p.add_argument("--db", default="crm-lite.db", help="مسیر فایل SQLite (پیش‌فرض: crm-lite.db)")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("add-customer", help="افزودن مشتری")
    a.add_argument("name"); a.add_argument("--phone", default=""); a.add_argument("--email", default="")
    a.add_argument("--company", default=""); a.add_argument("--stage", default="سرنخ", choices=STAGES)
    a.add_argument("--value", default="0", help="ارزش معامله به تومان")

    ls = sub.add_parser("list", help="فهرست مشتری‌ها")
    ls.add_argument("--search", default=""); ls.add_argument("--stage", default="", choices=("", *STAGES))

    st = sub.add_parser("stage", help="تغییر مرحله فروش مشتری")
    st.add_argument("customer_id", type=int); st.add_argument("stage", choices=STAGES)

    n = sub.add_parser("note", help="افزودن یادداشت برای مشتری")
    n.add_argument("customer_id", type=int); n.add_argument("body")
    ns = sub.add_parser("notes", help="یادداشت‌های یک مشتری"); ns.add_argument("customer_id", type=int)

    f = sub.add_parser("followup", help="افزودن پیگیری با تاریخ سررسید (YYYY-MM-DD)")
    f.add_argument("customer_id", type=int); f.add_argument("title"); f.add_argument("due_date")
    fl = sub.add_parser("followups", help="فهرست پیگیری‌ها")
    fl.add_argument("--overdue", action="store_true", help="فقط عقب‌افتاده‌ها")
    d = sub.add_parser("done", help="انجام‌شده علامت‌زدن پیگیری"); d.add_argument("followup_id", type=int)

    sub.add_parser("stats", help="آمار داشبورد")
    sub.add_parser("demo", help="پر کردن پایگاه داده خالی با داده نمونه")
    sv = sub.add_parser("serve", help="اجرای رابط وب فارسی")
    sv.add_argument("--host", default="127.0.0.1"); sv.add_argument("--port", type=int, default=8000)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    store = CrmStore(args.db)
    try:
        if args.command == "add-customer":
            c = store.add_customer(args.name, args.phone, args.email, args.company,
                                   args.stage, parse_number(args.value))
            print(f"مشتری #{fa_digits(c.id)} افزوده شد: {c.name} ({c.stage})")
        elif args.command == "list":
            for c in store.list_customers(args.search, args.stage):
                print(f"#{fa_digits(c.id)}\t{c.name}\t{c.company}\t{c.stage}\t{format_toman(c.value_toman)}")
        elif args.command == "stage":
            c = store.update_stage(args.customer_id, args.stage)
            print(f"{c.name} → {c.stage}")
        elif args.command == "note":
            store.add_note(args.customer_id, args.body); print("یادداشت ثبت شد ✓")
        elif args.command == "notes":
            for note in store.list_notes(args.customer_id):
                print(f"{fa_digits(note.created_at)}\t{note.body}")
        elif args.command == "followup":
            fu = store.add_followup(args.customer_id, args.title, args.due_date)
            print(f"پیگیری #{fa_digits(fu.id)} برای {fu.customer_name} تا {fa_digits(fu.due_date)} ثبت شد")
        elif args.command == "followups":
            for fu in store.list_followups(overdue_only=args.overdue):
                mark = " ⚠️ عقب‌افتاده" if fu.is_overdue() else ""
                print(f"#{fa_digits(fu.id)}\t{fa_digits(fu.due_date)}\t{fu.customer_name}\t{fu.title}{mark}")
        elif args.command == "done":
            fu = store.complete_followup(args.followup_id)
            print(f"پیگیری «{fu.title}» انجام شد ✓")
        elif args.command == "stats":
            s = store.stats()
            print(f"مشتری‌ها: {fa_digits(s['total_customers'])} | معاملات باز: "
                  f"{format_toman(int(s['pipeline_value_toman']))} | برنده: "
                  f"{format_toman(int(s['won_value_toman']))} | عقب‌افتاده: {fa_digits(s['overdue'])}")
            by_stage: dict[str, int] = s["by_stage"]  # type: ignore[assignment]
            print("  ".join(f"{stage}: {fa_digits(by_stage[stage])}" for stage in STAGES))
        elif args.command == "demo":
            added = store.seed_demo()
            print(f"{fa_digits(added)} مشتری نمونه افزوده شد." if added
                  else "پایگاه داده خالی نیست؛ داده نمونه افزوده نشد.")
        elif args.command == "serve":
            serve(store, args.host, args.port)
    except (ValueError, KeyError) as exc:
        print(f"خطا: {exc}", file=sys.stderr)
        return 1
    finally:
        store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
