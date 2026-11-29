"""
Скрипт для автоматического создания структуры проекта Migraine Tracker PWA
Запусти один раз: python setup.py
"""

import os

# Определяем содержимое файлов (то, что мы писали ранее)
FILES_CONTENT = {
    "app.py": '''"""
Migraine Tracker PWA - Flask Backend
Ученический проект, 10 класс
"""

from flask import Flask, render_template, send_from_directory
import os

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/manifest.json')
def manifest():
    return send_from_directory('static', 'manifest.json')

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
''',

    "templates/index.html": '''<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
    <link rel="manifest" href="/static/manifest.json">
    <link rel="apple-touch-icon" href="/static/icons/icon-512.png">
    <meta name="theme-color" content="#9D84B7">
    <title>Мигрень Трекер</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div id="app">
        <header class="app-header">
            <h1>🌸 Мигрень Трекер</h1>
        </header>
        <main id="view-container" class="view-container">
            <div id="calendar-view" class="view active-view">
                <h2>📅 Календарь</h2>
                <p>Здесь будет календарь приступов.</p>
            </div>
        </main>
        <nav class="bottom-nav">
            <button class="nav-btn active" data-view="calendar">📅<span>Календарь</span></button>
            <button class="nav-btn" data-view="diary">📝<span>Дневник</span></button>
            <button class="nav-btn" data-view="chat">🤖<span>Чат</span></button>
            <button class="nav-btn" data-view="tips">💡<span>Советы</span></button>
            <button class="nav-btn" data-view="analytics">📊<span>Аналитика</span></button>
            <button class="nav-btn" data-view="settings">⚙️<span>Настройки</span></button>
        </nav>
    </div>
    <script src="/static/script.js"></script>
</body>
</html>''',

    "static/style.css": '''/* ===== ОСНОВНЫЕ ПЕРЕМЕННЫЕ ===== */
:root {
    --primary: #9D84B7;
    --secondary: #D9D0DE;
    --background: #F5F5F5;
    --card: #FFFFFF;
    --text-dark: #333333;
    --text-light: #666666;
    --shadow-soft: 6px 6px 12px rgba(0, 0, 0, 0.05), -6px -6px 12px rgba(255, 255, 255, 0.8);
    --shadow-pressed: inset 4px 4px 8px rgba(0, 0, 0, 0.05), inset -4px -4px 8px rgba(255, 255, 255, 0.8);
    --border-radius-card: 20px;
    --border-radius-btn: 16px;
}

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
    font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
}

body {
    background-color: var(--background);
    color: var(--text-dark);
    min-height: 100vh;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 8px;
}

#app {
    max-width: 480px;
    width: 100%;
    min-height: 700px;
    height: 95vh;
    background-color: var(--background);
    border-radius: 32px;
    box-shadow: var(--shadow-soft);
    display: flex;
    flex-direction: column;
    overflow: hidden;
    position: relative;
}

.app-header {
    padding: 20px 20px 10px;
    text-align: center;
}

.app-header h1 {
    font-size: 1.8rem;
    font-weight: 500;
    color: var(--primary);
    letter-spacing: -0.5px;
    text-shadow: 2px 2px 4px rgba(0,0,0,0.02);
}

.view-container {
    flex: 1;
    padding: 16px;
    overflow-y: auto;
    background: transparent;
}

.view {
    display: none;
    width: 100%;
}

.active-view {
    display: block;
}

.card {
    background: var(--card);
    border-radius: var(--border-radius-card);
    padding: 16px;
    margin-bottom: 16px;
    box-shadow: var(--shadow-soft);
    transition: all 0.2s ease;
}

.bottom-nav {
    background: var(--card);
    padding: 10px 12px;
    display: flex;
    justify-content: space-around;
    border-top: 1px solid rgba(157, 132, 183, 0.1);
    box-shadow: 0 -4px 10px rgba(0, 0, 0, 0.02);
}

.nav-btn {
    background: transparent;
    border: none;
    display: flex;
    flex-direction: column;
    align-items: center;
    font-size: 1.5rem;
    padding: 6px 10px;
    border-radius: var(--border-radius-btn);
    color: var(--text-light);
    cursor: pointer;
    transition: all 0.15s;
    box-shadow: var(--shadow-soft);
    min-width: 60px;
}

.nav-btn span {
    font-size: 0.7rem;
    margin-top: 4px;
    font-weight: 500;
}

.nav-btn.active {
    color: var(--primary);
    box-shadow: var(--shadow-pressed);
    background: var(--background);
}

.nav-btn:active {
    box-shadow: var(--shadow-pressed);
}

h2 {
    font-weight: 500;
    font-size: 1.6rem;
    margin-bottom: 16px;
    color: var(--primary);
}

@media (max-width: 400px) {
    .nav-btn {
        font-size: 1.3rem;
        min-width: 50px;
    }
    .nav-btn span {
        font-size: 0.6rem;
    }
}''',

    "static/script.js": '''// Migraine Tracker PWA - Frontend Logic

document.addEventListener('DOMContentLoaded', () => {
    console.log('🌸 Приложение загружено!');

    const navButtons = document.querySelectorAll('.nav-btn');
    const views = {
        calendar: document.getElementById('calendar-view'),
        diary: document.getElementById('diary-view'),
        chat: document.getElementById('chat-view'),
        tips: document.getElementById('tips-view'),
        analytics: document.getElementById('analytics-view'),
        settings: document.getElementById('settings-view')
    };

    createMissingViews();

    navButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const viewName = btn.dataset.view;
            switchView(viewName);
            navButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
        });
    });

    function switchView(viewName) {
        Object.values(views).forEach(v => {
            if (v) v.classList.remove('active-view');
        });
        const target = views[viewName];
        if (target) target.classList.add('active-view');
    }

    function createMissingViews() {
        const container = document.getElementById('view-container');
        const viewNames = ['diary', 'chat', 'tips', 'analytics', 'settings'];
        viewNames.forEach(name => {
            if (!views[name]) {
                const div = document.createElement('div');
                div.id = `${name}-view`;
                div.className = 'view';
                div.innerHTML = `<h2>${getViewTitle(name)}</h2><p>Раздел в разработке...</p>`;
                container.appendChild(div);
                views[name] = div;
            }
        });
    }

    function getViewTitle(view) {
        const titles = {
            diary: '📝 Дневник',
            chat: '🤖 ИИ-ассистент',
            tips: '💡 Советы',
            analytics: '📊 Аналитика',
            settings: '⚙️ Настройки'
        };
        return titles[view] || view;
    }

    const calendarView = document.getElementById('calendar-view');
    calendarView.innerHTML = `
        <h2>📅 Календарь</h2>
        <div class="card">
            <p>Сегодня: ${new Date().toLocaleDateString('ru-RU')}</p>
            <p style="margin-top: 12px;">Сетка календаря появится на следующем шаге.</p>
        </div>
    `;
});''',

    "static/manifest.json": '''{
  "name": "Мигрень Трекер",
  "short_name": "Мигрень",
  "description": "Дневник головной боли и PWA-ассистент",
  "start_url": "/",
  "display": "standalone",
  "orientation": "portrait",
  "theme_color": "#9D84B7",
  "background_color": "#F5F5F5",
  "icons": [
    {
      "src": "/static/icons/icon-512.png",
      "sizes": "512x512",
      "type": "image/png",
      "purpose": "any maskable"
    }
  ]
}''',

    "requirements.txt": '''flask
requests
''',

    # Пустой файл-заглушка для иконки (бинарник не создаём, просто напоминание)
    "static/icons/.gitkeep": ''
}

def create_structure():
    """Создаёт папки и файлы проекта"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Папки, которые нужно создать
    folders = [
        "templates",
        "static",
        "static/icons"
    ]
    
    for folder in folders:
        folder_path = os.path.join(base_dir, folder)
        os.makedirs(folder_path, exist_ok=True)
        print(f"✅ Папка создана: {folder}")
    
    # Создаём файлы с содержимым
    for rel_path, content in FILES_CONTENT.items():
        file_path = os.path.join(base_dir, rel_path)
        # Убедимся, что родительская папка существует
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"📄 Файл создан: {rel_path}")
    
    print("\n🎉 Структура проекта успешно создана!")
    print("\n📌 Следующие шаги:")
    print("1. Установи виртуальное окружение: python -m venv venv")
    print("2. Активируй его: venv\\Scripts\\activate (Windows)")
    print("3. Установи зависимости: pip install -r requirements.txt")
    print("4. Добавь иконку 512x512 в static/icons/icon-512.png")
    print("5. Запусти сервер: python app.py")
    print("6. Открой браузер: http://127.0.0.1:5000")

if __name__ == '__main__':
    create_structure()