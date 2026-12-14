# AtillAI CRM Lite — CRM سبک کسب‌وکار

![محیط اپ](docs/screenshot.png)

![Demo pipeline by stage](docs/assets/results.svg)

![Architecture](docs/assets/architecture.svg)

*Charts are computed from the built-in demo seed (`atillai-crm demo`), not real
customer data. Regenerate with `python3 scripts/make_visuals.py`.*

**A Persian-first, zero-dependency mini CRM for small businesses: customers, a
five-stage sales pipeline, per-customer notes, and dated follow-up reminders
with an overdue list — CLI and a built-in RTL web UI, all in one SQLite file.**

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Dependencies: none](https://img.shields.io/badge/dependencies-none-orange)](#)
[![AtillAI](https://img.shields.io/badge/by-AtillAI-orange)](https://atillai.ir)

Most CRMs are heavy, English-first, and subscription-priced. A small shop or
freelancer in Iran mainly needs to answer three questions every morning: *who
are my customers, where is each deal, and who do I need to call today?*
CRM Lite answers exactly those — in Persian, right-to-left, with Persian
digits and Toman amounts, and with no runtime dependencies at all (Python
standard library only).

## Features

- **Customers** — name, company, phone, email, deal value in Toman
- **Pipeline stages** — سرنخ → در حال مذاکره → پیشنهاد → برنده / از دست رفته,
  with a visual funnel and open-pipeline / won totals on the dashboard
- **Follow-up reminders** — due dates per customer, an overdue list
  (پیگیری‌های عقب‌افتاده), due-today count, one-click "done"
- **Notes per customer** — timestamped, shown next to each customer
- **Search** — by name, company, phone or email, plus a stage filter
- **Two interfaces** — `atillai-crm` CLI and a white/orange Persian RTL web UI
  served by the standard library (`http.server`); no JavaScript framework
- **SQLite storage** — one portable `.db` file you own; back it up by copying it
- **Persian numbers everywhere** — amounts like `۸۵٬۰۰۰٬۰۰۰ تومان`, and the CLI
  accepts Persian digits on input (`--value ۵۰۰۰۰۰`)

## Quickstart

```bash
pip install git+https://github.com/AtillaAiGroup/crm-lite-fa.git

atillai-crm demo                 # seed 4 sample customers into ./crm-lite.db
atillai-crm serve                # web UI at http://127.0.0.1:8000
```

Or from a clone: `pip install .` in this directory. Python 3.10+.

```bash
atillai-crm add-customer "سارا محمدی" --company "فروشگاه آفتاب" --value 15000000
atillai-crm list --search آفتاب
atillai-crm stage 1 "در حال مذاکره"
atillai-crm note 1 "نسخه آزمایشی خواست"
atillai-crm followup 1 "ارسال نسخه آزمایشی" 2026-12-15
atillai-crm followups --overdue
atillai-crm stats
```

Use `--db path/to/file.db` (before the subcommand) to keep several databases.
Docker: `docker build -t crm-lite . && docker run -p 8000:8000 -v crm-data:/data crm-lite`.

## Python API

```python
from atillai_crm_lite import CrmStore

store = CrmStore("crm-lite.db")
c = store.add_customer("رضا کریمی", company="پارس‌تک", stage="در حال مذاکره",
                       value_toman=85_000_000)
store.add_note(c.id, "جلسه اول برگزار شد")
store.add_followup(c.id, "ارسال پیشنهاد", "2026-12-20")
print(store.overdue_followups(), store.stats())
```

## Honest limits

- Single-user, single-file by design: no accounts, no multi-user permissions,
  no sync. Dates are stored as Gregorian ISO dates and displayed with Persian
  digits (full Jalali display is on the roadmap).
- The web UI is a local tool — it has no authentication, so don't expose it
  directly to the internet; put it behind a reverse proxy with auth if you must.

## Roadmap

- [ ] Jalali date display and date picker in the web UI
- [ ] CSV import/export of customers
- [ ] Tags and custom fields per customer
- [ ] Daily overdue digest (email/Telegram) via a cron-friendly command

## Production version & enterprise support

This open-source app is complete and usable as-is — it is not a crippled demo.
What [AtillAI](https://atillai.ir) offers commercially is the layer around it
for teams that need to ship to production: multi-user CRM with roles and audit
logs, hosted deployment with backups, integrations (SMS, payment gateways,
accounting), Persian AI assistants for follow-up drafting and lead scoring,
and custom workflows for your sales process. Engagements start with a
technical assessment of your workflow, not a sales call:
**[atillai.ir](https://atillai.ir)**.

## License

MIT — see [LICENSE](LICENSE). Built and maintained by
[AtillAI](https://atillai.ir), Tabriz, Iran.

---

## خلاصه فارسی

«CRM سبک کسب‌وکار» یک سامانه مدیریت ارتباط با مشتری ساده و فارسی‌محور برای
کسب‌وکارهای کوچک و فریلنسرهاست: ثبت مشتری و شرکت، قیف فروش پنج‌مرحله‌ای
(سرنخ، در حال مذاکره، پیشنهاد، برنده، از دست رفته)، یادداشت برای هر مشتری،
یادآوری پیگیری با تاریخ سررسید و فهرست پیگیری‌های عقب‌افتاده، جست‌وجو و
آمار داشبورد. رابط وب فارسی راست‌چین با تم سفید و نارنجی و رابط خط فرمان
هر دو روی یک فایل SQLite کار می‌کنند و برنامه هیچ وابستگی خارجی ندارد
(فقط کتابخانه استاندارد پایتون). شروع سریع:

```bash
pip install git+https://github.com/AtillaAiGroup/crm-lite-fa.git
atillai-crm demo && atillai-crm serve   # http://127.0.0.1:8000
```

نسخه حرفه‌ای و سازمانی (چندکاربره، میزبانی‌شده، با یکپارچه‌سازی پیامک و
پرداخت و دستیار هوش مصنوعی فارسی) از طریق [atillai.ir](https://atillai.ir)
ارائه می‌شود.
