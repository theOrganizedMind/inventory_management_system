import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText
import json
import os
import webbrowser
import matplotlib.pyplot as plt
from datetime import datetime

# =========================================================================== #
# ================================ INFO ===================================== #
# =========================================================================== #
# Inventory Management System:
# This script manages an inventory system, allowing users to add, remove,
# update, and search for items. It also tracks sales and orders, generates
# reports, and manages inventory levels. The data is stored in JSON files.
# =========================================================================== #
# ================================= TODO ==================================== #
# =========================================================================== #
# TODO: Add SQL database to keep Inventory, Sales, and Orders Data.
# TODO: Manage supplier and vendor information, contracts, and performance.
# TODO: Track purchase orders, deliveries, and payments.
# TODO: Generate reports on supplier performance and procurement costs.
# =========================================================================== #

# File to store inventory data
INVENTORY_DATA = "data/inventory.json"
SALES_DATA = "data/sales.json"
ORDERS_DATA = "data/orders.json"


class InventoryManagement:
    """Main inventory management application class."""

    def __init__(self):
        self.inventory_data = INVENTORY_DATA
        self.sales_data = SALES_DATA
        self.orders_data = ORDERS_DATA

        self.root = tk.Tk()
        self.root.title("Inventory Management System")
        self.root.geometry("1050x600")

        self._build_gui()
        self.update_inventory_list()
        self.update_category_list()

    def load_data(self, file_path):
        """Load and return JSON data from a file path."""
        if os.path.exists(file_path):
            with open(file_path, "r") as file:
                return json.load(file)
        return []

    def save_data(self, data, file_path):
        """Save list data to a JSON file path."""
        with open(file_path, "w") as file:
            json.dump(data, file, indent=4)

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
        item_name = self.entry_item_name.get()
        item_quantity = self.entry_item_quantity.get()
        item_price = self.entry_item_price.get()
        item_website = self.entry_item_website.get()
        item_category = self.category_combo.get()

        if item_name and item_quantity and item_price:
            try:
                item_quantity = int(item_quantity)
                item_price = float(item_price)
            except ValueError:
                messagebox.showwarning(
                    "Input Error",
                    "Quantity must be an integer and price must be a float.",
                )
                return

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
        selected_item = self.inventory_list.selection()
        if selected_item:
            item_index = int(selected_item[0])
            inventory = self.load_data(self.inventory_data)
            del inventory[item_index]
            self.save_data(inventory, self.inventory_data)
            messagebox.showinfo("Success", "Item removed successfully!")
            self.clear_fields()
            self.update_inventory_list()
            self.update_category_list()
        else:
            messagebox.showwarning("Selection Error", "No item selected!")

    def update_item(self):
        """Update selected inventory item with current input values."""
        selected_item = self.inventory_list.selection()
        if selected_item:
            item_index = int(selected_item[0])
            item_name = self.entry_item_name.get()
            item_quantity = self.entry_item_quantity.get()
            item_price = self.entry_item_price.get()
            item_website = self.entry_item_website.get()
            item_category = self.category_combo.get()

            if item_name and item_quantity and item_price and item_website:
                try:
                    item_quantity = int(item_quantity)
                    item_price = float(item_price)
                except ValueError:
                    messagebox.showwarning(
                        "Input Error",
                        "Quantity must be an integer and price must be a float.",
                    )
                    return

                inventory = self.load_data(self.inventory_data)
                inventory[item_index] = {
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
        inventory = self.load_data(self.inventory_data)
        self.inventory_list.delete(*self.inventory_list.get_children())
        search_term = search_term.lower()
        for index, item in enumerate(inventory):
            if search_term in item["name"].lower() or search_term in item["category"].lower():
                self.inventory_list.insert(
                    "",
                    "end",
                    iid=index,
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
        inventory = self.load_data(self.inventory_data)
        categories = sorted(set(item["category"] for item in inventory if item["category"]))
        self.category_combo["values"] = categories

    def search_inventory(self):
        """Search inventory by item name or category field."""
        search_term = self.entry_item_name.get() or self.category_combo.get()
        self.update_inventory_list(search_term)

    def on_item_double_click(self, _event):
        """Load selected inventory item into input widgets."""
        selected_item = self.inventory_list.selection()
        if selected_item:
            item_index = int(selected_item[0])
            inventory = self.load_data(self.inventory_data)
            item = inventory[item_index]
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
        selected_item = self.inventory_list.selection()
        if selected_item:
            item_index = int(selected_item[0])
            inventory = self.load_data(self.inventory_data)
            item = inventory[item_index]
            webbrowser.open(item["website"])
        else:
            messagebox.showwarning("Selection Error", "No item selected!")

    def track_sale(self):
        """Track a sale and decrement matching inventory quantity."""
        item_name = self.entry_item_name.get()
        sale_quantity = self.entry_sale_quantity.get()
        item_category = self.category_combo.get()

        if item_name and sale_quantity and item_category:
            try:
                sale_quantity = int(sale_quantity)
            except ValueError:
                messagebox.showwarning("Input Error", "Sale quantity must be an integer.")
                return

            inventory = self.load_data(self.inventory_data)
            for item in inventory:
                if item["name"] == item_name:
                    if item["quantity"] >= sale_quantity:
                        item["quantity"] -= sale_quantity
                        self.save_data(inventory, self.inventory_data)
                        sales = self.load_data(self.sales_data)
                        sales.append(
                            {
                                "name": item_name,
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
        item_name = self.entry_item_name.get()
        order_quantity = self.entry_order_quantity.get()
        order_date = datetime.now().strftime("%m-%d-%Y")

        if item_name and order_quantity:
            try:
                order_quantity = int(order_quantity)
            except ValueError:
                messagebox.showwarning("Input Error", "Order quantity must be an integer.")
                return

            inventory = self.load_data(self.inventory_data)
            for item in inventory:
                if item["name"] == item_name:
                    item["quantity"] += order_quantity
                    self.save_data(inventory, self.inventory_data)
                    orders = self.load_data(self.orders_data)
                    orders.append(
                        {
                            "name": item_name,
                            "quantity": order_quantity,
                            "date": order_date,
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
        inventory = self.load_data(self.inventory_data)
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
        sales = self.load_data(self.sales_data)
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
        orders = self.load_data(self.orders_data)
        item_name = self.entry_item_name.get()

        for order in orders:
            order["date"] = datetime.strptime(order["date"], "%m-%d-%Y")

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
        inventory = self.load_data(self.inventory_data)
        report = ""
        for item in inventory:
            if item["quantity"] < 10:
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
