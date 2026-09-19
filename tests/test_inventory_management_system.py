import json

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
        {"id": 0, "name": "One", "quantity": 4, "price": 1.5, "website": "", "category": "A"},
        {"id": 2, "name": "Two", "quantity": 0, "price": 0.0, "website": "", "category": "B"},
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
