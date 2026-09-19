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
All data is persistently stored in JSON files for easy access and portability.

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
- ✓ Track customer orders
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

- **Python:** 3.x or later
- **Dependencies:** All packages listed in `requirements.txt`
  - matplotlib==3.10.0 - Data visualization and reporting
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

The tests are isolated and do not require a running PostgreSQL instance.

### Using the GUI
The application provides an intuitive interface with the following operations:

1. **Manage Items**
   - Fill in item details (name, quantity, price, category, website)
   - Click "Add Item" to add new inventory
   - Select an item and modify fields to update it
   - Click "Remove Item" to delete from inventory

2. **Track Sales**
   - Select an item and enter sale quantity
   - Click "Record Sale" to log the transaction

3. **Manage Orders**
   - Select an item and enter order quantity
   - Click "Place Order" to create order record

4. **Generate Reports**
   - Click the "Reports" section to access different report types
   - View charts and summaries of inventory, sales, and orders data

5. **Search & Filter**
   - Use the search bar to find items by name
   - Use the category dropdown to filter by category

6. **Quick Actions**
   - Click on an item's website to open it in your browser (if available)

---

## Project Structure

```
inventory_management_system/
├── inventory_management_system.py  # Main application file
├── requirements.txt               # Python dependencies
├── README.md                      # This file
├── LICENSE.txt                    # MIT License
├── commit_message.txt             # Git commit reference
└── data/                          # Data storage directory
    ├── inventory.json             # Inventory data
    ├── sales.json                 # Sales records
    └── orders.json                # Order records
```

---

## Data Files

The application uses JSON files to store data persistently in the `data/` directory:

| File | Purpose |
|------|---------|
| `inventory.json` | Stores all inventory items with their attributes (name, quantity, price, category, website) |
| `sales.json` | Records all sales transactions with timestamps and quantities |
| `orders.json` | Maintains order history with customer details and order information |

---

## Future Enhancements

The following features are planned for future versions:

- 📋 Integration with SQL database for improved scalability and performance
- 🏭 Supplier and vendor management with performance tracking
- 📦 Purchase order tracking and delivery management
- 💰 Procurement cost analysis and reporting
- 📊 Advanced analytics and business intelligence features
- 🔐 User authentication and role-based access control

---

## License

This project is licensed under the **MIT License**. 
See the [LICENSE.txt](LICENSE.txt) file for full details.
