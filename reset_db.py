# reset_db.py
import sqlite3
import os

db_path = 'stock_management.db'

if os.path.exists(db_path):
    os.remove(db_path)
    print(f"Deleted: {db_path}")

print("Database deleted. Now run: python app.py")