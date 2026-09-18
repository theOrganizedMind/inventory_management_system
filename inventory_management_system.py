import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText
import json
import logging
import os
import webbrowser
import matplotlib.pyplot as plt
from datetime import datetime
from urllib.parse import urlparse

from postgresql import DatabaseOperationError, execute_non_query, execute_script, fetch_all

# =========================================================================== #
# ================================ INFO ===================================== #
# =========================================================================== #
# Inventory Management System:
# This script manages an inventory system, allowing users to add, remove,
# update, and search for items. It also tracks sales and orders, generates
# reports, and manages inventory levels. Data is stored in PostgreSQL when
# available and falls back to JSON files when database access is unavailable.
# =========================================================================== #
# ================================= TODO ==================================== #
# =========================================================================== #
# TODO: Manage supplier and vendor information, contracts, and performance.
# TODO: Track purchase orders, deliveries, and payments.
# TODO: Generate reports on supplier performance and procurement costs.
# =========================================================================== #

# File to store inventory data
INVENTORY_DATA = "data/inventory.json"
SALES_DATA = "data/sales.json"
ORDERS_DATA = "data/orders.json"
SQL_DIR = "sql_functions"
REORDER_THRESHOLD = 10

LOGGER = logging.getLogger(__name__)


class InventoryManagement:
    """Main inventory management application class."""

    def __init__(self):
        self.inventory_data = INVENTORY_DATA
        self.sales_data = SALES_DATA
        self.orders_data = ORDERS_DATA
        self.sql_enabled = False
        self._fallback_notified = False

        self.root = tk.Tk()
        self.root.title("Inventory Management System")
        self.root.geometry("1050x600")

        self._build_gui()
        self._initialize_storage_backend()
        self.update_inventory_list()
        self.update_category_list()

    def _initialize_storage_backend(self):
        """Try PostgreSQL first; fall back to JSON if unavailable."""
        try:
            self._initialize_sql_schema()
            self.sql_enabled = True
            self._persist_sql_snapshots_to_json()
        except (DatabaseOperationError, OSError, ValueError):
            self._switch_to_json_mode("PostgreSQL is unavailable. Using JSON data files.")

    def _initialize_sql_schema(self):
        """Initialize required SQL tables from schema files."""
        schema_files = [
            "create_vendor_table.sql",
            "create_inventory_table.sql",
            "create_sales_table.sql",
            "create_orders_table.sql",
        ]

        for schema_file in schema_files:
            script_path = os.path.join(SQL_DIR, schema_file)
            if not os.path.exists(script_path):
                raise DatabaseOperationError("Required SQL schema file is missing.")
            try:
                with open(script_path, "r", encoding="utf-8") as file:
                    script = file.read().strip()
            except OSError as exc:
                LOGGER.warning("Failed to read SQL schema file: %s", script_path)
                raise DatabaseOperationError("Unable to load SQL schema files.") from None

            if not script:
                continue
            normalized = script.replace("CREATE TABLE ", "CREATE TABLE IF NOT EXISTS ", 1)
            execute_script(normalized)

    def _switch_to_json_mode(self, user_message=None):
        """Disable SQL mode after a DB error and optionally notify the user once."""
        self.sql_enabled = False
        if user_message and not self._fallback_notified:
            messagebox.showwarning("Database Unavailable", user_message)
            self._fallback_notified = True

    def _safe_int(self, value, default=0):
        """Convert value to int safely with a fallback default."""
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    def _safe_float(self, value, default=0.0):
        """Convert value to float safely with a fallback default."""
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    def load_data(self, file_path):
        """Load and return JSON data from a file path."""
        if not os.path.exists(file_path):
            return []

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                data = json.load(file)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            LOGGER.warning("Failed to load JSON data from %s", file_path)
            return []

    def save_data(self, data, file_path):
        """Save list data to a JSON file path."""
        try:
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, "w", encoding="utf-8") as file:
                json.dump(data, file, indent=4)
        except OSError:
            LOGGER.warning("Failed to save JSON data to %s", file_path)

    def _persist_sql_snapshots_to_json(self):
        """Keep JSON files as best-effort mirrors of SQL-backed data."""
        try:
            inventory_rows = fetch_all(
                """
                SELECT item_id, product_name, quantity, price, COALESCE(website, ''), category
                FROM inventory
                ORDER BY item_id
                """
            )
            sales_rows = fetch_all(
                """
                SELECT sales_id, product_name, sales_date, quantity, category
                FROM sales
                ORDER BY sales_id
                """
            )
            order_rows = fetch_all(
                """
                SELECT order_id, product_name, order_date, quantity, price
                FROM orders
                ORDER BY order_id
                """
            )

            inventory_payload = [
                {
                    "name": row[1],
                    "quantity": int(row[2]),
                    "price": float(row[3]),
                    "website": row[4] or "",
                    "category": row[5],
                }
                for row in inventory_rows
            ]
            sales_payload = [
                {
                    "name": row[1],
                    "date": row[2].strftime("%m-%d-%Y") if row[2] else "",
                    "quantity": int(row[3]),
                    "category": row[4],
                }
                for row in sales_rows
            ]
            orders_payload = [
                {
                    "name": row[1],
                    "date": row[2].strftime("%m-%d-%Y") if row[2] else "",
                    "quantity": int(row[3]),
                    "price": float(row[4]),
                }
                for row in order_rows
            ]

            self.save_data(inventory_payload, self.inventory_data)
            self.save_data(sales_payload, self.sales_data)
            self.save_data(orders_payload, self.orders_data)
        except DatabaseOperationError:
            LOGGER.warning("Failed to mirror SQL data to JSON snapshots.")

    def _read_inventory(self):
        """Read inventory records from SQL or JSON backend."""
        if self.sql_enabled:
            try:
                rows = fetch_all(
                    """
                    SELECT item_id, product_name, quantity, price, COALESCE(website, ''), category
                    FROM inventory
                    ORDER BY item_id
                    """
                )
                return [
                    {
                        "id": int(row[0]),
                        "name": row[1],
                        "quantity": int(row[2]),
                        "price": float(row[3]),
                        "website": row[4] or "",
                        "category": row[5],
                    }
                    for row in rows
                ]
            except DatabaseOperationError:
                self._switch_to_json_mode("Database is unavailable. Continuing with JSON files.")

        data = self.load_data(self.inventory_data)
        result = []
        for index, item in enumerate(data):
            if not isinstance(item, dict):
                continue
            result.append(
                {
                    "id": index,
                    "name": str(item.get("name", "")),
                    "quantity": self._safe_int(item.get("quantity", 0), 0),
                    "price": self._safe_float(item.get("price", 0.0), 0.0),
                    "website": str(item.get("website", "")),
                    "category": str(item.get("category", "")),
                }
            )
        return result

    def _read_sales(self):
        """Read sales records from SQL or JSON backend."""
        if self.sql_enabled:
            try:
                rows = fetch_all(
                    """
                    SELECT sales_id, product_name, sales_date, quantity, category
                    FROM sales
                    ORDER BY sales_id
                    """
                )
                return [
                    {
                        "id": int(row[0]),
                        "name": row[1],
                        "date": row[2].strftime("%m-%d-%Y") if row[2] else "",
                        "quantity": int(row[3]),
                        "category": row[4],
                    }
                    for row in rows
                ]
            except DatabaseOperationError:
                self._switch_to_json_mode("Database is unavailable. Continuing with JSON files.")

        data = self.load_data(self.sales_data)
        result = []
        for index, sale in enumerate(data):
            if not isinstance(sale, dict):
                continue
            result.append(
                {
                    "id": index,
                    "name": str(sale.get("name", "")),
                    "date": str(sale.get("date", "")),
                    "quantity": self._safe_int(sale.get("quantity", 0), 0),
                    "category": str(sale.get("category", "")),
                }
            )
        return result

    def _read_orders(self):
        """Read order records from SQL or JSON backend."""
        if self.sql_enabled:
            try:
                rows = fetch_all(
                    """
                    SELECT order_id, product_name, order_date, quantity, price
                    FROM orders
                    ORDER BY order_id
                    """
                )
                return [
                    {
                        "id": int(row[0]),
                        "name": row[1],
                        "date": row[2].strftime("%m-%d-%Y") if row[2] else "",
                        "quantity": int(row[3]),
                        "price": float(row[4]),
                    }
                    for row in rows
                ]
            except DatabaseOperationError:
                self._switch_to_json_mode("Database is unavailable. Continuing with JSON files.")

        data = self.load_data(self.orders_data)
        result = []
        for index, order in enumerate(data):
            if not isinstance(order, dict):
                continue
            result.append(
                {
                    "id": index,
                    "name": str(order.get("name", "")),
                    "date": str(order.get("date", "")),
                    "quantity": self._safe_int(order.get("quantity", 0), 0),
                    "price": self._safe_float(order.get("price", 0.0), 0.0),
                }
            )
        return result

    def _is_safe_http_url(self, value):
        """Allow only HTTP/HTTPS URLs for opening in browser."""
        parsed = urlparse((value or "").strip())
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)

    def _get_selected_inventory_id(self):
        """Return selected Treeview item identifier as integer."""
        selected_item = self.inventory_list.selection()
        if not selected_item:
            return None
        try:
            return int(selected_item[0])
        except (TypeError, ValueError):
            return None

    def _get_selected_inventory_item(self):
        """Return selected inventory row from current backend."""
        selected_id = self._get_selected_inventory_id()
        if selected_id is None:
            return None
        inventory = self._read_inventory()
        return next((item for item in inventory if int(item["id"]) == selected_id), None)

    def clear_fields(self):
        """Clear all input fields."""
        self.entry_item_name.delete(0, tk.END)
        self.entry_item_quantity.delete(0, tk.END)
        self.entry_item_price.delete(0, tk.END)
        self.entry_item_website.delete(0, tk.END)
        self.entry_sale_quantity.delete(0, tk.END)
        self.entry_order_quantity.delete(0, tk.END)
        self.category_combo.set("")

    def clear_results(self):
        """Reset list filter and clear fields."""
        self.update_inventory_list()
        self.clear_fields()

    def add_item(self):
        """Add a new item to inventory from user input."""
        item_name = self.entry_item_name.get().strip()
        item_quantity = self.entry_item_quantity.get()
        item_price = self.entry_item_price.get()
        item_website = self.entry_item_website.get().strip()
        item_category = self.category_combo.get().strip()

        if item_name and item_quantity and item_price and item_category:
            try:
                item_quantity = int(item_quantity)
                item_price = float(item_price)
            except ValueError:
                messagebox.showwarning(
                    "Input Error",
                    "Quantity must be an integer and price must be a float.",
                )
                return

            if item_quantity < 0 or item_price < 0:
                messagebox.showwarning("Input Error", "Quantity and price must be non-negative.")
                return

            if item_website and not self._is_safe_http_url(item_website):
                messagebox.showwarning("Input Error", "Website URL must use http:// or https://")
                return

            if self.sql_enabled:
                try:
                    execute_non_query(
                        """
                        INSERT INTO inventory (product_name, quantity, price, website, category)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (item_name, item_quantity, item_price, item_website, item_category),
                    )
                    self._persist_sql_snapshots_to_json()
                    messagebox.showinfo("Success", "Item added successfully!")
                    self.clear_fields()
                    self.update_inventory_list()
                    self.update_category_list()
                    return
                except DatabaseOperationError:
                    self._switch_to_json_mode(
                        "Database write failed. Continuing with JSON data files."
                    )

            inventory = self.load_data(self.inventory_data)
            inventory.append(
                {
                    "name": item_name,
                    "quantity": item_quantity,
                    "price": item_price,
                    "website": item_website,
                    "category": item_category,
                }
            )
            self.save_data(inventory, self.inventory_data)
            messagebox.showinfo("Success", "Item added successfully!")
            self.clear_fields()
            self.update_inventory_list()
            self.update_category_list()
        else:
            messagebox.showwarning("Input Error", "All fields are required!")

    def remove_item(self):
        """Remove selected inventory item."""
        selected_id = self._get_selected_inventory_id()
        if selected_id is not None:
            if self.sql_enabled:
                try:
                    match = fetch_all(
                        "SELECT item_id FROM inventory WHERE item_id = %s",
                        (selected_id,),
                    )
                    if not match:
                        messagebox.showwarning("Selection Error", "Selected item was not found.")
                        return

                    execute_non_query("DELETE FROM inventory WHERE item_id = %s", (selected_id,))
                    self._persist_sql_snapshots_to_json()
                    messagebox.showinfo("Success", "Item removed successfully!")
                    self.clear_fields()
                    self.update_inventory_list()
                    self.update_category_list()
                    return
                except DatabaseOperationError:
                    self._switch_to_json_mode(
                        "Database write failed. Continuing with JSON data files."
                    )

            inventory = self.load_data(self.inventory_data)
            if selected_id < 0 or selected_id >= len(inventory):
                messagebox.showwarning("Selection Error", "Selected item was not found.")
                return
            del inventory[selected_id]
            self.save_data(inventory, self.inventory_data)
            messagebox.showinfo("Success", "Item removed successfully!")
            self.clear_fields()
            self.update_inventory_list()
            self.update_category_list()
        else:
            messagebox.showwarning("Selection Error", "No item selected!")

    def update_item(self):
        """Update selected inventory item with current input values."""
        selected_id = self._get_selected_inventory_id()
        if selected_id is not None:
            item_name = self.entry_item_name.get().strip()
            item_quantity = self.entry_item_quantity.get()
            item_price = self.entry_item_price.get()
            item_website = self.entry_item_website.get().strip()
            item_category = self.category_combo.get().strip()

            if item_name and item_quantity and item_price and item_category:
                try:
                    item_quantity = int(item_quantity)
                    item_price = float(item_price)
                except ValueError:
                    messagebox.showwarning(
                        "Input Error",
                        "Quantity must be an integer and price must be a float.",
                    )
                    return

                if item_quantity < 0 or item_price < 0:
                    messagebox.showwarning("Input Error", "Quantity and price must be non-negative.")
                    return

                if item_website and not self._is_safe_http_url(item_website):
                    messagebox.showwarning("Input Error", "Website URL must use http:// or https://")
                    return

                if self.sql_enabled:
                    try:
                        match = fetch_all(
                            "SELECT item_id FROM inventory WHERE item_id = %s",
                            (selected_id,),
                        )
                        if not match:
                            messagebox.showwarning(
                                "Selection Error", "Selected item was not found."
                            )
                            return

                        execute_non_query(
                            """
                            UPDATE inventory
                            SET product_name = %s, quantity = %s, price = %s, website = %s, category = %s
                            WHERE item_id = %s
                            """,
                            (
                                item_name,
                                item_quantity,
                                item_price,
                                item_website,
                                item_category,
                                selected_id,
                            ),
                        )
                        self._persist_sql_snapshots_to_json()
                        messagebox.showinfo("Success", "Item updated successfully!")
                        self.clear_fields()
                        self.update_inventory_list()
                        self.update_category_list()
                        return
                    except DatabaseOperationError:
                        self._switch_to_json_mode(
                            "Database write failed. Continuing with JSON data files."
                        )

                inventory = self.load_data(self.inventory_data)
                if selected_id < 0 or selected_id >= len(inventory):
                    messagebox.showwarning("Selection Error", "Selected item was not found.")
                    return

                inventory[selected_id] = {
                    "name": item_name,
                    "quantity": item_quantity,
                    "price": item_price,
                    "website": item_website,
                    "category": item_category,
                }
                self.save_data(inventory, self.inventory_data)
                messagebox.showinfo("Success", "Item updated successfully!")
                self.clear_fields()
                self.update_inventory_list()
                self.update_category_list()
            else:
                messagebox.showwarning("Input Error", "All fields are required!")
        else:
            messagebox.showwarning("Selection Error", "No item selected!")

    def update_inventory_list(self, search_term=""):
        """Refresh table rows, optionally filtered by search term."""
        inventory = self._read_inventory()
        self.inventory_list.delete(*self.inventory_list.get_children())
        search_term = search_term.lower()
        for item in inventory:
            if search_term in item["name"].lower() or search_term in item["category"].lower():
                self.inventory_list.insert(
                    "",
                    "end",
                    iid=int(item["id"]),
                    values=(
                        item["name"],
                        item["quantity"],
                        item["price"],
                        item["website"],
                        item["category"],
                    ),
                )

    def update_category_list(self):
        """Refresh category combobox values from inventory."""
        inventory = self._read_inventory()
        categories = sorted(set(item["category"] for item in inventory if item["category"]))
        self.category_combo["values"] = categories

    def search_inventory(self):
        """Search inventory by item name or category field."""
        search_term = self.entry_item_name.get() or self.category_combo.get()
        self.update_inventory_list(search_term)

    def on_item_double_click(self, _event):
        """Load selected inventory item into input widgets."""
        item = self._get_selected_inventory_item()
        if item:
            self.entry_item_name.delete(0, tk.END)
            self.entry_item_name.insert(0, item["name"])
            self.entry_item_quantity.delete(0, tk.END)
            self.entry_item_quantity.insert(0, item["quantity"])
            self.entry_item_price.delete(0, tk.END)
            self.entry_item_price.insert(0, item["price"])
            self.entry_item_website.delete(0, tk.END)
            self.entry_item_website.insert(0, item["website"])
            self.category_combo.set(item["category"])

    def open_website(self):
        """Open website URL for selected item."""
        item = self._get_selected_inventory_item()
        if item:
            url = item.get("website", "").strip()
            if not self._is_safe_http_url(url):
                messagebox.showwarning(
                    "Website Error",
                    "Selected item does not have a valid http/https website URL.",
                )
                return
            try:
                webbrowser.open(url)
            except webbrowser.Error:
                messagebox.showwarning("Website Error", "Unable to open the selected website.")
        else:
            messagebox.showwarning("Selection Error", "No item selected!")

    def track_sale(self):
        """Track a sale and decrement matching inventory quantity."""
        item_name = self.entry_item_name.get().strip()
        sale_quantity = self.entry_sale_quantity.get()
        item_category = self.category_combo.get().strip()

        if item_name and sale_quantity and item_category:
            try:
                sale_quantity = int(sale_quantity)
            except ValueError:
                messagebox.showwarning("Input Error", "Sale quantity must be an integer.")
                return

            if sale_quantity <= 0:
                messagebox.showwarning("Input Error", "Sale quantity must be greater than zero.")
                return

            if self.sql_enabled:
                try:
                    rows = fetch_all(
                        """
                        SELECT item_id, quantity
                        FROM inventory
                        WHERE LOWER(product_name) = LOWER(%s)
                        ORDER BY item_id
                        LIMIT 1
                        """,
                        (item_name,),
                    )
                    if not rows:
                        messagebox.showwarning("Item Error", "Item not found in inventory.")
                        return

                    item_id, current_quantity = int(rows[0][0]), int(rows[0][1])
                    if current_quantity < sale_quantity:
                        messagebox.showwarning("Stock Error", "Not enough stock available.")
                        return

                    execute_non_query(
                        "UPDATE inventory SET quantity = quantity - %s WHERE item_id = %s",
                        (sale_quantity, item_id),
                    )
                    execute_non_query(
                        """
                        INSERT INTO sales (product_name, quantity, category)
                        VALUES (%s, %s, %s)
                        """,
                        (item_name, sale_quantity, item_category),
                    )
                    self._persist_sql_snapshots_to_json()
                    messagebox.showinfo("Success", "Sale tracked successfully!")
                    self.clear_fields()
                    self.update_inventory_list()
                    return
                except DatabaseOperationError:
                    self._switch_to_json_mode(
                        "Database write failed. Continuing with JSON data files."
                    )

            inventory = self.load_data(self.inventory_data)
            for item in inventory:
                if not isinstance(item, dict):
                    continue
                if str(item.get("name", "")).strip() == item_name:
                    current_quantity = self._safe_int(item.get("quantity", 0), 0)
                    if current_quantity >= sale_quantity:
                        item["quantity"] = current_quantity - sale_quantity
                        self.save_data(inventory, self.inventory_data)
                        sales = self.load_data(self.sales_data)
                        sales.append(
                            {
                                "name": item_name,
                                "date": datetime.now().strftime("%m-%d-%Y"),
                                "quantity": sale_quantity,
                                "category": item_category,
                            }
                        )
                        self.save_data(sales, self.sales_data)
                        messagebox.showinfo("Success", "Sale tracked successfully!")
                        self.clear_fields()
                        self.update_inventory_list()
                        return

                    messagebox.showwarning("Stock Error", "Not enough stock available.")
                    return

            messagebox.showwarning("Item Error", "Item not found in inventory.")
        else:
            messagebox.showwarning("Input Error", "All fields are required!")

    def track_order(self):
        """Track an incoming order and increment inventory quantity."""
        item_name = self.entry_item_name.get().strip()
        order_quantity = self.entry_order_quantity.get()
        order_date_text = datetime.now().strftime("%m-%d-%Y")
        order_date_db = datetime.now().date()

        if item_name and order_quantity:
            try:
                order_quantity = int(order_quantity)
            except ValueError:
                messagebox.showwarning("Input Error", "Order quantity must be an integer.")
                return

            if order_quantity <= 0:
                messagebox.showwarning("Input Error", "Order quantity must be greater than zero.")
                return

            if self.sql_enabled:
                try:
                    rows = fetch_all(
                        """
                        SELECT item_id, price
                        FROM inventory
                        WHERE LOWER(product_name) = LOWER(%s)
                        ORDER BY item_id
                        LIMIT 1
                        """,
                        (item_name,),
                    )
                    if not rows:
                        messagebox.showwarning("Item Error", "Item not found in inventory.")
                        return

                    item_id, item_price = int(rows[0][0]), float(rows[0][1])
                    execute_non_query(
                        "UPDATE inventory SET quantity = quantity + %s WHERE item_id = %s",
                        (order_quantity, item_id),
                    )
                    execute_non_query(
                        """
                        INSERT INTO orders (vendor_id, product_name, order_date, quantity, price)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (None, item_name, order_date_db, order_quantity, item_price),
                    )
                    self._persist_sql_snapshots_to_json()
                    messagebox.showinfo("Success", "Order tracked successfully!")
                    self.entry_order_quantity.delete(0, tk.END)
                    self.update_inventory_list()
                    return
                except DatabaseOperationError:
                    self._switch_to_json_mode(
                        "Database write failed. Continuing with JSON data files."
                    )

            inventory = self.load_data(self.inventory_data)
            for item in inventory:
                if not isinstance(item, dict):
                    continue
                if str(item.get("name", "")).strip() == item_name:
                    item["quantity"] = self._safe_int(item.get("quantity", 0), 0) + order_quantity
                    self.save_data(inventory, self.inventory_data)
                    orders = self.load_data(self.orders_data)
                    orders.append(
                        {
                            "name": item_name,
                            "quantity": order_quantity,
                            "date": order_date_text,
                            "price": self._safe_float(item.get("price", 0.0), 0.0),
                        }
                    )
                    self.save_data(orders, self.orders_data)
                    messagebox.showinfo("Success", "Order tracked successfully!")
                    self.entry_order_quantity.delete(0, tk.END)
                    self.update_inventory_list()
                    return

            messagebox.showwarning("Item Error", "Item not found in inventory.")
        else:
            messagebox.showwarning("Input Error", "All fields are required!")

    def generate_inventory_status_report(self):
        """Show inventory status report in a pop-up window."""
        inventory = self._read_inventory()
        report = ""
        for item in inventory:
            report += f"Name: {item['name']}, Quantity: {item['quantity']}, Price: {item['price']}\n"

        report_window = tk.Toplevel(self.root)
        report_window.title("Inventory Status Report")
        report_window.geometry("400x300")

        report_text = ScrolledText(report_window, wrap=tk.WORD)
        report_text.pack(expand=True, fill=tk.BOTH)
        report_text.insert(tk.END, report)
        report_text.config(state=tk.DISABLED)

    def generate_sales_trends_report(self):
        """Show sales trends grouped by category in a bar chart."""
        sales = self._read_sales()
        if not sales:
            messagebox.showinfo("Sales Trends", "No sales data available.")
            return

        sales_dict = {}
        for sale in sales:
            if sale["category"] in sales_dict:
                sales_dict[sale["category"]] += sale["quantity"]
            else:
                sales_dict[sale["category"]] = sale["quantity"]

        items_category = list(sales_dict.keys())
        quantities = list(sales_dict.values())

        plt.bar(items_category, quantities)
        plt.xlabel("Items")
        plt.ylabel("Quantities Sold")
        plt.title("Sales Trends Report")
        plt.show()

    def generate_order_history_report(self):
        """Show full or filtered order history sorted by date."""
        orders = self._read_orders()
        item_name = self.entry_item_name.get().strip()

        for order in orders:
            try:
                order["date"] = datetime.strptime(order["date"], "%m-%d-%Y")
            except (TypeError, ValueError):
                order["date"] = datetime.min

        orders.sort(key=lambda x: x["date"])

        if item_name:
            orders = [order for order in orders if order["name"].lower() == item_name.lower()]

        for order in orders:
            order["date"] = order["date"].strftime("%m-%d-%Y")

        report = ""
        for order in orders:
            report += f"Date: {order['date']}, Name: {order['name']}, Quantity: {order['quantity']}\n"

        report_window = tk.Toplevel(self.root)
        report_window.title("Order History Report")
        report_window.geometry("400x300")

        report_text = ScrolledText(report_window, wrap=tk.WORD)
        report_text.pack(expand=True, fill=tk.BOTH)
        report_text.insert(tk.END, report)
        report_text.config(state=tk.DISABLED)

    def generate_reorder_levels_report(self):
        """Show items below reorder threshold in a pop-up window."""
        inventory = self._read_inventory()
        report = ""
        for item in inventory:
            if item["quantity"] < REORDER_THRESHOLD:
                report += f"Name: {item['name']}, Quantity: {item['quantity']}\n"

        report_window = tk.Toplevel(self.root)
        report_window.title("Reorder Levels Report")
        report_window.geometry("400x300")

        report_text = ScrolledText(report_window, wrap=tk.WORD)
        report_text.pack(expand=True, fill=tk.BOTH)
        report_text.insert(tk.END, report)
        report_text.config(state=tk.DISABLED)

    def _build_gui(self):
        """Build and wire all GUI components."""
        tk.Label(self.root, text="Item Name:").grid(row=0, column=0, padx=2, pady=5, sticky="e")
        self.entry_item_name = tk.Entry(self.root, width=30)
        self.entry_item_name.grid(row=0, column=1, padx=2, pady=5)

        tk.Label(self.root, text="Quantity:").grid(row=1, column=0, padx=2, pady=5, sticky="e")
        self.entry_item_quantity = tk.Entry(self.root, width=30)
        self.entry_item_quantity.grid(row=1, column=1, padx=2, pady=5)

        tk.Label(self.root, text="Price:").grid(row=2, column=0, padx=2, pady=5, sticky="e")
        self.entry_item_price = tk.Entry(self.root, width=30)
        self.entry_item_price.grid(row=2, column=1, padx=2, pady=5)

        tk.Label(self.root, text="Website:").grid(row=3, column=0, padx=2, pady=5, sticky="e")
        self.entry_item_website = tk.Entry(self.root, width=30)
        self.entry_item_website.grid(row=3, column=1, padx=2, pady=5)

        tk.Label(self.root, text="Sale Quantity:").grid(row=4, column=0, padx=2, pady=5, sticky="e")
        self.entry_sale_quantity = tk.Entry(self.root, width=30)
        self.entry_sale_quantity.grid(row=4, column=1, padx=2, pady=5)

        tk.Label(self.root, text="Order Quantity:").grid(row=5, column=0, padx=2, pady=5, sticky="e")
        self.entry_order_quantity = tk.Entry(self.root, width=30)
        self.entry_order_quantity.grid(row=5, column=1, padx=2, pady=5)

        tk.Label(self.root, text="Category:").grid(row=6, column=0, padx=2, pady=5, sticky="e")
        self.category_combo = ttk.Combobox(self.root, width=30)
        self.category_combo.grid(row=6, column=1, padx=2, pady=5)

        tk.Button(self.root, width=15, text="Add Item", command=self.add_item).grid(
            row=0, column=2, padx=2, pady=5, sticky="w"
        )
        tk.Button(self.root, width=15, text="Remove Item", command=self.remove_item).grid(
            row=1, column=2, padx=2, pady=5, sticky="w"
        )
        tk.Button(self.root, width=15, text="Update Item", command=self.update_item).grid(
            row=2, column=2, padx=2, pady=5, sticky="w"
        )
        tk.Button(self.root, width=15, text="Open Website", command=self.open_website).grid(
            row=3, column=2, padx=2, pady=5, sticky="w"
        )
        tk.Button(self.root, width=15, text="Track Sale", command=self.track_sale).grid(
            row=4, column=2, padx=2, pady=5, sticky="w"
        )
        tk.Button(self.root, width=15, text="Track Order", command=self.track_order).grid(
            row=5, column=2, padx=2, pady=5, sticky="w"
        )
        tk.Button(self.root, width=15, text="Search", command=self.search_inventory).grid(
            row=6, column=2, padx=2, pady=5, sticky="w"
        )
        tk.Button(self.root, width=15, text="Clear Fields", command=self.clear_results).grid(
            row=7, column=2, padx=2, pady=5, sticky="w"
        )

        self.inventory_list = ttk.Treeview(
            self.root,
            columns=("Name", "Quantity", "Price", "Website", "Category"),
            show="headings",
        )
        self.inventory_list.heading("Name", text="Name")
        self.inventory_list.heading("Quantity", text="Quantity")
        self.inventory_list.heading("Price", text="Price")
        self.inventory_list.heading("Website", text="Website")
        self.inventory_list.heading("Category", text="Category")
        self.inventory_list.grid(row=8, column=0, columnspan=3, padx=10, pady=10, sticky="nsew")
        self.inventory_list.bind("<Double-1>", self.on_item_double_click)

        tk.Button(
            self.root,
            text="Inventory Status Report",
            command=self.generate_inventory_status_report,
        ).grid(row=9, column=0, padx=2, pady=2)
        tk.Button(
            self.root,
            text="Sales Trends Report",
            command=self.generate_sales_trends_report,
        ).grid(row=9, column=1, padx=2, pady=2)
        tk.Button(
            self.root,
            text="Order History Report",
            command=self.generate_order_history_report,
        ).grid(row=9, column=2, padx=2, pady=2)
        tk.Button(
            self.root,
            text="Reorder Levels Report",
            command=self.generate_reorder_levels_report,
        ).grid(row=10, column=1, padx=2, pady=2)

    def run(self):
        """Start the tkinter event loop."""
        self.root.mainloop()


def main():
    app = InventoryManagement()
    app.run()


if __name__ == "__main__":
    main()
