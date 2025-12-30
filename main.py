import os
from fastapi import FastAPI
from psycopg2.pool import SimpleConnectionPool
from dotenv import load_dotenv
from datetime import date

load_dotenv()

# 使用標準環境變數名稱（請對應修改 .env）
DB_USER = os.getenv("user")
DB_PASSWORD = os.getenv("password")
DB_HOST = os.getenv("host")
DB_PORT = os.getenv("port")      # 建議 5432 (direct)
DB_NAME = os.getenv("dbname")

# 建立連線池，加入 Supabase 必要的 SSL 設定
pool = SimpleConnectionPool(
    minconn=1,
    maxconn=10,
    user=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    dbname=DB_NAME,
    sslmode="require"
)

app = FastAPI()

# 今日日期（自動取得當前日期）
TODAY = date.today().isoformat()

@app.get("/")
def root():
    return {"message": "Supabase FastAPI 服務已啟動"}

@app.get("/today-articles")
def get_today_articles():
    conn = pool.getconn()
    try:
        cursor = conn.cursor()
        # 更高效的日期比較方式
        cursor.execute("""
            SELECT title, content
            FROM running_articles
            WHERE created_at::date = %s
            ORDER BY created_at DESC;
        """, (TODAY,))
        
        rows = cursor.fetchall()
        articles = [{"title": row[0], "content": row[1]} for row in rows]
        
        if articles:
            return {"today_articles": articles}
        else:
            return {"message": "今日無文章"}
            
    except Exception as e:
        return {"error": str(e)}
    finally:
        cursor.close()
        pool.putconn(conn)

# 執行：uvicorn main:app --reload