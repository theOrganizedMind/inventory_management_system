"""Tkinter inventory manager with separate personal and demonstration workspaces."""

import logging
import math
import tkinter as tk
import webbrowser
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from tkinter import messagebox, ttk
from urllib.parse import urlparse

from inventory_storage import (
    DATE_FORMATS, DEFAULT_REORDER, MAX_QUANTITY, TABLES, StorageError, Workspace,
    initialize_schema, parse_budget, read_json, validate_text, write_json,
)
from postgresql import DatabaseOperationError, execute_non_query, record_stock_change

try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    from matplotlib.figure import Figure
except ImportError:
    Figure = None


LOGGER = logging.getLogger(__name__)
DATA_ERRORS = (OSError, ValueError, TypeError, OverflowError, RecursionError)
DISPLAY_ERRORS = DATA_ERRORS + (tk.TclError, RuntimeError)


def monthly_expenses(orders, today):
    total = Decimal(0)
    incomplete = False
    for order in orders:
        if not order.get("date"):
            incomplete = True
            continue
        date = datetime.strptime(order["date"], DATE_FORMATS[0])
        if (date.year, date.month) != (today.year, today.month):
            continue
        if "price" not in order:
            incomplete = True
            continue
        total += Decimal(str(order["price"])) * int(order["quantity"])
    return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), incomplete


def needs_reorder(item):
    return item["quantity"] < item["reorder_amount"]


class InventoryManagement:
    """Manage inventory, sales, receipts and reports in the active workspace."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.geometry("1280x800")
        self.root.minsize(940, 650)
        self.root.report_callback_exception = self._callback_error
        self.style = ttk.Style(self.root)
        self.default_theme = "clam" if "clam" in self.style.theme_names() else self.style.theme_use()
        self._fallback_notified = False
        self.sql_enabled = False
        self._build_gui()
        try:
            initialize_schema()
            self.sql_enabled = True
        except (DatabaseOperationError, OSError, ValueError):
            self._switch_to_json_mode("PostgreSQL is unavailable. Using PRIVATE JSON files.")
        self.private_sql = self.sql_enabled
        if self._open_workspace(False):
            self.root.deiconify()
        elif not self.closed:
            self.root.destroy()

    def _callback_error(self, error_type, error, traceback):
        LOGGER.error("Inventory operation failed (%s).", error_type.__name__)
        if isinstance(error, StorageError):
            message = str(error)
        elif isinstance(error, DatabaseOperationError):
            message = "Database request failed. Refresh and check the records before retrying."
        else:
            message = "Operation failed. Check the input and workspace files, then refresh."
        self._status(message)
        messagebox.showerror("Inventory Management System", message, parent=self.root)

    def _switch_to_json_mode(self, user_message=None):
        self.sql_enabled = False
        self.private_sql = False
        if user_message and not self._fallback_notified:
            messagebox.showwarning("Database Unavailable", user_message)
            self._fallback_notified = True

    def _open_workspace(self, public):
        self.closed = False
        try:
            try:
                candidate = Workspace.open(
                    public, self.private_sql, self.style.theme_names(), self.default_theme
                )
            except DatabaseOperationError:
                if public:
                    raise
                candidate = Workspace.open(False, False, self.style.theme_names(), self.default_theme)
                self._switch_to_json_mode("Database unavailable. Using PRIVATE JSON files.")
            self.style.theme_use(candidate.theme)
        except StorageError as exc:
            messagebox.showerror("Cannot open workspace", str(exc), parent=self.root)
            return False
        except DISPLAY_ERRORS:
            messagebox.showerror(
                "Cannot open workspace",
                "Check the destination JSON files, settings and permissions.", parent=self.root,
            )
            return False

        self.workspace = candidate
        self.sql_enabled = candidate.sql
        self.inventory_data = candidate.path("inventory")
        self.sales_data = candidate.path("sales")
        self.orders_data = candidate.path("orders")
        self.last_save = "Ready"
        self.warning = ""
        self.clear_fields()
        self.order_filter.set("")
        self.theme.set(candidate.theme)
        self.date_format.set(candidate.date_format)
        budget = candidate.monthly_expense_budget
        self.budget.set("" if budget is None else f"{budget:.2f}")
        self.note.set(
            "PUBLIC edits change shareable example files. Use fictional information only."
            if public else "PRIVATE settings apply only to personal records on this computer."
        )
        try:
            self._render()
            self.notebook.select(self.pages["Dashboard"])
            self._update_header()
            self._build_menu()
            self._status()
        except DISPLAY_ERRORS:
            self.root.withdraw()
            messagebox.showerror("Workspace", "Cannot display the workspace. Please restart.")
            self.closed = True
            self.root.destroy()
            return False
        return True

    def switch_mode(self):
        public = self.workspace.mode == "PRIVATE"
        prompt = (
            "PUBLIC edits are shareable. Enter fictional information only."
            if public else "Stop screen sharing before opening PRIVATE records."
        )
        if messagebox.askyesno(
            "Switch workspace", prompt + "\nUnsaved fields and settings will be discarded. Continue?",
            default=messagebox.NO, parent=self.root,
        ):
            self._open_workspace(public)

    def _update_header(self):
        mode = self.workspace.mode
        public = mode == "PUBLIC"
        self.root.title(f"Inventory Management System - {mode}")
        purpose = "Fictional examples only" if public else "Personal inventory"
        names = ", ".join(self.workspace.path(name).name for name in TABLES)
        source = f"PostgreSQL | Snapshots: {names}" if self.sql_enabled else names
        self.banner.configure(
            text=f"{mode} | {purpose} | Settings: {self.workspace.path('config').name}\nData: {source}",
            bg="#934000" if public else "#165549",
        )
        self.switch.configure(text="Return to PRIVATE" if public else "Open PUBLIC examples")

    def _status(self, notice=""):
        self.status.set(" | ".join(filter(None, (
            self.workspace.mode, self.last_save, self.warning, notice,
        ))))

    def _saved(self):
        self.last_save = datetime.now().strftime("Last saved: %Y-%m-%d %H:%M:%S")
        self._status()

    def save_settings(self):
        theme, date_format = self.theme.get(), self.date_format.get()
        if theme not in self.style.theme_names() or date_format not in DATE_FORMATS:
            messagebox.showwarning("Settings", "Select an installed theme and a listed date format.")
            return
        try:
            budget = parse_budget(self.budget.get().strip())
        except ValueError:
            messagebox.showwarning("Settings", "Enter a non-negative monthly budget with up to "
                                   "15 digits and two decimal places, or leave it blank.")
            return
        try:
            write_json(self.workspace.path("config"), {
                "theme": theme, "date_format": date_format,
                "monthly_expense_budget": None if budget is None else f"{budget:.2f}",
            })
        except OSError:
            raise StorageError("Cannot save settings. Check folder permissions.") from None
        self.style.theme_use(theme)
        self.workspace.theme = theme
        self.workspace.date_format = date_format
        self.workspace.monthly_expense_budget = budget
        self._saved()
        self._render()

    def _safe_int(self, value, default=0):
        try:
            return int(value)
        except (TypeError, ValueError, OverflowError):
            return default

    def _safe_float(self, value, default=0.0):
        try:
            number = float(value)
            return number if math.isfinite(number) else default
        except (TypeError, ValueError, OverflowError):
            return default

    def load_data(self, file_path):
        """Read a list for legacy callers; workspace writes use validated records only."""
        try:
            data = read_json(Path(file_path))
            if isinstance(data, list):
                return data
        except DATA_ERRORS:
            LOGGER.warning("Unable to read JSON data.")
            return []
        LOGGER.warning("Expected a JSON list.")
        return []

    def save_data(self, data, file_path):
        write_json(file_path, data)

    def _read_inventory(self):
        rows = (self.workspace.records["inventory"] if hasattr(self, "workspace")
                else self.load_data(self.inventory_data))
        return [
            {
                "id": item["id"] if self.sql_enabled else index,
                "name": str(item.get("name", "")),
                "quantity": self._safe_int(item.get("quantity")),
                "reorder_amount": item.get("reorder_amount", DEFAULT_REORDER),
                "price": self._safe_float(item.get("price")),
                "website": str(item.get("website", "")),
                "category": str(item.get("category", "")),
            }
            for index, item in enumerate(rows) if isinstance(item, dict)
        ]

    def refresh(self):
        try:
            records = self.workspace.read_records()
        except DatabaseOperationError:
            self._switch_to_json_mode("Database unavailable. Check PRIVATE JSON records before editing.")
            if not self._open_workspace(False):
                self.sql_enabled = self.private_sql = self.workspace.sql
            return
        self.workspace.records = records
        self._render()
        self._status()

    def _commit(self, changes=None):
        if self.sql_enabled:
            try:
                self.workspace.records = self.workspace.read_records()
                self.workspace.snapshot()
                self.warning = ""
            except (DatabaseOperationError, OSError, ValueError, StorageError):
                self.warning = "Database saved; refresh and check PRIVATE snapshots before offline use."
                messagebox.showwarning("Snapshot unavailable", self.warning)
        else:
            self.workspace.save_changes(changes)
        self._saved()
        self.clear_fields()
        self.order_filter.set("")
        self._render()

    def _is_safe_http_url(self, value):
        if not value or not value.isprintable() or any(c in value for c in ' \\"<>'):
            return False
        try:
            parsed = urlparse(value)
            return (parsed.scheme in {"http", "https"} and bool(parsed.hostname)
                    and parsed.username is None and parsed.port != 0)
        except ValueError:
            return False

    def _selected(self):
        selection = self.inventory_list.selection()
        if selection:
            return self.items.get(int(selection[0]))
        return None

    def clear_fields(self):
        for field in self.fields.values():
            field.delete(0, tk.END)
        self.category_combo.set("")
        self.entry_reorder_amount.insert(0, str(DEFAULT_REORDER))
        self.inventory_list.selection_remove(*self.inventory_list.selection())

    def clear_results(self):
        self.clear_fields()
        self.order_filter.set("")
        self.update_inventory_list()
        self.generate_order_history_report(select=False)

    def _item_input(self):
        name = self.entry_item_name.get().strip()
        category = self.category_combo.get().strip()
        website = self.entry_item_website.get().strip()
        try:
            validate_text(name, 255)
            validate_text(category, 255)
            validate_text(website, 2048, optional=True)
        except ValueError:
            messagebox.showwarning("Input Error", "Enter a valid item name and category (up to 255 characters) and optional website.")
            return None
        quantity = self._safe_int(self.entry_item_quantity.get(), -1)
        level = self._safe_int(self.entry_reorder_amount.get(), -1)
        if not 0 <= level <= MAX_QUANTITY:
            messagebox.showwarning("Input Error", f"Reorder Amount must be a whole number from 0 to {MAX_QUANTITY}.")
            return None
        price = self._safe_float(self.entry_item_price.get(), -1)
        if not 0 <= quantity <= MAX_QUANTITY or not 0 <= price <= 99999999.99:
            messagebox.showwarning("Input Error", "Enter a non-negative whole quantity and valid non-negative price.")
            return None
        if website and not self._is_safe_http_url(website):
            messagebox.showwarning("Input Error", "Enter a valid HTTP or HTTPS website without credentials.")
            return None
        return dict(name=name, quantity=quantity, price=price, website=website,
                    category=category, reorder_amount=level)

    def add_item(self):
        self._save_item(None)

    def update_item(self):
        item = self._selected()
        if not item:
            messagebox.showwarning("Selection Error", "Select an item to update.")
            return
        self._save_item(item["id"])

    def _save_item(self, key):
        item = self._item_input()
        if not item:
            return
        if self.sql_enabled:
            params = (item["name"], item["quantity"], item["price"], item["website"],
                      item["category"], item["reorder_amount"])
            if key is None:
                execute_non_query(
                    "INSERT INTO inventory (product_name, quantity, price, website, category, reorder_amount) "
                    "VALUES (%s, %s, %s, %s, %s, %s)", params,
                )
            else:
                affected = execute_non_query(
                    "UPDATE inventory SET product_name=%s, quantity=%s, price=%s, website=%s, "
                    "category=%s, reorder_amount=%s WHERE item_id=%s", (*params, key),
                )
                if not affected:
                    raise StorageError("Item no longer exists. Refresh the inventory.")
            self._commit()
        else:
            rows = self.workspace.records["inventory"].copy()
            if key is None:
                rows.append(item)
            else:
                rows[key] = item
            self._commit({"inventory": rows})

    def remove_item(self):
        item = self._selected()
        if not item:
            messagebox.showwarning("Selection Error", "Select an item to remove.")
            return
        if not messagebox.askyesno(
            "Remove item", "Remove the selected item? Sales and order history will remain.",
            default=messagebox.NO, parent=self.root,
        ):
            return
        if self.sql_enabled:
            affected = execute_non_query("DELETE FROM inventory WHERE item_id = %s", (item["id"],))
            if not affected:
                raise StorageError("Item no longer exists. Refresh the inventory.")
            self._commit()
        else:
            rows = self.workspace.records["inventory"].copy()
            del rows[item["id"]]
            self._commit({"inventory": rows})

    def on_item_double_click(self, _event):
        item = self._selected()
        if item:
            for key in ("name", "quantity", "price", "website", "reorder_amount"):
                self.fields[key].delete(0, tk.END)
                self.fields[key].insert(0, item[key])
            self.category_combo.set(item["category"])

    def open_website(self):
        item = self._selected()
        if not item or not self._is_safe_http_url(item["website"]):
            messagebox.showwarning("Website", "Select an item with a valid HTTP or HTTPS website.")
            return
        try:
            if webbrowser.open(item["website"]):
                return
        except (webbrowser.Error, OSError, ValueError):
            LOGGER.warning("Browser request failed.")
        messagebox.showwarning("Website", "Unable to open the selected website.")

    def track_sale(self):
        self._track(True)

    def track_order(self):
        self._track(False)

    def _track(self, sale):
        name = self.entry_item_name.get().strip()
        category = self.category_combo.get().strip() if sale else None
        field = self.entry_sale_quantity if sale else self.entry_order_quantity
        quantity = self._safe_int(field.get())
        if not 0 < quantity <= MAX_QUANTITY:
            messagebox.showwarning("Quantity", "Enter a positive whole quantity.")
            return
        try:
            validate_text(name, 255)
            if sale:
                validate_text(category, 100)
        except ValueError:
            messagebox.showwarning("Input Error", "Enter an item name and, for sales, a category of up to 100 characters.")
            return
        if self.sql_enabled:
            try:
                record_stock_change(name, quantity, category)
            except ValueError:
                messagebox.showwarning("Stock", "Check the item name, quantity and available stock.")
                return
            self._commit()
            return
        item = next((row for row in self.items.values() if row["name"].strip() == name), None)
        if not item:
            messagebox.showwarning("Item Error", "Item not found in inventory.")
            return
        stock = item["quantity"] + (-quantity if sale else quantity)
        if not 0 <= stock <= MAX_QUANTITY:
            messagebox.showwarning("Stock Error", "Check available stock and quantity.")
            return
        inventory = self.workspace.records["inventory"].copy()
        key = item["id"]
        inventory[key] = dict(inventory[key], quantity=stock)
        table = "sales" if sale else "orders"
        record = dict(name=name, quantity=quantity, date=datetime.now().strftime(DATE_FORMATS[0]))
        if sale:
            record["category"] = category
        else:
            record["price"] = item["price"]
        self._commit({"inventory": inventory, table: [*self.workspace.records[table], record]})

    def update_inventory_list(self, search_term=""):
        self.inventory_list.delete(*self.inventory_list.get_children())
        term = search_term.casefold()
        for key, item in self.items.items():
            if term in item["name"].casefold() or term in item["category"].casefold():
                self.inventory_list.insert("", "end", iid=str(key), values=(
                    item["name"], item["quantity"], f"{item['price']:.2f}",
                    item["website"], item["category"], item["reorder_amount"],
                ))

    def search_inventory(self):
        self.update_inventory_list(self.entry_item_name.get().strip() or self.category_combo.get().strip())

    def _render(self):
        self.items = {item["id"]: item for item in self._read_inventory()}
        self.category_combo["values"] = sorted({row["category"] for row in self.items.values()})
        self.update_inventory_list()
        self.generate_order_history_report(select=False)
        self.generate_inventory_status_report(select=False)
        totals = Counter()
        for row in self.workspace.records["sales"]:
            totals[row["category"]] += int(row["quantity"])
        self.sales_table.delete(*self.sales_table.get_children())
        for row in self.workspace.records["sales"]:
            self.sales_table.insert("", "end", values=(
                self._date(row), row["name"], row["category"], row["quantity"],
            ))
        self._draw_dashboard(totals)

    def _draw_dashboard(self, sales):
        stock = Counter()
        low = empty = 0
        value = Decimal(0)
        for item in self.items.values():
            stock[item["category"]] += item["quantity"]
            value += Decimal(str(item["price"])) * item["quantity"]
            low += needs_reorder(item)
            empty += item["quantity"] == 0
        values = (len(self.items), sum(stock.values()), f"{value:,.2f}", low, empty, sum(sales.values()))
        for variable, number in zip(self.kpis, values):
            variable.set(str(number))

        today = datetime.now()
        actual, incomplete = monthly_expenses(self.workspace.records["orders"], today)
        budget = self.workspace.monthly_expense_budget
        summary = f"{today:%B %Y}   |   Order expenses: {actual:,.2f}"
        if budget is None:
            summary += "   |   Set a monthly budget in Settings"
        else:
            balance = budget - actual
            label = "Remaining" if balance >= 0 else "Over budget"
            summary += f"   |   Budget: {budget:,.2f}   |   {label}: {abs(balance):,.2f}"
        if incomplete:
            summary += "   |   Undated or unpriced orders excluded"
        self.summary.set(summary)
        if not self.figure:
            return
        self.figure.clear()
        (spending, mix), (sold, health) = self.figure.subplots(2, 2)
        spending.set_title(f"{today:%B} order expenses")
        labels, amounts, colors = ["Actual"], [float(actual)], ["#F58518"]
        if budget is not None:
            labels.append("Budget")
            amounts.append(float(budget))
            colors.append("#4C78A8")
            if actual > budget:
                colors[0] = "#E45756"
        spending.barh(labels, amounts, color=colors)
        spending.set_xlim(left=0)

        self._pie(mix, "Units on hand by category", stock,
                  ["#4C78A8", "#72B7B2", "#F58518", "#54A24B", "#B279A2"])
        self._pie(health, "Products by reorder status",
                  Counter({"At or above": len(self.items) - low, "Below": low}),
                  ["#54A24B", "#E45756"])
        sold.set_title("Units sold by category (all time)")
        if sales:
            top = sales.most_common(6)
            sold.barh(range(len(top)), [count for _, count in top], color="#4C78A8")
            sold.set_yticks(range(len(top)), [name[:20] for name, _ in top],
                            parse_math=False, usetex=False)
            sold.invert_yaxis()
            if len(sales) > 6:
                sold.set_title("Top 6 categories by units sold (all time)")
        else:
            sold.set_axis_off()
            sold.text(0.5, 0.5, "No data yet", ha="center", va="center")
        self.canvas.draw()

    @staticmethod
    def _pie(axis, title, counts, colors):
        axis.set_title(title)
        parts = [(name, count, colors[index % len(colors)])
                 for index, (name, count) in enumerate(counts.items()) if count > 0]
        if not parts:
            axis.set_axis_off()
            axis.text(0.5, 0.5, "No data yet", ha="center", va="center")
            return
        if len(parts) > 5:
            parts.sort(key=lambda part: part[1], reverse=True)
            parts = parts[:4] + [("Other categories", sum(p[1] for p in parts[4:]), "#999999")]
        total = sum(count for _, count, _ in parts)
        wedges, _ = axis.pie([count for _, count, _ in parts], startangle=90,
                             colors=[color for _, _, color in parts], wedgeprops={"width": 0.55})
        labels = [f"{name[:18]}  {count / total:.0%}" for name, count, _ in parts]
        legend = axis.legend(wedges, labels, loc="center left", bbox_to_anchor=(1, 0.5),
                             frameon=False, fontsize=9)
        for text in legend.get_texts():
            text.set_parse_math(False)
            text.set_usetex(False)

    def _date(self, row):
        if not row.get("date"):
            return "Undated"
        return datetime.strptime(row["date"], DATE_FORMATS[0]).strftime(self.workspace.date_format)

    def generate_sales_trends_report(self):
        self.notebook.select(self.pages["Dashboard"])

    def generate_order_history_report(self, select=True):
        if select:
            self.order_filter.set(self.entry_item_name.get().strip())
            self.notebook.select(self.pages["Sales & Orders"])
        term = self.order_filter.get().casefold()
        self.order_table.delete(*self.order_table.get_children())
        orders = sorted(self.workspace.records["orders"], key=lambda row: (
            datetime.strptime(row["date"], DATE_FORMATS[0]) if row.get("date") else datetime.min
        ))
        for row in orders:
            if not term or row["name"].casefold() == term:
                self.order_table.insert("", "end", values=(
                    self._date(row), row["name"], row["quantity"], row.get("price", ""),
                ))

    def generate_inventory_status_report(self, select=True):
        self._stock_report(False)
        if select:
            self.notebook.select(self.pages["Reports"])

    def generate_reorder_levels_report(self):
        self._stock_report(True)

    def _stock_report(self, low_only):
        self.stock_table.delete(*self.stock_table.get_children())
        for item in self.items.values():
            if not low_only or needs_reorder(item):
                self.stock_table.insert("", "end", values=(
                    item["name"], item["category"], item["quantity"], item["reorder_amount"],
                    f"{item['price']:.2f}",
                ))
        title = "Below reorder amount" if low_only else "Inventory status"
        self.report_title.set(f"{title} | {len(self.stock_table.get_children())} products")

    def _build_menu(self):
        bar = tk.Menu(self.root)
        file_menu = tk.Menu(bar, tearoff=False)
        file_menu.add_command(label=self.switch.cget("text"), command=self.switch_mode)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.destroy)
        bar.add_cascade(label="File", menu=file_menu)
        help_menu = tk.Menu(bar, tearoff=False)
        help_menu.add_command(label="Getting started", command=self._help)
        bar.add_cascade(label="Help", menu=help_menu)
        self.root.configure(menu=bar)
        if hasattr(self, "menu"):
            self.menu.destroy()
        self.menu = bar

    def _help(self):
        messagebox.showinfo(
            "Getting started",
            "Use Ctrl+Tab to change pages. In Inventory, double-click a product to fill the form. "
            "Enter a sale or order quantity, then choose Track Sale or Track Order.\n\n"
            "Edits save immediately. PUBLIC examples are local and shareable: use fictional data only. "
            "Stop sharing your screen before returning to PRIVATE.", parent=self.root,
        )

    @staticmethod
    def _table(parent, columns):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse", height=6)
        for name in columns:
            tree.heading(name, text=name)
            tree.column(name, width=210 if name in ("Name", "Website") else 115)
        vertical = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        return tree

    @staticmethod
    def _toolbar(parent, actions):
        bar = ttk.Frame(parent)
        bar.pack(fill="x")
        for label, command in actions:
            ttk.Button(bar, text=label, command=command).pack(side="left", padx=3, pady=4)
        return bar

    def _build_gui(self):
        outer = ttk.Frame(self.root, padding=8)
        outer.pack(fill="both", expand=True)
        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 6))
        self.switch = ttk.Button(header, command=self.switch_mode)
        self.switch.pack(side="right", padx=6)
        self.banner = tk.Label(header, anchor="w", justify="left", font="TkHeadingFont",
                               fg="white", padx=12, pady=8)
        self.banner.pack(side="left", fill="x", expand=True)
        self.status = tk.StringVar(self.root, "PRIVATE | Ready")
        ttk.Label(outer, textvariable=self.status, padding=5).pack(side="bottom", fill="x")
        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(fill="both", expand=True)
        self.notebook.enable_traversal()
        self.pages = {}
        for name in ("Dashboard", "Inventory", "Sales & Orders", "Reports", "Settings"):
            page = ttk.Frame(self.notebook, padding=8)
            self.pages[name] = page
            self.notebook.add(page, text=name)

        dashboard = self.pages["Dashboard"]
        self.summary = tk.StringVar(self.root)
        bar = self._toolbar(dashboard, [("Refresh", self.refresh)])
        ttk.Label(bar, textvariable=self.summary, wraplength=760).pack(side="left", padx=10)
        cards = ttk.Frame(dashboard)
        cards.pack(fill="x", pady=(4, 8))
        self.kpis = []
        for col, name in enumerate(("Products", "Units on hand", "Stock value", "Below reorder",
                                    "Out of stock", "Units sold")):
            cards.columnconfigure(col, weight=1, uniform="kpi")
            card = ttk.LabelFrame(cards, text=name, padding=6)
            card.grid(row=0, column=col, sticky="nsew", padx=3)
            variable = tk.StringVar(self.root)
            self.kpis.append(variable)
            ttk.Label(card, textvariable=variable, font="TkHeadingFont", anchor="center").pack(fill="x")
        self.figure = None
        if Figure is not None:
            self.figure = Figure(figsize=(10, 5), layout="constrained")
            self.canvas = FigureCanvasTkAgg(self.figure, master=dashboard)
            self.canvas.get_tk_widget().pack(fill="both", expand=True)
        else:
            ttk.Label(dashboard, text="Install Matplotlib to view charts. Totals and history are still available.").pack(pady=24)

        self._build_inventory(self.pages["Inventory"])
        history = self.pages["Sales & Orders"]
        self.order_filter = tk.StringVar(self.root)
        sales = ttk.LabelFrame(history, text="Sales", padding=6)
        orders = ttk.LabelFrame(history, text="Order history", padding=6)
        for panel in (sales, orders):
            panel.pack(side="left", fill="both", expand=True, padx=4)
        self.sales_table = self._table(sales, ("Date", "Name", "Category", "Quantity"))
        bar = self._toolbar(orders, [("Show all", self._all_orders)])
        ttk.Label(bar, textvariable=self.order_filter, width=25).pack(side="left", padx=6)
        self.order_table = self._table(orders, ("Date", "Name", "Quantity", "Price"))

        reports = self.pages["Reports"]
        self._toolbar(reports, [
            ("Inventory Status", self.generate_inventory_status_report),
            ("Sales Trends", self.generate_sales_trends_report),
            ("Order History", self.generate_order_history_report),
            ("Reorder Levels", self.generate_reorder_levels_report),
        ])
        self.report_title = tk.StringVar(self.root)
        ttk.Label(reports, textvariable=self.report_title, padding=6).pack(anchor="w")
        self.stock_table = self._table(reports, ("Name", "Category", "Quantity", "Reorder Amount", "Price"))
        self._build_settings(self.pages["Settings"])

    def _all_orders(self):
        self.order_filter.set("")
        self.generate_order_history_report(select=False)

    def _build_inventory(self, page):
        form = ttk.LabelFrame(page, text="Product details | Double-click a row to edit", padding=8)
        form.pack(fill="x")
        self.fields = {}
        for index, (key, label) in enumerate((
            ("name", "Item name"), ("category", "Category"), ("quantity", "Quantity"),
            ("price", "Price"), ("website", "Website"),
            ("reorder_amount", "Reorder Amount"),
        )):
            row, col = divmod(index, 2)
            col *= 2
            form.columnconfigure(col + 1, weight=1)
            ttk.Label(form, text=label).grid(row=row, column=col, sticky="w", padx=6)
            field = ttk.Combobox(form) if key == "category" else ttk.Entry(form)
            field.grid(row=row, column=col + 1, sticky="ew", padx=6, pady=4)
            self.fields[key] = field
        self.entry_item_name = self.fields["name"]
        self.category_combo = self.fields["category"]
        self.entry_item_quantity = self.fields["quantity"]
        self.entry_item_price = self.fields["price"]
        self.entry_item_website = self.fields["website"]
        self.entry_reorder_amount = self.fields["reorder_amount"]
        self._toolbar(page, [
            ("Add Item", self.add_item), ("Update Item", self.update_item),
            ("Remove Item", self.remove_item), ("Open Website", self.open_website),
            ("Search", self.search_inventory), ("Clear Fields", self.clear_results),
        ])
        bar = ttk.Frame(page)
        bar.pack(fill="x", pady=6)
        for name, command in (("Sale", self.track_sale), ("Order", self.track_order)):
            ttk.Label(bar, text=f"{name} quantity").pack(side="left", padx=4)
            field = ttk.Entry(bar, width=10)
            field.pack(side="left", padx=4)
            self.fields[name] = field
            ttk.Button(bar, text=f"Track {name}", command=command).pack(side="left", padx=(3, 18))
        self.entry_sale_quantity = self.fields["Sale"]
        self.entry_order_quantity = self.fields["Order"]
        self.inventory_list = self._table(page, ("Name", "Quantity", "Price", "Website", "Category", "Reorder Amount"))
        self.inventory_list.bind("<Double-1>", self.on_item_double_click)

    def _build_settings(self, page):
        self.theme = tk.StringVar(self.root)
        self.date_format = tk.StringVar(self.root)
        self.budget = tk.StringVar(self.root)
        self.note = tk.StringVar(self.root)
        for row, (label, variable, options) in enumerate((
            ("Theme", self.theme, self.style.theme_names()),
            ("Date format", self.date_format, DATE_FORMATS),
        )):
            ttk.Label(page, text=label).grid(row=row, column=0, sticky="w", pady=8)
            ttk.Combobox(page, textvariable=variable, values=options, state="readonly", width=52).grid(
                row=row, column=1, padx=8, pady=8, sticky="w",
            )
        ttk.Label(page, text="Monthly Expense Budget").grid(row=2, column=0, sticky="w", pady=8)
        ttk.Entry(page, textvariable=self.budget, width=52).grid(
            row=2, column=1, padx=8, pady=8, sticky="w",
        )
        ttk.Label(page, text="Blank disables the budget.").grid(row=2, column=2, sticky="w")
        ttk.Button(page, text="Save settings", command=self.save_settings).grid(
            row=3, column=1, padx=8, pady=8, sticky="w",
        )
        ttk.Label(page, textvariable=self.note, wraplength=700).grid(
            row=4, column=0, columnspan=3, sticky="w", pady=8,
        )

    def run(self):
        self.root.mainloop()


def main():
    try:
        app = InventoryManagement()
        app.run()
    except tk.TclError:
        LOGGER.error("Unable to start the inventory window. Check Tk and display availability.")


if __name__ == "__main__":
    main()
