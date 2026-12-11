from datetime import date

import pytest

from atillai_crm_lite import CrmStore, fa_digits, format_toman, parse_number
from atillai_crm_lite.cli import main
from atillai_crm_lite.web import render_dashboard

TODAY = date(2026, 12, 11)


@pytest.fixture()
def store():
    s = CrmStore(":memory:")
    yield s
    s.close()


def test_add_and_get_customer(store):
    c = store.add_customer("سارا محمدی", phone="0912", company="آفتاب", value_toman=1000)
    assert c.stage == "سرنخ" and store.get_customer(c.id).name == "سارا محمدی"


def test_add_customer_validation(store):
    with pytest.raises(ValueError):
        store.add_customer("  ")
    with pytest.raises(ValueError):
        store.add_customer("x", stage="نامعتبر")
    with pytest.raises(ValueError):
        store.add_customer("x", value_toman=-1)


def test_search_and_stage_filter(store):
    store.add_customer("سارا محمدی", company="فروشگاه آفتاب")
    store.add_customer("رضا کریمی", company="پارس‌تک", stage="پیشنهاد")
    assert [c.name for c in store.list_customers(search="آفتاب")] == ["سارا محمدی"]
    assert [c.name for c in store.list_customers(stage="پیشنهاد")] == ["رضا کریمی"]
    assert store.list_customers(search="ناموجود") == []


def test_update_stage_and_missing_customer(store):
    c = store.add_customer("رضا")
    assert store.update_stage(c.id, "برنده").stage == "برنده"
    with pytest.raises(KeyError):
        store.update_stage(999, "برنده")
    with pytest.raises(ValueError):
        store.update_stage(c.id, "؟")


def test_notes_per_customer(store):
    a, b = store.add_customer("الف"), store.add_customer("ب")
    store.add_note(a.id, "یادداشت اول")
    store.add_note(a.id, "یادداشت دوم")
    assert [n.body for n in store.list_notes(a.id)] == ["یادداشت دوم", "یادداشت اول"]
    assert store.list_notes(b.id) == []
    with pytest.raises(ValueError):
        store.add_note(a.id, " ")


def test_followups_overdue_and_complete(store):
    c = store.add_customer("سارا")
    store.add_followup(c.id, "تماس", "2026-12-09")       # overdue vs TODAY
    store.add_followup(c.id, "جلسه", "2026-12-11")       # due today
    later = store.add_followup(c.id, "قرارداد", "2026-12-20")
    assert [f.title for f in store.overdue_followups(TODAY)] == ["تماس"]
    assert store.stats(TODAY)["due_today"] == 1
    store.complete_followup(store.overdue_followups(TODAY)[0].id)
    assert store.overdue_followups(TODAY) == []
    assert [f.id for f in store.list_followups()] == [2, later.id]


def test_followup_bad_date(store):
    c = store.add_customer("سارا")
    with pytest.raises(ValueError):
        store.add_followup(c.id, "تماس", "11/12/2026")


def test_stats_pipeline_and_won(store):
    store.add_customer("الف", stage="سرنخ", value_toman=100)
    store.add_customer("ب", stage="پیشنهاد", value_toman=200)
    store.add_customer("ج", stage="برنده", value_toman=500)
    store.add_customer("د", stage="از دست رفته", value_toman=900)
    s = store.stats(TODAY)
    assert s["total_customers"] == 4
    assert s["pipeline_value_toman"] == 300 and s["won_value_toman"] == 500
    assert s["by_stage"]["برنده"] == 1


def test_delete_customer_cascades(store):
    c = store.add_customer("سارا")
    store.add_note(c.id, "یادداشت")
    store.add_followup(c.id, "تماس", "2026-12-09")
    store.delete_customer(c.id)
    assert store.list_customers() == [] and store.list_followups() == []


def test_persian_formatting():
    assert fa_digits(1405) == "۱۴۰۵"
    assert format_toman(1_250_000) == "۱٬۲۵۰٬۰۰۰ تومان"
    assert format_toman(-500) == "-۵۰۰ تومان"
    assert parse_number("۱۲٬۵۰۰") == 12500 and parse_number("1,000") == 1000


def test_seed_demo_idempotent(store):
    assert store.seed_demo(TODAY) == 4
    assert store.seed_demo(TODAY) == 0
    assert store.stats(TODAY)["overdue"] == 1


def test_dashboard_renders_persian_rtl(store):
    store.seed_demo(TODAY)
    page = render_dashboard(store)
    assert 'dir="rtl"' in page and "CRM سبک" in page and "سارا محمدی" in page
    assert "عقب‌افتاده" in page and "قیف فروش" in page


def test_dashboard_escapes_html(store):
    store.add_customer("<script>alert(1)</script>")
    page = render_dashboard(store)
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;" in page


def test_cli_demo_stats_and_followups(tmp_path, capsys):
    db = str(tmp_path / "crm.db")
    assert main(["--db", db, "demo"]) == 0
    assert main(["--db", db, "stats"]) == 0
    assert main(["--db", db, "followups", "--overdue"]) == 0
    out = capsys.readouterr().out
    assert "مشتری نمونه" in out and "عقب‌افتاده" in out


def test_cli_add_customer_persian_amount(tmp_path, capsys):
    db = str(tmp_path / "crm.db")
    assert main(["--db", db, "add-customer", "تست", "--value", "۵۰۰۰۰۰"]) == 0
    assert main(["--db", db, "list"]) == 0
    assert "۵۰۰٬۰۰۰ تومان" in capsys.readouterr().out
