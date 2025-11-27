from flask import Flask, request, render_template
import os
import psycopg2
import requests
from dotenv import load_dotenv

# Загружаем .env только для локальной разработки
load_dotenv()

app = Flask(__name__)

def get_db_connection():
    # Получаем URL из переменной окружения
    DATABASE_URL = os.environ.get('DATABASE_URL')
    if not DATABASE_URL:
        raise Exception("❌ DATABASE_URL не задан")
    # На Render используется SSL, на локалке — не обязательно
    if DATABASE_URL.startswith("postgres://"):
        # Heroku/Render иногда дают URL с "postgres://", а psycopg2 требует "postgresql://"
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
    conn = psycopg2.connect(DATABASE_URL, sslmode='require')
    return conn

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS leads (
            id SERIAL PRIMARY KEY,
            telegram TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    cur.close()
    conn.close()

def send_telegram_message(text):
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = os.getenv('TELEGRAM_CHAT_ID')
    if not bot_token or not chat_id:
        print("⚠️ Telegram не настроен")
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{bot_token}/sendMessage",
            json={"chat_id": chat_id, "text": text}
        )
    except Exception as e:
        print("Ошибка Telegram:", e)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/submit', methods=['POST'])
def submit():
    telegram = request.form.get('telegram', '').strip()
    if telegram and not telegram.startswith('@'):
        telegram = '@' + telegram

    # Сохраняем в PostgreSQL
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO leads (telegram) VALUES (%s)", (telegram,))
    conn.commit()
    cur.close()
    conn.close()

    send_telegram_message(f"📩 Новая заявка: {telegram}")

    return '''
    <h2 style="text-align:center; margin-top:100px; font-family:sans-serif; color:#1f2937;">
      Спасибо! Мы скоро свяжемся.
    </h2>
    <p style="text-align:center; margin-top:20px;">
      <a href="/" style="color:#3b82f6; text-decoration:none;">← Вернуться</a>
    </p>
    '''

if __name__ == '__main__':
    init_db()
    app.run(debug=False, host='0.0.0.0', port=5000)  # debug=False для безопасности