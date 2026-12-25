"""Local inventory workspaces and PostgreSQL snapshots."""

import json
import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile

from postgresql import execute_script, fetch_all


ROOT = Path(__file__).resolve().parent
DATE_FORMATS = ("%m-%d-%Y", "%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%d.%m.%Y")
TABLES = ("inventory", "sales", "orders")
MAX_QUANTITY = 2147483647
DEFAULT_REORDER = 10


def parse_budget(value):
    if value is None or value == "":
        return None
    if not re.fullmatch(r"[0-9]{1,15}(?:\.[0-9]{1,2})?", str(value)):
        raise ValueError("Invalid monthly budget.")
    return Decimal(str(value))


class StorageError(Exception):
    """A user-facing storage error with no path or record details."""


def read_json(path):
    if path.is_symlink():
        raise StorageError("Use regular JSON files, not symbolic links.")
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = NamedTemporaryFile(
        mode="w", dir=path.parent, suffix=".tmp", encoding="utf-8", delete=False
    )
    temporary = Path(stream.name)
    try:
        with stream:
            json.dump(data, stream, indent=4, allow_nan=False)
            stream.write("\n")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def validate_text(value, limit, optional=False):
    if (not isinstance(value, str) or len(value) > limit
            or (not optional and not value.strip()) or not value.isprintable()):
        raise ValueError("Invalid text field.")
    value.encode("utf-8")


def validate_records(table, records):
    if not isinstance(records, list):
        raise ValueError("Expected a list.")
    for row in records:
        if not isinstance(row, dict):
            raise ValueError("Expected a record.")
        validate_text(row.get("name"), 255)
        quantity = row.get("quantity")
        if isinstance(quantity, (bool, float)) or not 0 <= int(quantity) <= MAX_QUANTITY:
            raise ValueError("Invalid quantity.")
        if table != "orders":
            validate_text(row.get("category"), 255)
        if table != "sales":
            price = row.get("price", 0 if table == "orders" else None)
            if isinstance(price, bool) or not 0 <= float(price) < 100000000:
                raise ValueError("Invalid price.")
        if table == "inventory":
            validate_text(row.get("website", ""), 2048, optional=True)
            level = row.get("reorder_amount", DEFAULT_REORDER)
            if type(level) is not int or not 0 <= level <= MAX_QUANTITY:
                raise ValueError("Invalid reorder amount.")
        elif "date" in row and row["date"] != "":
            datetime.strptime(row["date"], DATE_FORMATS[0])


def initialize_schema():
    for name in ("vendor", *TABLES):
        path = ROOT / "sql_functions" / f"create_{name}_table.sql"
        script = path.read_text(encoding="utf-8").strip()
        execute_script(script.replace("CREATE TABLE ", "CREATE TABLE IF NOT EXISTS ", 1))


def sql_records():
    inventory = [
        dict(id=key, name=name, quantity=quantity, price=float(price),
             website=website or "", category=category, reorder_amount=level)
        for key, name, quantity, price, website, category, level in fetch_all(
            "SELECT item_id, product_name, quantity, price, website, category, reorder_amount "
            "FROM inventory ORDER BY item_id"
        )
    ]
    sales = [
        dict(name=name, date=date.strftime(DATE_FORMATS[0]), quantity=quantity, category=category)
        for name, date, quantity, category in fetch_all(
            "SELECT product_name, sales_date, quantity, category FROM sales ORDER BY sales_id"
        )
    ]
    orders = [
        dict(name=name, date=date.strftime(DATE_FORMATS[0]), quantity=quantity, price=float(price))
        for name, date, quantity, price in fetch_all(
            "SELECT product_name, order_date, quantity, price FROM orders ORDER BY order_id"
        )
    ]
    return dict(inventory=inventory, sales=sales, orders=orders)


@dataclass
class Workspace:
    mode: str
    folder: Path
    theme: str
    date_format: str
    records: dict
    sql: bool
    monthly_expense_budget: Decimal | None = None

    def path(self, table):
        return self.folder / f"{self.mode.lower()}_{table}.json"

    @classmethod
    def open(cls, public, sql, themes, default_theme):
        folder = ROOT / ("data" if public else "json_files")
        if folder.resolve() != folder:
            raise StorageError("Use a local workspace folder, not a directory link.")
        if not public:
            folder.mkdir(exist_ok=True)
        workspace = cls("PUBLIC" if public else "PRIVATE", folder, default_theme,
                        DATE_FORMATS[0], {}, sql and not public)
        try:
            config = read_json(workspace.path("config"))
        except FileNotFoundError:
            config = {}
        if not isinstance(config, dict):
            raise StorageError("Check the workspace settings file.")
        workspace.theme = config.get("theme", default_theme)
        workspace.date_format = config.get("date_format", DATE_FORMATS[0])
        try:
            workspace.monthly_expense_budget = parse_budget(config.get("monthly_expense_budget"))
        except ValueError:
            raise StorageError("Check the monthly expense budget in the workspace settings.") from None
        if workspace.theme not in themes:
            raise StorageError("The saved theme is unavailable. Check the workspace settings.")
        if workspace.date_format not in DATE_FORMATS:
            raise StorageError("Check the date format in the workspace settings.")
        workspace.records = workspace.read_records()
        return workspace

    def read_records(self):
        if self.sql:
            return sql_records()
        result = {}
        for table in TABLES:
            try:
                rows = read_json(self.path(table))
            except FileNotFoundError:
                if self.mode == "PUBLIC":
                    raise StorageError(
                        "Missing PUBLIC examples. Restore the three example files."
                    ) from None
                rows = []
            try:
                validate_records(table, rows)
            except (TypeError, ValueError, OverflowError):
                raise StorageError(f"Check the records in {self.path(table).name}.") from None
            result[table] = rows
        return result

    def save_changes(self, changes):
        """Keep the previous stock if the related history file cannot be replaced."""
        if self.sql:
            raise StorageError("Cannot edit snapshots while PostgreSQL is active.")
        if self.read_records() != self.records:
            raise StorageError("Files changed on disk. Refresh before editing.")
        for table, rows in changes.items():
            validate_records(table, rows)
        written = []
        try:
            for table, rows in changes.items():
                write_json(self.path(table), rows)
                written.append(table)
        except (OSError, ValueError):
            try:
                for table in written:
                    write_json(self.path(table), self.records[table])
            except OSError:
                raise StorageError("Partial save. Check stock and history before continuing.") from None
            raise StorageError("Save failed. Check file permissions and available space.") from None
        self.records.update(changes)

    def snapshot(self):
        if self.mode != "PRIVATE" or not self.sql:
            raise StorageError("Only PRIVATE PostgreSQL records can be mirrored.")
        for table, rows in self.records.items():
            if table == "inventory":
                rows = [{k: v for k, v in row.items() if k != "id"} for row in rows]
            write_json(self.path(table), rows)
