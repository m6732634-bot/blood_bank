#ده ملف يربط جميع الملفات الاخري 
import sqlite3
from pathlib import Path
DATABASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = DATABASE_DIR / "blood_bank.db"
def get_connection():
  
    try:
        connection = sqlite3.connect(DATABASE_PATH)
        connection.execute("PRAGMA foreign_keys = ON")
        connection.row_factory = sqlite3.Row
        return connection
    except sqlite3.Error as error:
        raise RuntimeError(
            f"Database connection failed: {error}"
        ) from error
