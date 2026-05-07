from flask import Flask, request, abort
from dotenv import load_dotenv
import os
import sqlite3
from datetime import datetime

from linebot.v3.messaging import (
    Configuration,
    ApiClient,
    MessagingApi,
    ReplyMessageRequest,
    TextMessage
)

from linebot.v3.webhooks import (
    MessageEvent,
    TextMessageContent
)

from linebot.v3.webhook import WebhookHandler

load_dotenv()

app = Flask(__name__)

# LINE 設定
CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
CHANNEL_SECRET = os.getenv("LINE_CHANNEL_SECRET")

configuration = Configuration(access_token=CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(CHANNEL_SECRET)

# SQLite 資料庫
conn = sqlite3.connect("database.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    category TEXT,
    amount INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

conn.commit()

@app.route("/")
def home():
    return "LINE Bot Running!"

@app.route("/callback", methods=["POST"])
def callback():

    signature = request.headers["X-Line-Signature"]
    body = request.get_data(as_text=True)

    try:
        handler.handle(body, signature)
    except Exception as e:
        print(e)
        abort(400)

    return "OK"

@handler.add(MessageEvent, message=TextMessageContent)
def handle_message(event):

    user_message = event.message.text.strip()

    # 查詢總支出
    if user_message == "總支出":

        user_id = event.source.user_id

        cursor.execute(
            "SELECT SUM(amount) FROM expenses WHERE user_id=?",
            (user_id,)
        )

        result = cursor.fetchone()[0]

        if result is None:
            result = 0

        reply_text = f"目前總支出：{result} 元"

        with ApiClient(configuration) as api_client:

            line_bot_api = MessagingApi(api_client)

            line_bot_api.reply_message(
                ReplyMessageRequest(
                    reply_token=event.reply_token,
                    messages=[
                        TextMessage(text=reply_text)
                    ]
                )
            )

        return

    # 分類統計
    if user_message == "分類統計":

        user_id = event.source.user_id

        cursor.execute("""
            SELECT category, SUM(amount)
            FROM expenses
            WHERE user_id=?
            GROUP BY category
        """, (user_id,))

        results = cursor.fetchall()

        if not results:
            reply_text = "目前沒有記帳資料"

        else:

            reply_text = "分類統計：\n"

            for row in results:
                category = row[0]
                total = row[1]

                reply_text += f"{category}：{total} 元\n"

        with ApiClient(configuration) as api_client:

            line_bot_api = MessagingApi(api_client)

            line_bot_api.reply_message(
                ReplyMessageRequest(
                    reply_token=event.reply_token,
                    messages=[
                        TextMessage(text=reply_text)
                    ]
                )
            )

        return

    # 本月支出
    if user_message == "本月支出":

        user_id = event.source.user_id

        current_month = datetime.now().strftime("%Y-%m")

        cursor.execute("""
            SELECT SUM(amount)
            FROM expenses
            WHERE user_id=?
            AND created_at LIKE ?
        """, (user_id, f"{current_month}%"))

        result = cursor.fetchone()[0]

        if result is None:
            result = 0

        reply_text = f"本月總支出：{result} 元"

        with ApiClient(configuration) as api_client:

            line_bot_api = MessagingApi(api_client)

            line_bot_api.reply_message(
                ReplyMessageRequest(
                    reply_token=event.reply_token,
                    messages=[
                        TextMessage(text=reply_text)
                    ]
                )
            )

        return

    # 記帳功能
    try:

        parts = user_message.split()

        category = parts[0]
        amount = int(parts[1])

        user_id = event.source.user_id

        # 存進資料庫
        cursor.execute(
            "INSERT INTO expenses (user_id, category, amount) VALUES (?, ?, ?)",
            (user_id, category, amount)
        )

        conn.commit()

        reply_text = f"""已記錄：
分類：{category}
金額：{amount}"""

    except:

        reply_text = "格式錯誤\n請輸入：晚餐 120"

    with ApiClient(configuration) as api_client:

        line_bot_api = MessagingApi(api_client)

        line_bot_api.reply_message(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[
                    TextMessage(text=reply_text)
                ]
            )
        )

if __name__ == "__main__":
    app.run(port=5000)