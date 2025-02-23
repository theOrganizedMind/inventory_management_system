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
# TODO: 
# =========================================================================== #

# File to store inventory data
INVENTORY_DATA = "data/inventory.json"
SALES_DATA = "data/sales.json"
ORDERS_DATA = "data/orders.json"


# Load data from file
def load_data(file_path):
    """
    Load data from a JSON file.

    Parameters:
    file_path (str): The path to the JSON file.

    Returns:
    list: The data loaded from the file, or an empty list if the file does
    not exist.
    """
    if os.path.exists(file_path):
        with open(file_path, 'r') as file:
            return json.load(file)
    return []


# Save data to file
def save_data(data, file_path):
    """
    Save data to a JSON file.

    Parameters:
    data (list): The data to save.
    file_path (str): The path to the JSON file.
    """
    with open(file_path, 'w') as file:
        json.dump(data, file, indent=4)


def clear_fields():
    """
    Clear all input fields.
    """
    entry_item_name.delete(0, tk.END)
    entry_item_quantity.delete(0, tk.END)
    entry_item_price.delete(0, tk.END)
    entry_item_website.delete(0, tk.END)
    entry_sale_quantity.delete(0, tk.END)
    entry_order_quantity.delete(0, tk.END)
    category_combo.set('')


def clear_results():
    """
    Clear the search results and reset the inventory list.
    """
    update_inventory_list()
    clear_fields()


# Add item to inventory
def add_item():
    """
    Add a new item to the inventory.

    This function retrieves the item details from the input fields, 
    validates them, and adds the item to the inventory. 
    It then updates the inventory list and category list.
    """
    item_name = entry_item_name.get()
    item_quantity = entry_item_quantity.get()
    item_price = entry_item_price.get()
    item_website = entry_item_website.get()
    item_category = category_combo.get()

    if item_name and item_quantity and item_price:
        try:
            item_quantity = int(item_quantity)
            item_price = float(item_price)
        except ValueError:
            messagebox.showwarning("Input Error", 
                                   "Quantity must be an integer and price must be a float.")
            return

        inventory = load_data(INVENTORY_DATA)
        inventory.append({
            "name": item_name,
            "quantity": item_quantity,
            "price": item_price,
            "website": item_website,
            "category": item_category
        })
        save_data(inventory, INVENTORY_DATA)
        messagebox.showinfo("Success", "Item added successfully!")
        clear_fields()
        update_inventory_list()
        update_category_list()
    else:
        messagebox.showwarning("Input Error", "All fields are required!")


# Remove item from inventory
def remove_item():
    """
    Remove the selected item from the inventory.

    This function removes the selected item from the inventory and
    updates the inventory list and category list.
    """
    selected_item = inventory_list.selection()
    if selected_item:
        item_index = int(selected_item[0])
        inventory = load_data(INVENTORY_DATA)
        del inventory[item_index]
        save_data(inventory, INVENTORY_DATA)
        messagebox.showinfo("Success", "Item removed successfully!")
        clear_fields()
        update_inventory_list()
        update_category_list()
    else:
        messagebox.showwarning("Selection Error", "No item selected!")


# Update item in inventory
def update_item():
    """
    Update the selected item in the inventory.

    This function retrieves the updated item details from the input fields, 
    validates them, and updates the selected item in the inventory. 
    It then updates the inventory list and category list.
    """
    selected_item = inventory_list.selection()
    if selected_item:
        item_index = int(selected_item[0])
        item_name = entry_item_name.get()
        item_quantity = entry_item_quantity.get()
        item_price = entry_item_price.get()
        item_website = entry_item_website.get()
        item_category = category_combo.get()

        if item_name and item_quantity and item_price and item_website:
            try:
                item_quantity = int(item_quantity)
                item_price = float(item_price)
            except ValueError:
                messagebox.showwarning("Input Error", 
                                       "Quantity must be an integer and price must be a float.")
                return

            inventory = load_data(INVENTORY_DATA)
            inventory[item_index] = {
                "name": item_name,
                "quantity": item_quantity,
                "price": item_price,
                "website": item_website,
                "category": item_category
            }
            save_data(inventory, INVENTORY_DATA)
            messagebox.showinfo("Success", "Item updated successfully!")
            clear_fields()
            update_inventory_list()
            update_category_list()
        else:
            messagebox.showwarning("Input Error", "All fields are required!")
    else:
        messagebox.showwarning("Selection Error", "No item selected!")


# Update inventory list display
def update_inventory_list(search_term=""):
    """
    Update the inventory list display.

    This function updates the inventory list display based on the search term.

    Parameters:
    search_term (str): The search term to filter the inventory list.
    """
    inventory = load_data(INVENTORY_DATA)
    inventory_list.delete(*inventory_list.get_children())
    for index, item in enumerate(inventory):
        if search_term.lower() in item["name"].lower() or search_term.lower() in item["category"].lower():
            inventory_list.insert("", "end", iid=index, values=(item["name"], 
                                    item["quantity"], item["price"], 
                                    item["website"], item["category"]))
            

# Update category list display
def update_category_list():
    """
    Update the category list display.

    This function updates the category list display based on the inventory data.
    """
    inventory = load_data(INVENTORY_DATA)
    categories = sorted(set(item["category"] for item in inventory if item["category"]))
    category_combo["values"] = categories


# Search inventory
def search_inventory():
    """
    Search the inventory based on the item name or category.

    This function retrieves the search term from the item name input field 
    or category and updates the inventory list.
    """
    search_term = entry_item_name.get() or category_combo.get()
    update_inventory_list(search_term)


# Handle double-click event on inventory list
def on_item_double_click(event):
    """
    Handle the double-click event on the inventory list.

    This function retrieves the details of the selected item and populates 
    the input fields with the item details.

    Parameters:
    event (Event): The event object.
    """
    selected_item = inventory_list.selection()
    if selected_item:
        item_index = int(selected_item[0])
        inventory = load_data(INVENTORY_DATA)
        item = inventory[item_index]
        entry_item_name.delete(0, tk.END)
        entry_item_name.insert(0, item["name"])
        entry_item_quantity.delete(0, tk.END)
        entry_item_quantity.insert(0, item["quantity"])
        entry_item_price.delete(0, tk.END)
        entry_item_price.insert(0, item["price"])
        entry_item_website.delete(0, tk.END)
        entry_item_website.insert(0, item["website"])
        category_combo.set(item["category"])


# Open website in web browser
def open_website():
    """
    Open the website of the selected item in a web browser.

    This function retrieves the website URL of the selected item 
    and opens it in a web browser.
    """
    selected_item = inventory_list.selection()
    if selected_item:
        item_index = int(selected_item[0])
        inventory = load_data(INVENTORY_DATA)
        item = inventory[item_index]
        webbrowser.open(item["website"])
    else:
        messagebox.showwarning("Selection Error", "No item selected!")


# Track sales
def track_sale():
    """
    Track the sale of an item.

    This function retrieves the sale details from the input fields, 
    validates them, and updates the inventory and sales data. 
    It then updates the inventory list.
    """
    item_name = entry_item_name.get()
    sale_quantity = entry_sale_quantity.get()
    item_category = category_combo.get()

    if item_name and sale_quantity and item_category:
        try:
            sale_quantity = int(sale_quantity)
        except ValueError:
            messagebox.showwarning("Input Error", 
                                   "Sale quantity must be an integer.")
            return

        inventory = load_data(INVENTORY_DATA)
        for item in inventory:
            if item["name"] == item_name:
                if item["quantity"] >= sale_quantity:
                    item["quantity"] -= sale_quantity
                    save_data(inventory, INVENTORY_DATA)
                    sales = load_data(SALES_DATA)
                    sales.append({
                        "name": item_name,
                        "quantity": sale_quantity,
                        "category": item_category,
                    })
                    save_data(sales, SALES_DATA)
                    messagebox.showinfo("Success", "Sale tracked successfully!")
                    clear_fields()
                    update_inventory_list()
                    return
                else:
                    messagebox.showwarning("Stock Error", 
                                           "Not enough stock available.")
                    return
        messagebox.showwarning("Item Error", "Item not found in inventory.")
    else:
        messagebox.showwarning("Input Error", "All fields are required!")


# Track orders
def track_order():
    """
    Track the order of an item.

    This function retrieves the order details from the input fields, 
    validates them, and updates the inventory and orders data. 
    It then updates the inventory list.
    """
    item_name = entry_item_name.get()
    order_quantity = entry_order_quantity.get()
    order_date = datetime.now().strftime("%m-%d-%Y")

    if item_name and order_quantity:
        try:
            order_quantity = int(order_quantity)
        except ValueError:
            messagebox.showwarning("Input Error", 
                                   "Order quantity must be an integer.")
            return

        inventory = load_data(INVENTORY_DATA)
        for item in inventory:
            if item["name"] == item_name:
                item["quantity"] += order_quantity
                save_data(inventory, INVENTORY_DATA)
                orders = load_data(ORDERS_DATA)
                orders.append({
                    "name": item_name,
                    "quantity": order_quantity,
                    "date": order_date
                })
                save_data(orders, ORDERS_DATA)
                messagebox.showinfo("Success", "Order tracked successfully!")
                entry_order_quantity.delete(0, tk.END)
                update_inventory_list()
                return
        messagebox.showwarning("Item Error", "Item not found in inventory.")
    else:
        messagebox.showwarning("Input Error", "All fields are required!")


# Generate inventory status report
def generate_inventory_status_report():
    """
    Generate an inventory status report.

    This function generates a report of the current inventory status and 
    displays it in a new window.
    """
    inventory = load_data(INVENTORY_DATA)
    report = ""
    for item in inventory:
        report += f"Name: {item['name']}, Quantity: {item['quantity']}, Price: {item['price']}\n"
    
    # Create a new top-level window
    report_window = tk.Toplevel(root)
    report_window.title("Inventory Status Report")
    report_window.geometry("400x300")

    # Create a ScrolledText widget
    report_text = ScrolledText(report_window, wrap=tk.WORD)
    report_text.pack(expand=True, fill=tk.BOTH)
    report_text.insert(tk.END, report)
    report_text.config(state=tk.DISABLED)


# Generate sales trends report
def generate_sales_trends_report():
    """
    Generate a sales trends report.

    This function generates a report of the sales trends and 
    displays it in a bar chart.
    """
    sales = load_data(SALES_DATA)
    sales_dict = {}
    for sale in sales:
        if sale["category"] in sales_dict:
            sales_dict[sale["category"]] += sale["quantity"]
        else:
            sales_dict[sale["category"]] = sale["quantity"]

    items_category = list(sales_dict.keys())
    quantities = list(sales_dict.values())

    plt.bar(items_category, quantities)
    plt.xlabel('Items')
    plt.ylabel('Quantities Sold')
    plt.title('Sales Trends Report')
    plt.show()


# Generate order history report
def generate_order_history_report():
    """
    Generate an order history report.

    This function generates a report of the order history, sorted by date 
    in ascending order, and displays it in a new window. If the item name 
    field has a value, only show the order history for that item; otherwise, 
    show all order history.
    """
    orders = load_data(ORDERS_DATA)
    item_name = entry_item_name.get()

    # Convert date strings to datetime objects for sorting
    for order in orders:
        order["date"] = datetime.strptime(order["date"], "%m-%d-%Y")

    # Sort orders by date in ascending order
    orders.sort(key=lambda x: x["date"])

    # Filter orders by item name if provided
    if item_name:
        orders = [order for order in orders if order["name"].lower() == item_name.lower()]

    # Convert datetime objects back to date strings for display
    for order in orders:
        order["date"] = order["date"].strftime("%m-%d-%Y")

    report = ""
    for order in orders:
        report += f"Date: {order['date']}, Name: {order['name']}, Quantity: {order['quantity']}\n"
    
    # Create a new top-level window
    report_window = tk.Toplevel(root)
    report_window.title("Order History Report")
    report_window.geometry("400x300")

    # Create a ScrolledText widget
    report_text = ScrolledText(report_window, wrap=tk.WORD)
    report_text.pack(expand=True, fill=tk.BOTH)
    report_text.insert(tk.END, report)
    report_text.config(state=tk.DISABLED)


# Generate reorder levels report
def generate_reorder_levels_report():
    """
    Generate a reorder levels report.

    This function generates a report of the items that need to be reordered 
    and displays it in a new window.
    """
    inventory = load_data(INVENTORY_DATA)
    report = ""
    for item in inventory:
        if item["quantity"] < 10:  # Example threshold for reorder level
            report += f"Name: {item['name']}, Quantity: {item['quantity']}\n"

    # Create a new top-level window
    report_window = tk.Toplevel(root)
    report_window.title("Reorder Levels Report")
    report_window.geometry("400x300")

    # Create a ScrolledText widget
    report_text = ScrolledText(report_window, wrap=tk.WORD)
    report_text.pack(expand=True, fill=tk.BOTH)
    report_text.insert(tk.END, report)
    report_text.config(state=tk.DISABLED)


# ========================================================================== #
# ================================ GUI ===================================== #
# ========================================================================== #

# Create main application window
root = tk.Tk()
root.title("Inventory Management System")
root.geometry("1050x600")

# Create input fields and labels
tk.Label(root, text="Item Name:").grid(row=0, column=0, padx=2, pady=5)
entry_item_name = tk.Entry(root, width=30)
entry_item_name.grid(row=0, column=1, padx=2, pady=5)

tk.Label(root, text="Quantity:").grid(row=1, column=0, padx=2, pady=5)
entry_item_quantity = tk.Entry(root, width=30)
entry_item_quantity.grid(row=1, column=1, padx=2, pady=5)

tk.Label(root, text="Price:").grid(row=2, column=0, padx=2, pady=5)
entry_item_price = tk.Entry(root, width=30)
entry_item_price.grid(row=2, column=1, padx=2, pady=5)

tk.Label(root, text="Website:").grid(row=3, column=0, padx=2, pady=5)
entry_item_website = tk.Entry(root, width=30)
entry_item_website.grid(row=3, column=1, padx=2, pady=5)
tk.Label(root, text="Sale Quantity:").grid(row=4, column=0, padx=2, pady=5)
entry_sale_quantity = tk.Entry(root, width=30)
entry_sale_quantity.grid(row=4, column=1, padx=2, pady=5)

tk.Label(root, text="Order Quantity:").grid(row=5, column=0, padx=2, pady=5)
entry_order_quantity = tk.Entry(root, width=30)
entry_order_quantity.grid(row=5, column=1, padx=2, pady=5)

tk.Label(root, text="Category:").grid(row=6, column=0, padx=2, pady=5)
category_combo = ttk.Combobox(root, width=30)
category_combo.grid(row=6, column=1, padx=2, pady=5)

# Create buttons
tk.Button(root, width=15, text="Add Item", 
          command=add_item).grid(row=0, column=2, padx=2, pady=5)
tk.Button(root, width=15, text="Remove Item", 
          command=remove_item).grid(row=1, column=2, padx=2, pady=5)
tk.Button(root, width=15, text="Update Item", 
          command=update_item).grid(row=2, column=2, padx=2, pady=5)
tk.Button(root, width=15, text="Open Website", 
          command=open_website).grid(row=3, column=2, padx=2, pady=5)
tk.Button(root, width=15, text="Track Sale", 
          command=track_sale).grid(row=4, column=2, padx=2, pady=5)
tk.Button(root, width=15, text="Track Order", 
          command=track_order).grid(row=5, column=2, padx=2, pady=5)
tk.Button(root, width=15, text="Search", 
          command=search_inventory).grid(row=6, column=2, padx=2, pady=5)
tk.Button(root, width=15, text="Clear Fields", 
          command=clear_results).grid(row=7, column=2, padx=2, pady=5)

# Create inventory list display
inventory_list = ttk.Treeview(root, columns=("Name", "Quantity", "Price", "Website", "Category"), 
                              show="headings")
inventory_list.heading("Name", text="Name")
inventory_list.heading("Quantity", text="Quantity")
inventory_list.heading("Price", text="Price")
inventory_list.heading("Website", text="Website")
inventory_list.heading("Category", text="Category")
inventory_list.grid(row=8, column=0, columnspan=3, padx=10, pady=10, sticky="nsew")

# Bind double-click event to inventory list
inventory_list.bind("<Double-1>", on_item_double_click)

# Create report buttons
tk.Button(root, text="Inventory Status Report", 
          command=generate_inventory_status_report).grid(row=9, column=0, 
                                                        padx=2, pady=2)
tk.Button(root, text="Sales Trends Report", 
          command=generate_sales_trends_report).grid(row=9, column=1, 
                                                        padx=2, pady=2)
tk.Button(root, text="Order History Report", 
          command=generate_order_history_report).grid(row=9, column=2, 
                                                        padx=2, pady=2)
tk.Button(root, text="Reorder Levels Report", 
          command=generate_reorder_levels_report).grid(row=10, column=1, 
                                                        padx=2, pady=2)

# Update inventory list display on startup
update_inventory_list()
update_category_list()

# Run the application
root.mainloop()
