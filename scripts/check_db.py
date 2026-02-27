import sys
import os
import time
from sqlalchemy import create_engine, text

# 将 src 添加到 sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../src")))

try:
    from exercises.db import DATABASE_URL
except ImportError:
    # 如果导入失败则回退
    DATABASE_URL = "mysql+pymysql://root@localhost/ai_edu"

def check_db(retries=3, delay=2):
    print(f"Checking database connection...")
    try:
        engine = create_engine(DATABASE_URL)
        for i in range(retries):
            try:
                with engine.connect() as connection:
                    connection.execute(text("SELECT 1"))
                print("✅ Database connection successful.")
                return True
            except Exception as e:
                print(f"⚠️ Attempt {i+1}/{retries} failed: {e}")
                if i < retries - 1:
                    print(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
    except Exception as e:
        print(f"❌ Critical error initializing engine: {e}")
        
    print("❌ Could not connect to database. Please ensure MySQL is running.")
    print("Tip: You might need to run 'brew services start mysql' or 'mysql.server start'")
    return False

if __name__ == "__main__":
    if not check_db():
        sys.exit(1)
