# Inventory Management System

A comprehensive Python-based inventory management application with a graphical 
user interface for managing products, tracking sales and orders, and generating 
detailed reports.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Data Files](#data-files)
- [Future Enhancements](#future-enhancements)
- [License](#license)

---

## Overview

The Inventory Management System is a Python application built with Tkinter that 
provides a user-friendly interface for managing inventory operations. Users can 
add, remove, update, and search for items, while the system tracks sales and 
orders, generates comprehensive reports, and maintains inventory levels. 
Every launch starts in **PRIVATE** with PostgreSQL or local JSON storage.
Choose **Open PUBLIC examples** to try the application with editable fictional
inventory, sales and orders. No database server or manual data entry is needed
for the demo.

---

## Features

### Core Inventory Management
- ✓ Add new inventory items with details (name, quantity, price, category, website)
- ✓ Remove items from inventory
- ✓ Update existing item information
- ✓ Search inventory by item name or category
- ✓ View complete inventory with scrollable list

### Sales & Orders Tracking
- ✓ Record sales transactions
- ✓ Track incoming stock orders
- ✓ Manage order history

### Reporting & Analytics
- ✓ **Inventory Status Report** - Overview of current stock levels
- ✓ **Sales Trends Report** - Visual representation of sales data with charts
- ✓ **Order History Report** - Complete order transaction history
- ✓ **Reorder Levels Report** - Items that need restocking

### Additional Features
- ✓ Open supplier/item websites directly from the application
- ✓ Visual data presentations using matplotlib charts
- ✓ Filter inventory by category
- ✓ Intuitive graphical user interface (GUI)

---

## Requirements

- **Python:** 3.11 or newer with Tkinter and a graphical display
- **Dependencies:** All packages listed in `requirements.txt`
  - matplotlib==3.10.0 - Embedded sales chart (other pages work without it)
  - psycopg2 and python-dotenv - PostgreSQL access and local configuration
  - numpy==2.2.3 - Numerical computations
  - pillow==11.1.0 - Image processing support
  - python-dateutil==2.9.0.post0 - Date/time utilities
  - And supporting libraries (contourpy, cycler, fonttools, kiwisolver, packaging, pyparsing, six)

---

## Installation

### Step 1: Clone the Repository
```bash
git clone https://github.com/theOrganizedMind/inventory_management_system.git
cd inventory_management_system
```

### Step 2: Create and Activate Virtual Environment
```bash
# Create virtual environment
python -m venv .venv

# Activate on macOS/Linux
source .venv/bin/activate

# Activate on Windows
.venv\Scripts\activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Install Test Dependencies
```bash
pip install -r requirements-dev.txt
```

---

## Usage

### Running the Application
```bash
python inventory_management_system.py
```

For a demo, dismiss the database warning if PostgreSQL is unavailable, select
**Open PUBLIC examples**, and confirm. The orange banner identifies PUBLIC.
On **Inventory**, double-click Gloves, enter `1` in **Sale quantity**, and click
**Track Sale**. Check the updated quantity, sales history and Dashboard.
This **edits the tracked example files**. Use fictional data only, review changes
before publishing, and restore the three original examples from a clean checkout
to reset the demo. PUBLIC does not upload or anonymize anything.

Stop screen sharing before choosing **Return to PRIVATE**. Switching discards
unsaved form and settings drafts after confirmation. Saved changes persist.
PRIVATE is a storage separation convention, not authentication or encryption.

---

## Testing

This repository uses `pytest` for unit tests.

### Run All Tests
```bash
python -m pytest -q
```

### Run One Test File
```bash
python -m pytest -q tests/test_inventory_management_system.py
```

### What Is Covered
- JSON read/write behavior and data normalization in the inventory app
- URL and numeric input helper validation
- PostgreSQL wrapper behavior with mocked DB connections
- PUBLIC/PRIVATE isolation, failed writes, stale records and notebook switching

The tests use temporary workspaces and do not require a running PostgreSQL
instance. The notebook test needs a Tk display and skips if none is available.

### Using the GUI
Use **Ctrl+Tab** to change pages, **File** to switch workspace or exit, and
**Help > Getting started** for a brief walkthrough.

1. **Dashboard** shows product counts, stock units and value, reorder and
   out-of-stock counts, and lifetime units sold. Charts show stock by category,
   reorder status, leading sales categories and monthly expenses vs budget.
   **Refresh** reloads records and recalculates the current month without saving.
2. **Inventory** supports Add, Update, Remove, Search by item name or category,
   Clear Fields and Open Website. Double-click a row to fill the form. Track
   Sale decreases stock and Track Order increases it. Use distinct product
   names: stock transactions match the first item with that name. Set **Reorder
   Amount** next to Website when adding or updating an item. Defaults to 10 for
   new and legacy items. Enter 0 to disable low-stock alerts for an item.
3. **Sales & Orders** displays both histories side by side.
4. **Reports** includes Inventory Status, Sales Trends, Order History and
   Reorder Levels (quantity strictly below the item's reorder amount). Order History filters by the item
   name entered on Inventory; **Show all** removes the filter.
5. **Settings** saves the installed Tk theme, display date format and **Monthly
   Expense Budget** separately for each workspace. Enter a non-negative amount
   with up to two decimal places, or leave blank for no budget. The same budget
   applies each month until changed. Actual expenses sum quantity times the
   recorded unit price of incoming orders dated in the current calendar month.
   Undated or unpriced orders are excluded with a notice. Use **Track Order**
   in PUBLIC to see expenses for this month. JSON dates remain `MM-DD-YYYY`.

---

## Project Structure

```
inventory_management_system/
├── inventory_management_system.py  # Main application file
├── requirements.txt               # Python dependencies
├── README.md                      # This file
├── LICENSE.txt                    # MIT License
├── inventory_storage.py           # Workspace validation and persistence
├── postgresql.py                  # Database operations
├── sql_functions/                 # PostgreSQL schema
├── tests/                         # Pytest tests
├── json_files/                    # PRIVATE local files (ignored, created at runtime)
└── data/                          # Editable PUBLIC examples
    ├── public_inventory.json
    ├── public_sales.json
    └── public_orders.json
```

---

## Data Files

| Purpose | PRIVATE (`json_files/`) | PUBLIC (`data/`) |
|---|---|---|
| Products, quantities, prices, websites and categories | `private_inventory.json` | `public_inventory.json` |
| Sales | `private_sales.json` | `public_sales.json` |
| Incoming orders | `private_orders.json` | `public_orders.json` |
| Local preferences (ignored) | `private_config.json` | `public_config.json` |

PRIVATE tries PostgreSQL first. Configure `POSTGRESQL_HOST`, `POSTGRESQL_PORT`,
`DATABASE`, `POSTGRESQL_USER` and `POSTGRESQL_PASSWORD` locally in an ignored
`.env` file. Use a dedicated database account with only the required privileges.
The app creates missing tables, adds `reorder_amount` to existing inventory
tables (requires ALTER privileges on upgrade), and mirrors successful SQL edits to PRIVATE
JSON. Opening the notebook does not overwrite JSON records. If PostgreSQL is
unavailable, check the local files before editing: snapshots may be older than
the database. A failed SQL write is not automatically replayed against JSON.
Offline edits are not automatically imported when PostgreSQL returns.

Missing PRIVATE lists start empty and are created on first write. PUBLIC
requires all three example lists and never reads from PostgreSQL. Keep backups
and use one writer at a time: individual JSON files are replaced atomically,
but a crash between stock and history writes can leave them out of sync.

**Upgrading:** the former `data/inventory.json`, `data/sales.json` and
`data/orders.json` were example files. If you used those names for personal
records, back them up outside the repository before upgrading. With the app
closed, copy them to the corresponding ignored PRIVATE filenames above without
overwriting existing records. Never put personal data in `data/` or commit
credentials, snapshots or backups.

---

## Future Enhancements

The following features are planned for future versions:

- 🏭 Supplier and vendor management with performance tracking
- 📦 Purchase order tracking and delivery management
- 💰 Procurement cost analysis and reporting
- 📊 Advanced analytics and business intelligence features
- 🔐 User authentication and role-based access control

---

## License

This project is licensed under the **MIT License**. 
See the [LICENSE.txt](LICENSE.txt) file for full details.
