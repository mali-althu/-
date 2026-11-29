// Migraine Tracker PWA — Полный фронтенд + редактирование + CSV экспорт

// ---------- Глобальные переменные ----------
let currentYear, currentMonth;
let selectedDate = new Date().toISOString().slice(0,10);
let attacksData = [];
let tipsData = [];
let settingsData = {};
let editingAttackId = null; // <-- новое: ID редактируемого приступа

// Для графиков
let monthlyChart, triggersChart, sleepScatterChart;

// DOM элементы
const views = {
    calendar: document.getElementById('calendar-view'),
    diary: document.getElementById('diary-view'),
    chat: document.getElementById('chat-view'),
    tips: document.getElementById('tips-view'),
    analytics: document.getElementById('analytics-view'),
    settings: document.getElementById('settings-view')
};
const navButtons = document.querySelectorAll('.nav-btn');
const modal = document.getElementById('attack-modal');
const modalTitle = document.getElementById('modal-title');
const attackForm = document.getElementById('attack-form');
const cancelModalBtn = document.getElementById('cancel-modal');
const addAttackBtn = document.getElementById('add-attack-btn');
const attacksListContainer = document.getElementById('attacks-list');
const selectedDateSpan = document.getElementById('selected-date');

// ---------- Инициализация ----------
document.addEventListener('DOMContentLoaded', async () => {
    console.log('🌸 Загрузка данных...');
    views.calendar = document.getElementById('calendar-view');
    views.diary = document.getElementById('diary-view');
    views.chat = document.getElementById('chat-view');
    views.tips = document.getElementById('tips-view');
    views.analytics = document.getElementById('analytics-view');
    views.settings = document.getElementById('settings-view');
    
    setupNavigation();
    setupModal();
    await loadInitialData();
    loadPredict();
    renderCalendar();
    renderTips();
    renderSettings();
    setupChat();
    await loadAttacksForDate(selectedDate);
});

// Навигация
function setupNavigation() {
    navButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const viewName = btn.dataset.view;
            switchView(viewName);
            navButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
        });
    });
}

function switchView(viewName) {
    Object.values(views).forEach(v => v?.classList.remove('active-view'));
    const target = views[viewName];
    if (target) target.classList.add('active-view');
    
    if (viewName === 'diary') loadDiary();
    else if (viewName === 'analytics') loadAnalytics();
    else if (viewName === 'calendar') loadPredict();
}

// ---------- Модальное окно ----------
function setupModal() {
    cancelModalBtn.addEventListener('click', closeModal);
    attackForm.addEventListener('submit', handleFormSubmit);
    addAttackBtn.addEventListener('click', () => openModal());
    const diaryAddBtn = document.getElementById('diary-add-btn');
    if (diaryAddBtn) diaryAddBtn.addEventListener('click', () => openModal());
}

function openModal(attack = null) {
    editingAttackId = attack ? attack.id : null;
    modal.classList.add('active');
    if (attack) {
        modalTitle.textContent = 'Редактировать приступ';
        // Заполняем поля
        document.getElementById('attack-date').value = attack.date;
        document.querySelector('[name="intensity"]').value = attack.intensity;
        document.querySelector('[name="duration"]').value = attack.duration || '';
        document.querySelector('[name="location"]').value = attack.location || '';
        document.querySelector('[name="triggers"]').value = attack.triggers || '';
        document.querySelector('[name="medications"]').value = attack.medications || '';
        document.querySelector('[name="med_effectiveness"]').value = attack.med_effectiveness || '';
        document.querySelector('[name="sleep_hours"]').value = attack.sleep_hours || '';
        document.querySelector('[name="sleep_quality"]').value = attack.sleep_quality || '';
    } else {
        modalTitle.textContent = 'Новый приступ';
        attackForm.reset();
        document.getElementById('attack-date').value = selectedDate;
    }
}

function closeModal() {
    modal.classList.remove('active');
    editingAttackId = null;
}

async function handleFormSubmit(e) {
    e.preventDefault();
    const formData = new FormData(attackForm);
    const data = Object.fromEntries(formData.entries());
    data.intensity = parseInt(data.intensity);
    data.duration = data.duration ? parseInt(data.duration) : null;
    data.med_effectiveness = data.med_effectiveness ? parseInt(data.med_effectiveness) : null;
    data.sleep_hours = data.sleep_hours ? parseFloat(data.sleep_hours) : null;
    data.sleep_quality = data.sleep_quality ? parseInt(data.sleep_quality) : null;

    const url = editingAttackId ? `/api/attacks/${editingAttackId}` : '/api/attacks';
    const method = editingAttackId ? 'PUT' : 'POST';

    try {
        const response = await fetch(url, {
            method: method,
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        if (response.ok) {
            closeModal();
            await loadAttacks();
            renderCalendar();
            if (selectedDate === data.date) await loadAttacksForDate(selectedDate);
            if (views.diary.classList.contains('active-view')) loadDiary();
            if (views.analytics.classList.contains('active-view')) loadAnalytics();
        } else {
            alert('Ошибка сохранения');
        }
    } catch (err) {
        console.error(err);
        alert('Сетевая ошибка');
    }
}

// ---------- Загрузка данных ----------
async function loadInitialData() {
    await Promise.all([loadAttacks(), loadTips(), loadSettings()]);
}

async function loadAttacks() {
    const res = await fetch('/api/attacks');
    attacksData = await res.json();
}

async function loadTips() {
    const res = await fetch('/api/tips');
    tipsData = await res.json();
}

async function loadSettings() {
    const res = await fetch('/api/settings');
    settingsData = await res.json();
}

// ---------- Календарь ----------
function renderCalendar() {
    const now = new Date();
    if (!currentYear) {
        currentYear = now.getFullYear();
        currentMonth = now.getMonth();
    }
    const monthNames = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь'];
    document.getElementById('current-month').textContent = `${monthNames[currentMonth]} ${currentYear}`;

    const firstDay = new Date(currentYear, currentMonth, 1).getDay();
    const daysInMonth = new Date(currentYear, currentMonth + 1, 0).getDate();

    let gridHtml = '';
    const dayNames = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
    dayNames.forEach(d => gridHtml += `<div class="calendar-day-name">${d}</div>`);

    let startOffset = firstDay === 0 ? 6 : firstDay - 1;
    for (let i = 0; i < startOffset; i++) {
        gridHtml += `<div class="calendar-day empty"></div>`;
    }

    const todayStr = now.toISOString().slice(0,10);
    for (let d = 1; d <= daysInMonth; d++) {
        const dateStr = `${currentYear}-${String(currentMonth+1).padStart(2,'0')}-${String(d).padStart(2,'0')}`;
        const attacksOnDay = attacksData.filter(a => a.date === dateStr);
            let bgStyle = '';
        if (attacksOnDay.length > 0) {
            const maxIntensity = Math.max(...attacksOnDay.map(a => a.intensity));
            // Преобразуем интенсивность 1-10 в оттенок зелёный (120°) -> красный (0°)
            // 1 = светло-зелёный (120°), 10 = красный (0°)
            const hue = 120 - (maxIntensity - 1) * (120 / 9);  // 120°..0°
            const lightness = 80 - (maxIntensity * 2);  // светлее для слабых, темнее для сильных
            bgStyle = `style="background: hsl(${hue}, 70%, ${lightness}%);"`;
        }
        const todayClass = dateStr === todayStr ? 'today' : '';
        gridHtml += `<div class="calendar-day ${todayClass}" data-date="${dateStr}" ${bgStyle}>${d}</div>`;
    }

    document.querySelector('.calendar-grid').innerHTML = gridHtml;

    document.querySelectorAll('.calendar-day[data-date]').forEach(el => {
        el.addEventListener('click', () => {
            const date = el.dataset.date;
            selectedDate = date;
            loadAttacksForDate(date);
        });
    });
}

function changeMonth(delta) {
    currentMonth += delta;
    if (currentMonth < 0) { currentMonth = 11; currentYear--; }
    if (currentMonth > 11) { currentMonth = 0; currentYear++; }
    renderCalendar();
}

async function loadAttacksForDate(date) {
    selectedDate = date;
    selectedDateSpan.textContent = new Date(date).toLocaleDateString('ru-RU');
    const res = await fetch(`/api/attacks/by-date/${date}`);
    const attacks = await res.json();
    renderAttacksList(attacks);
}

function renderAttacksList(attacks) {
    if (attacks.length === 0) {
        attacksListContainer.innerHTML = '<p>Нет приступов за этот день</p>';
        return;
    }
    let html = '<ul class="attacks-list">';
    attacks.forEach(a => {
        const intensityText = a.intensity + '/10';
        html += `<li>
            <div class="attack-info">
                <span><strong>${intensityText}</strong> (${a.duration || '?'} мин)</span>
                <small>${a.location || ''} | Сон: ${a.sleep_hours || '?'}ч</small>
            </div>
            <div>
                <button class="edit-btn" data-id="${a.id}">✏️</button>
                <button class="delete-btn" data-id="${a.id}">🗑️</button>
            </div>
        </li>`;
    });
    html += '</ul>';
    attacksListContainer.innerHTML = html;

    document.querySelectorAll('.delete-btn').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            const id = btn.dataset.id;
            if (confirm('Удалить приступ?')) {
                await fetch(`/api/attacks/${id}`, {method: 'DELETE'});
                await loadAttacks();
                renderCalendar();
                loadAttacksForDate(selectedDate);
                if (views.diary.classList.contains('active-view')) loadDiary();
                if (views.analytics.classList.contains('active-view')) loadAnalytics();
            }
        });
    });

    document.querySelectorAll('.edit-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.dataset.id;
            const attack = attacksData.find(a => a.id == id);
            if (attack) openModal(attack);
        });
    });
}

function prevMonth() { changeMonth(-1); }
function nextMonth() { changeMonth(1); }

// ---------- Советы ----------
function renderTips() {
    const container = document.getElementById('tips-container');
    if (!container) return;
    let html = '';
    tipsData.forEach(tip => {
        html += `<div class="tip-card">
            <div class="tip-category">${tip.category}</div>
            <h3>${tip.title}</h3>
            <p>${tip.description}</p>
        </div>`;
    });
    container.innerHTML = html || '<p>Советы загружаются...</p>';
}

// ---------- Чат ----------
function setupChat() {
    const sendBtn = document.getElementById('chat-send');
    const input = document.getElementById('chat-input');
    const clearBtn = document.getElementById('clear-chat-btn'); // <-- новая строка
    
    let chatHistory = JSON.parse(localStorage.getItem('migraine_chat_history') || '[]');
    renderChatHistory(chatHistory);
    
    // --- Обработчик очистки ---
    clearBtn.addEventListener('click', () => {
        if (confirm('Удалить всю историю чата?')) {
            localStorage.removeItem('migraine_chat_history');
            chatHistory = [];
            renderChatHistory(chatHistory);
        }
    });
    
    // ... остальной код setupChat без изменений
    async function sendMessage() {
        const message = input.value.trim();
        if (!message) return;
        
        const userMsg = { role: 'user', content: message, time: new Date().toISOString() };
        chatHistory.push(userMsg);
        renderChatHistory(chatHistory);
        input.value = '';
        
        const assistantMsg = { role: 'assistant', content: '', time: new Date().toISOString(), streaming: true };
        chatHistory.push(assistantMsg);
        const msgIndex = chatHistory.length - 1;
        renderChatHistory(chatHistory);
        
        try {
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({message})
            });
            if (!response.ok) throw new Error(`HTTP error ${response.status}`);
            
            const reader = response.body.getReader();
            const decoder = new TextDecoder();
            
            while (true) {
                const {done, value} = await reader.read();
                if (done) break;
                const chunk = decoder.decode(value, {stream: true});
                const lines = chunk.split('\n');
                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const jsonStr = line.slice(6);
                        try {
                            const data = JSON.parse(jsonStr);
                            if (data.content) {
                                chatHistory[msgIndex].content += data.content;
                                renderChatHistory(chatHistory);
                            } else if (data.error) {
                                chatHistory[msgIndex].content = '❌ Ошибка: ' + data.error;
                                chatHistory[msgIndex].streaming = false;
                                renderChatHistory(chatHistory);
                            }
                        } catch (e) {}
                    }
                }
            }
            chatHistory[msgIndex].streaming = false;
            renderChatHistory(chatHistory);
        } catch (err) {
            chatHistory[msgIndex].content = '❌ Сетевая ошибка или сервер недоступен';
            chatHistory[msgIndex].streaming = false;
            renderChatHistory(chatHistory);
        }
        
        const historyToSave = chatHistory.map(({role, content, time}) => ({role, content, time}));
        localStorage.setItem('migraine_chat_history', JSON.stringify(historyToSave));
    }
    
    sendBtn.addEventListener('click', sendMessage);
    input.addEventListener('keypress', (e) => { if (e.key === 'Enter') sendMessage(); });
}

function renderChatHistory(history) {
    const container = document.getElementById('chat-history');
    if (!container) return;
    let html = '';
    history.forEach(msg => {
        const timeStr = msg.time ? new Date(msg.time).toLocaleTimeString('ru-RU', {hour:'2-digit', minute:'2-digit'}) : '';
        let content = formatMarkdown(msg.content);
        if (msg.streaming) content += '<span class="cursor-blink">▌</span>';
        html += `<div class="message ${msg.role}">
            <div class="message-content">${content}</div>
            <div class="message-time">${timeStr}</div>
        </div>`;
    });
    container.innerHTML = html;
    container.scrollTop = container.scrollHeight;
}

function formatMarkdown(text) {
    if (!text) return '';
    return text
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.+?)\*/g, '<em>$1</em>')
        .replace(/`(.+?)`/g, '<code>$1</code>')
        .replace(/\n/g, '<br>');
}

// ---------- Дневник ----------
async function loadDiary() {
    const container = document.getElementById('diary-list');
    const res = await fetch('/api/attacks');
    const attacks = await res.json();
    attacks.sort((a,b) => b.date.localeCompare(a.date) || b.id - a.id);
    
    let html = '';
    attacks.forEach(a => {
        function getIntensityColor(intensity) {
            const hue = 120 - (intensity - 1) * (120 / 9);
            const lightness = 80 - (intensity * 2);
            return `hsl(${hue}, 70%, ${lightness}%)`;
        }
        const intensityText = a.intensity + '/10';
        html += `<div class="diary-item">
            <div class="diary-info">
                <div class="diary-date">${new Date(a.date).toLocaleDateString('ru-RU')}</div>
                <div class="diary-details">
                    <span><span class="intensity-badge" style="background:${getIntensityColor(a.intensity)};"></span>${intensityText}</span>
                    <span>⏱️ ${a.duration || '?'} мин</span>
                    <span>📍 ${a.location || '—'}</span>
                </div>
            </div>
            <div>
                <button class="edit-btn" data-id="${a.id}">✏️</button>
                <button class="delete-btn" data-id="${a.id}">🗑️</button>
            </div>
        </div>`;
    });
    container.innerHTML = html || '<p>Нет записей</p>';
    
    document.querySelectorAll('.diary-item .delete-btn').forEach(btn => {
        btn.addEventListener('click', async (e) => {
            const id = btn.dataset.id;
            if (confirm('Удалить запись?')) {
                await fetch(`/api/attacks/${id}`, {method: 'DELETE'});
                await loadAttacks();
                renderCalendar();
                loadDiary();
                if (views.analytics.classList.contains('active-view')) loadAnalytics();
            }
        });
    });

    document.querySelectorAll('.diary-item .edit-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const id = btn.dataset.id;
            const attack = attacksData.find(a => a.id == id);
            if (attack) openModal(attack);
        });
    });
}

// ---------- Аналитика ----------
async function loadAnalytics() {
    const res = await fetch('/api/analytics');
    const data = await res.json();
    
    document.getElementById('stats-cards').innerHTML = `
        <div class="stat-card"><div class="stat-value">${data.total_attacks || 0}</div><div class="stat-label">Всего приступов</div></div>
        <div class="stat-card"><div class="stat-value">${data.avg_duration || 0}</div><div class="stat-label">Средняя длит. (мин)</div></div>
    `;
    
    const monthlyCtx = document.getElementById('monthly-chart').getContext('2d');
    if (monthlyChart) monthlyChart.destroy();
    monthlyChart = new Chart(monthlyCtx, {
        type: 'bar',
        data: {
            labels: data.monthly ? data.monthly.map(m => m.month) : [],
            datasets: [{
                label: 'Количество приступов',
                data: data.monthly ? data.monthly.map(m => m.count) : [],
                backgroundColor: '#9D84B7'
            }]
        }
    });
    
    const triggersCtx = document.getElementById('triggers-chart').getContext('2d');
    if (triggersChart) triggersChart.destroy();
    triggersChart = new Chart(triggersCtx, {
        type: 'pie',
        data: {
            labels: data.top_triggers ? data.top_triggers.map(t => t.name) : [],
            datasets: [{
                data: data.top_triggers ? data.top_triggers.map(t => t.count) : [],
                backgroundColor: ['#9D84B7', '#B7A4CC', '#D1C4E9', '#E1D5F0', '#EDE7F6']
            }]
        }
    });
    
    const scatterCtx = document.getElementById('sleep-scatter-chart').getContext('2d');
    if (sleepScatterChart) sleepScatterChart.destroy();
    const scatterData = data.sleep_intensity ? data.sleep_intensity.map(d => ({x: d.sleep_hours, y: d.intensity})) : [];
    sleepScatterChart = new Chart(scatterCtx, {
        type: 'scatter',
        data: {
            datasets: [{
                label: 'Интенсивность vs Часы сна',
                data: scatterData,
                backgroundColor: '#9D84B7'
            }]
        },
        options: {
            scales: {
                x: { title: { display: true, text: 'Часы сна' } },
                y: { title: { display: true, text: 'Интенсивность' }, min: 0, max: 4 }
            }
        }
    });
    
    document.getElementById('insight-text').innerText = data.insight || 'Анализ триггеров появится позже.';
}

// ---------- Настройки ----------
function renderSettings() {
    const container = document.getElementById('settings-container');
    if (!container) return;
    container.innerHTML = `
        <div class="settings-section">
            <h3>DeepSeek API Key</h3>
            <div class="form-group">
                <label>Ключ (уже встроен, можно заменить)</label>
                <input type="password" id="setting-deepseek" value="${settingsData.deepseek_api_key || 'sk-b4f32bcd534f4db9bd6ce4a4b4e4646b'}">
            </div>
            <button class="btn-primary" id="save-settings">Сохранить ключ</button>
            <p style="margin-top:8px; font-size:0.8rem; color:var(--text-light);">Ключ сохраняется локально в базе данных.</p>
        </div>
        <div class="settings-section">
            <h3>Данные</h3>
            <button class="btn-secondary" id="export-csv">📥 Экспорт в CSV</button>
            <button class="btn-secondary" id="clear-data" style="margin-top:10px;">⚠️ Удалить все данные</button>
        </div>
    `;
    document.getElementById('save-settings').addEventListener('click', saveSettings);
    document.getElementById('clear-data').addEventListener('click', clearAllData);
    document.getElementById('export-csv').addEventListener('click', () => {
        window.location.href = '/api/export/csv';
    });
}

async function saveSettings() {
    const newSettings = {
        deepseek_api_key: document.getElementById('setting-deepseek').value
    };
    await fetch('/api/settings', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(newSettings)
    });
    settingsData.deepseek_api_key = newSettings.deepseek_api_key;
    alert('Настройки сохранены');
}


async function loadPredict() {
    try {
        const res = await fetch('/api/predict');
        const data = await res.json();
        const colors = {
            'Высокий': '#FF6B6B',
            'Средний': '#FFB347',
            'Низкий': '#9D84B7'
        };
        document.getElementById('predict-info').innerHTML = `
            <p><strong>Риск: <span style="color:${colors[data.risk]}; font-size:1.2rem;">${data.risk}</span></strong></p>
            <p>Дата: ${data.tomorrow}</p>
            <p><small>${data.advice}</small></p>
            <p><small>▶ ${data.reasons.join('<br>▶ ')}</small></p>
        `;
        document.getElementById('predict-card').style.display = 'block';
    } catch (e) {
        console.log('Прогноз недоступен');
    }
}

async function clearAllData() {
    if (!confirm('Удалить ВСЕ данные о приступах? Это необратимо!')) return;
    for (let a of attacksData) {
        await fetch(`/api/attacks/${a.id}`, {method: 'DELETE'});
    }
    await loadAttacks();
    renderCalendar();
    alert('Данные удалены');
}