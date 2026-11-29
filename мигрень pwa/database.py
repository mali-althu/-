"""
database.py – работа с SQLite
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'migraine.db')

def get_db():
    """Возвращает соединение с БД. Автоматически создаёт таблицы, если их нет."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    create_tables(conn)
    return conn

def create_tables(conn):
    """Создаёт все необходимые таблицы, если они ещё не существуют."""
    cursor = conn.cursor()
    
    # Таблица приступов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS attacks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            intensity INTEGER NOT NULL,
            duration INTEGER,
            location TEXT,
            triggers TEXT,
            medications TEXT,
            med_effectiveness INTEGER,
            sleep_hours REAL,
            sleep_quality INTEGER,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Таблица советов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            title TEXT,
            description TEXT
        )
    ''')
    
    # Таблица настроек (только ключ DeepSeek)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')
    
    conn.commit()

def init_default_data():
    """Заполняет БД начальными данными."""
    conn = get_db()
    cursor = conn.cursor()
    
    # Советы
    cursor.execute('SELECT COUNT(*) FROM tips')
    if cursor.fetchone()[0] == 0:
        tips_data = [
            ('Образ жизни', 'Регулярный сон', 'Ложитесь и вставайте в одно и то же время.'),
            ('Питание', 'Избегайте триггеров', 'Шоколад, сыр, цитрусовые, алкоголь могут провоцировать мигрень.'),
            ('Расслабление', 'Дыхательные упражнения', 'Медленный вдох на 4 счёта, задержка на 4, выдох на 6.'),
            ('Окружение', 'Темнота и тишина', 'Во время приступа найдите тихое тёмное помещение.'),
            ('Профилактика', 'Магний и B2', 'Некоторым помогает приём магния и витамина B2 (после консультации с врачом).')
        ]
        cursor.executemany('INSERT INTO tips (category, title, description) VALUES (?,?,?)', tips_data)
    
    # Настройки по умолчанию: ключ DeepSeek уже вшит
    default_settings = {
        'deepseek_api_key': 'sk-b4f32bcd534f4db9bd6ce4a4b4e4646b'  # твой ключ
    }
    for key, value in default_settings.items():
        cursor.execute('INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)', (key, value))
    
    conn.commit()
    conn.close()