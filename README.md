# Inventory Management System

## Overview

The Inventory Management System is a Python application that allows users to 
manage an inventory system. Users can add, remove, update, and search for items. 
The system also tracks sales and orders, generates reports, and manages inventory 
levels. The data is stored in JSON files.

## Features

- Add, remove, and update inventory items
- Track sales and orders
- Generate various reports:
  - Inventory Status Report
  - Sales Trends Report
  - Order History Report
  - Reorder Levels Report
- Search inventory by item name or category
- Open item websites in a web browser

## Requirements

- Python 3.x
- Required Python packages (listed in `requirements.txt`):
  - contourpy==1.3.1
  - cycler==0.12.1
  - fonttools==4.56.0
  - kiwisolver==1.4.8
  - matplotlib==3.10.0
  - numpy==2.2.3
  - packaging==24.2
  - pillow==11.1.0
  - pyparsing==3.2.1
  - python-dateutil==2.9.0.post0
  - six==1.17.0

## Installation

1. Clone the repository:
   ```sh
   git clone https://github.com/theOrganizedMind/inventory_management_system.git
   cd inventory_management_system

2. Create a virtual environment and active it:
    python -m venv .venv
    source .venv/bin/activate  # On Windows use `.venv\Scripts\activate`

3. Install required packages:
    pip install -r requirements.txt

## Usage

1. Run the application:
    python inventory_management_system.py

2. Use the GUI to manage your inventory:
    - Add, remove, and update items
    - Track sales and orders
    - Generate reports
    - Search inventory
    - Open item websites

## Data Files

    - inventory.json: Stores the inventory data
    - sales.json: Stores the sales data
    - orders.json: Stores the orders data

## License

This project is licensed under the MIT License. See the LICENSE.txt file for details.
