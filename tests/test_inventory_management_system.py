import json
import shutil
import tkinter as tk
from datetime import date
from decimal import Decimal

import pytest

import inventory_management_system as gui
import inventory_storage as storage

from inventory_management_system import InventoryManagement


def build_app(sql_enabled=False):
    app = InventoryManagement.__new__(InventoryManagement)
    app.sql_enabled = sql_enabled
    app.inventory_data = "unused_inventory.json"
    app.sales_data = "unused_sales.json"
    app.orders_data = "unused_orders.json"
    app._fallback_notified = False
    return app


def test_safe_numeric_conversions():
    app = build_app()

    assert app._safe_int("7") == 7
    assert app._safe_int("bad", default=4) == 4
    assert app._safe_float("2.5") == 2.5
    assert app._safe_float(None, default=1.25) == 1.25


def test_is_safe_http_url_accepts_only_http_https():
    app = build_app()

    assert app._is_safe_http_url("https://example.com")
    assert app._is_safe_http_url("http://example.com/path")
    assert not app._is_safe_http_url("ftp://example.com")
    assert not app._is_safe_http_url("javascript:alert(1)")
    assert not app._is_safe_http_url("example.com")
    assert not app._is_safe_http_url("https://[invalid")
    assert not app._is_safe_http_url("https://user:password@example.com")
    assert not app._is_safe_http_url("https://example.com:99999")


def test_load_data_missing_or_bad_file_returns_empty_list(tmp_path):
    app = build_app()

    missing_path = tmp_path / "missing.json"
    assert app.load_data(str(missing_path)) == []

    broken_file = tmp_path / "broken.json"
    broken_file.write_text("{not-json", encoding="utf-8")
    assert app.load_data(str(broken_file)) == []


def test_save_and_load_data_round_trip(tmp_path):
    app = build_app()
    payload = [{"name": "Widget", "quantity": 5, "price": 3.75}]
    file_path = tmp_path / "nested" / "inventory.json"

    app.save_data(payload, str(file_path))
    saved_raw = json.loads(file_path.read_text(encoding="utf-8"))

    assert saved_raw == payload
    assert app.load_data(str(file_path)) == payload


def test_read_inventory_json_normalizes_records(monkeypatch):
    app = build_app(sql_enabled=False)
    source_data = [
        {"name": "One", "quantity": "4", "price": "1.5", "website": "", "category": "A"},
        "skip-me",
        {"name": "Two", "quantity": None, "price": "bad", "category": "B"},
    ]

    monkeypatch.setattr(app, "load_data", lambda _path: source_data)

    result = app._read_inventory()

    assert result == [
        {"id": 0, "name": "One", "quantity": 4, "price": 1.5, "website": "", "category": "A", "reorder_amount": 10},
        {"id": 2, "name": "Two", "quantity": 0, "price": 0.0, "website": "", "category": "B", "reorder_amount": 10},
    ]


def test_switch_to_json_mode_warns_once(monkeypatch):
    app = build_app(sql_enabled=True)
    warnings = []

    monkeypatch.setattr(
        "inventory_management_system.messagebox.showwarning",
        lambda title, message: warnings.append((title, message)),
    )

    app._switch_to_json_mode("Database offline")
    app._switch_to_json_mode("Database offline")

    assert app.sql_enabled is False
    assert warnings == [("Database Unavailable", "Database offline")]


@pytest.fixture
def example_root(tmp_path, monkeypatch):
    folder = tmp_path / "data"
    folder.mkdir()
    for name in storage.TABLES:
        filename = f"public_{name}.json"
        shutil.copyfile(storage.ROOT / "data" / filename, folder / filename)
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    return tmp_path


def test_public_changes_never_use_private_data_or_sql(example_root, monkeypatch):
    monkeypatch.setattr(storage, "sql_records", lambda: pytest.fail("Unexpected SQL read"))
    private = storage.Workspace.open(False, False, ("clam",), "clam")
    marker = dict(name="Private marker", quantity=3, price=1, category="Test")
    private.save_changes({"inventory": [marker]})
    public = storage.Workspace.open(True, True, ("clam",), "clam")
    assert not public.sql
    assert all(public.records.values())
    assert marker not in public.records["inventory"]
    public.save_changes({"inventory": public.records["inventory"][1:]})
    assert public.read_records() == public.records
    assert private.read_records()["inventory"] == [marker]
    assert private.path("inventory") == example_root / "json_files" / "private_inventory.json"


def test_failed_history_save_restores_stock(example_root, monkeypatch):
    public = storage.Workspace.open(True, False, ("clam",), "clam")
    original = public.read_records()
    real_write = storage.write_json

    def fail_history(path, data):
        if path == public.path("sales"):
            raise PermissionError("test-only details")
        real_write(path, data)

    monkeypatch.setattr(storage, "write_json", fail_history)
    with pytest.raises(storage.StorageError, match="Save failed"):
        public.save_changes({"inventory": [], "sales": []})
    assert public.records == public.read_records() == original


def test_stale_inventory_cannot_overwrite_external_change(example_root):
    public = storage.Workspace.open(True, False, ("clam",), "clam")
    storage.write_json(public.path("inventory"), [])
    with pytest.raises(storage.StorageError, match="Refresh"):
        public.save_changes({"inventory": public.records["inventory"][1:]})
    assert public.read_records()["inventory"] == []


def test_current_month_expenses_use_order_prices():
    orders = [
        dict(date="12-01-2026", quantity=3, price=0.10),
        dict(date="12-31-2026", quantity=2, price="12.45"),
        dict(date="12-01-2025", quantity=2, price=99),
        dict(date="11-30-2026", quantity=4, price=25),
    ]
    today = date(2026, 12, 15)
    assert gui.monthly_expenses(orders, today) == (Decimal("25.20"), False)
    orders.append(dict(date="12-02-2026", quantity=4))
    assert gui.monthly_expenses(orders, today) == (Decimal("25.20"), True)


@pytest.mark.parametrize("invalid", ["-1", "NaN", "inf", "1.234", "1e3"])
def test_invalid_budget(invalid):
    with pytest.raises(ValueError):
        storage.parse_budget(invalid)


def test_notebook_switch_and_settings(example_root, monkeypatch):
    def offline():
        raise gui.DatabaseOperationError()

    monkeypatch.setattr(gui, "initialize_schema", offline)
    monkeypatch.setattr(gui.messagebox, "showwarning", lambda *args, **kwargs: None)
    errors = []
    monkeypatch.setattr(gui.messagebox, "showerror", lambda title, text, **kw: errors.append(text))
    answers = iter([False, True, True, True, True])
    monkeypatch.setattr(gui.messagebox, "askyesno", lambda *args, **kw: next(answers))
    try:
        app = InventoryManagement()
    except tk.TclError as exc:
        if "display" in str(exc).lower():
            pytest.skip("Tk display unavailable")
        raise
    try:
        assert app.workspace.mode == "PRIVATE"
        assert not app.items
        app.notebook.select(app.pages["Inventory"])
        app.entry_item_name.insert(0, "unsaved private draft")
        app.switch_mode()
        assert app.entry_item_name.get() == "unsaved private draft"
        assert app.notebook.index("current") == 1
        config = example_root / "data" / "public_config.json"
        storage.write_json(config, {"theme": "missing-test-theme"})
        app.switch_mode()
        assert errors and app.workspace.mode == "PRIVATE"
        assert app.entry_item_name.get() == "unsaved private draft"
        config.unlink()
        app.switch_mode()
        assert app.workspace.mode == "PUBLIC"
        assert app.notebook.index("current") == 0
        assert not app.entry_item_name.get()
        app.inventory_list.selection_set("0")
        app.on_item_double_click(None)
        stock = app.items[0]["quantity"]
        app.entry_reorder_amount.delete(0, tk.END)
        app.entry_reorder_amount.insert(0, str(stock))
        app.update_item()
        assert not gui.needs_reorder(app.items[0])
        app.inventory_list.selection_set("0")
        app.on_item_double_click(None)
        assert app.entry_reorder_amount.get() == str(stock)
        app.entry_sale_quantity.insert(0, "1")
        app.track_sale()
        assert app.items[0]["quantity"] == stock - 1
        assert gui.needs_reorder(app.items[0])
        app.date_format.set("%Y-%m-%d")
        app.budget.set("425.50")
        app.save_settings()
        assert "Budget: 425.50" in app.summary.get()
        app.switch_mode()
        assert app.budget.get() == ""
        assert not app.items and not app.sales_table.get_children()
        assert app.date_format.get() == "%m-%d-%Y"
        assert not app.workspace.path("config").exists()
        app.switch_mode()
        assert app.items[0]["quantity"] == stock - 1
        assert app.items[0]["reorder_amount"] == stock
        assert app.budget.get() == "425.50"
        assert app.date_format.get() == "%Y-%m-%d"
    finally:
        app.root.destroy()
