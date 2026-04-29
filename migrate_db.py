# migrate_db.py - Add missing email column to existing database
import sqlite3
import os

def add_email_column():
    # Check if database exists
    if not os.path.exists('stock_management.db'):
        print("Database file not found. Please run app.py first to create the database.")
        return
    
    try:
        # Connect to the database
        conn = sqlite3.connect('stock_management.db')
        cursor = conn.cursor()
        
        # Check if email column exists in user table
        cursor.execute("PRAGMA table_info(user)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'email' not in columns:
            print("Adding email column to user table...")
            
            # Add email column with default value
            cursor.execute("ALTER TABLE user ADD COLUMN email TEXT DEFAULT 'temp@email.com'")
            
            # Update existing users with proper email addresses
            cursor.execute("UPDATE user SET email = username || '@stockflow.com' WHERE email = 'temp@email.com'")
            
            # Commit the changes
            conn.commit()
            print("✓ Email column added successfully!")
            
            # Verify the column was added
            cursor.execute("PRAGMA table_info(user)")
            updated_columns = [column[1] for column in cursor.fetchall()]
            print(f"User table columns: {updated_columns}")
            
        else:
            print("Email column already exists. No changes needed.")
            
    except Exception as e:
        print(f"Error: {e}")
        conn.rollback()
    finally:
        conn.close()
        print("\nMigration completed!")

def check_database_structure():
    """Helper function to check current database structure"""
    if not os.path.exists('stock_management.db'):
        print("Database not found.")
        return
    
    conn = sqlite3.connect('stock_management.db')
    cursor = conn.cursor()
    
    print("\n=== Database Structure ===")
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    
    for table in tables:
        table_name = table[0]
        print(f"\nTable: {table_name}")
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = cursor.fetchall()
        for col in columns:
            print(f"  - {col[1]} ({col[2]})")
    
    conn.close()

if __name__ == "__main__":
    print("=== Database Migration Tool ===")
    print("This tool will add missing columns to your database.\n")
    
    # Check current structure
    check_database_structure()
    
    print("\n" + "="*30)
    response = input("Do you want to add the missing 'email' column? (yes/no): ")
    
    if response.lower() in ['yes', 'y']:
        add_email_column()
        print("\nUpdated database structure:")
        check_database_structure()
    else:
        print("Migration cancelled.")