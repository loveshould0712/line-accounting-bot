from flask import Flask, request, abort
from dotenv import load_dotenv
import os
import sqlite3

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
    amount INTEGER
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