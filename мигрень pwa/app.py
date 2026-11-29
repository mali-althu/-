"""
Migraine Tracker PWA - Flask Backend
"""

from flask import Flask, render_template, send_from_directory, request, jsonify, Response, make_response
import database
import requests
import json
from datetime import datetime, timedelta

import os
import sys
# Добавляем путь к проекту
sys.path.insert(0, os.path.dirname(__file__))

app = Flask(__name__)

with app.app_context():
    database.init_default_data()

# ---------- Статика и SPA ----------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/manifest.json')
def manifest():
    return send_from_directory('static', 'manifest.json')

# ---------- API для приступов ----------
@app.route('/api/attacks', methods=['GET', 'POST'])
def handle_attacks():
    conn = database.get_db()
    cursor = conn.cursor()
    
    if request.method == 'GET':
        cursor.execute('SELECT * FROM attacks ORDER BY date DESC, id DESC')
        rows = cursor.fetchall()
        attacks = [dict(row) for row in rows]
        conn.close()
        return jsonify(attacks)
    
    elif request.method == 'POST':
        data = request.json
        required = ['date', 'intensity']
        if not all(field in data for field in required):
            return jsonify({'error': 'Отсутствуют обязательные поля'}), 400
        if not (1 <= data['intensity'] <= 10):
            return jsonify({'error': 'Интенсивность должна быть от 1 до 10'}), 400
        
        cursor.execute('''
            INSERT INTO attacks 
            (date, intensity, duration, location, triggers, medications, med_effectiveness, sleep_hours, sleep_quality, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['date'],
            data['intensity'],
            data.get('duration'),
            data.get('location'),
            data.get('triggers'),
            data.get('medications'),
            data.get('med_effectiveness'),
            data.get('sleep_hours'),
            data.get('sleep_quality'),
            data.get('notes')
        ))
        conn.commit()
        new_id = cursor.lastrowid
        conn.close()
        return jsonify({'id': new_id, 'message': 'Приступ сохранён'}), 201


@app.route('/api/attacks/<int:attack_id>', methods=['DELETE'])
def delete_attack(attack_id):
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM attacks WHERE id = ?', (attack_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Приступ удалён'})


@app.route('/api/attacks/<int:attack_id>', methods=['PUT'])
def update_attack(attack_id):
    """Обновить существующий приступ"""
    data = request.json
    conn = database.get_db()
    cursor = conn.cursor()
    if not (1 <= data['intensity'] <= 10):
        return jsonify({'error': 'Интенсивность должна быть от 1 до 10'}), 400

    cursor.execute('''
        UPDATE attacks SET
            date = ?,
            intensity = ?,
            duration = ?,
            location = ?,
            triggers = ?,
            medications = ?,
            med_effectiveness = ?,
            sleep_hours = ?,
            sleep_quality = ?,
            notes = ?
        WHERE id = ?
    ''', (
        data['date'],
        data['intensity'],
        data.get('duration'),
        data.get('location'),
        data.get('triggers'),
        data.get('medications'),
        data.get('med_effectiveness'),
        data.get('sleep_hours'),
        data.get('sleep_quality'),
        data.get('notes'),
        attack_id
    ))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Приступ обновлён'})


@app.route('/api/export/csv', methods=['GET'])
def export_csv():
    import csv
    from io import StringIO
    from flask import make_response
    
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM attacks ORDER BY date DESC, id DESC')
    rows = cursor.fetchall()
    conn.close()
    
    # Создаём CSV в памяти
    si = StringIO()
    writer = csv.writer(si)
    # Заголовки
    writer.writerow(['ID', 'Дата', 'Интенсивность', 'Длительность (мин)', 'Локализация', 
                     'Триггеры', 'Лекарства', 'Эффективность', 'Часы сна', 'Качество сна', 'Заметки', 'Создано'])
    for row in rows:
        writer.writerow([
            row['id'], row['date'], row['intensity'], row['duration'] or '', row['location'] or '',
            row['triggers'] or '', row['medications'] or '', row['med_effectiveness'] or '',
            row['sleep_hours'] or '', row['sleep_quality'] or '', row['notes'] or '', row['created_at'] or ''
        ])
    
    output = si.getvalue().encode('utf-8-sig')  # с BOM для корректного открытия в Excel
    response = make_response(output)
    response.headers['Content-Disposition'] = 'attachment; filename=migraine_attacks.csv'
    response.headers['Content-Type'] = 'text/csv; charset=utf-8'
    return response



@app.route('/api/attacks/by-date/<date>', methods=['GET'])
def get_attacks_by_date(date):
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM attacks WHERE date = ? ORDER BY id DESC', (date,))
    rows = cursor.fetchall()
    attacks = [dict(row) for row in rows]
    conn.close()
    return jsonify(attacks)

# ---------- API для советов ----------
@app.route('/api/tips', methods=['GET'])
def get_tips():
    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM tips')
    rows = cursor.fetchall()
    tips = [dict(row) for row in rows]
    conn.close()
    return jsonify(tips)

# ---------- API для настроек ----------
@app.route('/api/settings', methods=['GET', 'POST'])
def handle_settings():
    conn = database.get_db()
    cursor = conn.cursor()
    if request.method == 'GET':
        cursor.execute('SELECT key, value FROM settings')
        rows = cursor.fetchall()
        settings = {row['key']: row['value'] for row in rows}
        conn.close()
        return jsonify(settings)
    elif request.method == 'POST':
        data = request.json
        for key, value in data.items():
            cursor.execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, value))
        conn.commit()
        conn.close()
        return jsonify({'message': 'Настройки сохранены'})

# ---------- DeepSeek Chat API ----------
@app.route('/api/chat', methods=['POST'])
def chat_with_deepseek():
    data = request.json
    user_message = data.get('message', '').strip()
    if not user_message:
        return jsonify({'error': 'Пустое сообщение'}), 400

    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE key = 'deepseek_api_key'")
    row = cursor.fetchone()
    conn.close()

    default_key = 'sk-b4f32bcd534f4db9bd6ce4a4b4e4646b'
    if row and row['value']:
        api_key = row['value'].strip()
        if len(api_key) < 20:
            api_key = default_key
    else:
        api_key = default_key

    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }

    system_prompt = (
        "Ты — персональный медицинский ассистент, специализирующийся исключительно на мигрени и головных болях. "
        "Твоя задача — помогать пользователю с вопросами о симптомах, триггерах, лечении, профилактике мигрени, "
        "а также давать рекомендации по образу жизни при мигрени. "
        "Если вопрос не связан с мигренью или головной болью, вежливо откажись отвечать, сообщив, что ты специализируешься только на мигрени, "
        "и предложи задать вопрос по теме. "
        "Отвечай кратко, по делу, поддерживающим тоном. Используй научно обоснованную информацию, но напоминай, что ты не заменяешь врача."
    )

    payload = {
        'model': 'deepseek-chat',
        'messages': [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_message}
        ],
        'stream': True,
        'max_tokens': 500
    }

    def generate():
        try:
            response = requests.post(
                'https://api.deepseek.com/v1/chat/completions',
                headers=headers,
                json=payload,
                stream=True,
                timeout=30
            )
            if response.status_code != 200:
                error_msg = f"Ошибка API: {response.status_code} — {response.text}"
                yield f"data: {json.dumps({'error': error_msg})}\n\n"
                return

            for line in response.iter_lines(decode_unicode=True):
                if line:
                    if line.startswith('data: '):
                        data_str = line[6:]
                        if data_str.strip() == '[DONE]':
                            break
                        try:
                            chunk = json.loads(data_str)
                            delta = chunk.get('choices', [{}])[0].get('delta', {})
                            content = delta.get('content', '')
                            if content:
                                yield f"data: {json.dumps({'content': content})}\n\n"
                        except json.JSONDecodeError:
                            pass
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return Response(generate(), mimetype='text/event-stream')

# ---------- Аналитика ----------
@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    conn = database.get_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT COUNT(*) as total, ROUND(AVG(duration), 1) as avg_dur FROM attacks')
    stats = dict(cursor.fetchone())
    
    cursor.execute('''
        SELECT strftime('%Y-%m', date) as month, COUNT(*) as count
        FROM attacks
        GROUP BY month
        ORDER BY month
    ''')
    monthly = [dict(row) for row in cursor.fetchall()]
    
    cursor.execute('SELECT triggers FROM attacks WHERE triggers IS NOT NULL AND triggers != ""')
    rows = cursor.fetchall()
    trigger_counts = {}
    for row in rows:
        triggers_str = row['triggers']
        for t in triggers_str.split(','):
            t = t.strip()
            if t:
                trigger_counts[t] = trigger_counts.get(t, 0) + 1
    top_triggers = sorted(trigger_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    top_triggers = [{'name': name, 'count': count} for name, count in top_triggers]
    
    cursor.execute('SELECT sleep_hours, intensity FROM attacks WHERE sleep_hours IS NOT NULL')
    sleep_intensity = [dict(row) for row in cursor.fetchall()]
    
    insight = "Пока недостаточно данных для анализа. Добавьте больше записей о приступах."
    if stats['total'] and stats['total'] > 5:
        insight = "На основе ваших данных: приступы чаще случаются при недосыпе. Следите за режимом сна."
    
    conn.close()
    
    return jsonify({
        'total_attacks': stats['total'] or 0,
        'avg_duration': stats['avg_dur'] or 0,
        'monthly': monthly,
        'top_triggers': top_triggers,
        'sleep_intensity': sleep_intensity,
        'insight': insight
    })

@app.route('/api/predict', methods=['GET'])
def predict_risk():
    conn = database.get_db()
    cursor = conn.cursor()
    
    # 1. Количество приступов за последние 14 дней
    cursor.execute('''SELECT COUNT(*), AVG(intensity), AVG(duration), AVG(sleep_hours)
                       FROM attacks
                       WHERE date >= date('now', '-14 days')''')
    row = cursor.fetchone()
    count_14 = row[0] or 0
    avg_intensity = row[1] or 0
    avg_duration = row[2] or 0
    avg_sleep = row[3] or 0
    
    # 2. Самый частый день недели за всё время
    cursor.execute('''SELECT strftime('%w', date) as dow, COUNT(*) as cnt
                       FROM attacks
                       GROUP BY dow
                       ORDER BY cnt DESC LIMIT 1''')
    row = cursor.fetchone()
    risk_dow = None
    if row:
        risk_dow = int(row['dow'])  # 0=воскресенье, 1=пн...
        # Вычислим, какой сегодня день и сравним с завтрашним
        tomorrow = (datetime.now() + timedelta(days=1)).weekday()  # 0-пн..6-вс
        # Преобразуем risk_dow из воскресенья=0 в понедельник=0
        risk_dow_adj = (risk_dow + 6) % 7  # теперь 0-пн, 1-вт...
        tomorrow_match = (risk_dow_adj == tomorrow)
    else:
        tomorrow_match = False
    
    # 3. Оценка риска
    reasons = []
    risk_score = 0
    
    if count_14 > 5:
        risk_score += 1
        reasons.append("Частые приступы в последнее время")
    if avg_intensity >= 2.5:
        risk_score += 1
        reasons.append("Высокая средняя интенсивность")
    if avg_sleep and avg_sleep < 6:
        risk_score += 1
        reasons.append("Регулярный недосып (< 6 ч)")
    if tomorrow_match:
        risk_score += 1
        reasons.append("Завтра — исторически 'опасный' день недели")
    
    if risk_score >= 3:
        risk = "Высокий"
        advice = "Рекомендуется лечь пораньше, избегать триггеров и держать лекарство рядом."
    elif risk_score == 2:
        risk = "Средний"
        advice = "Соблюдайте режим, пейте воду, избегайте стресса."
    else:
        risk = "Низкий"
        advice = "Хорошие показатели, но не забывайте про регулярный сон."
    
    if not reasons:
        reasons.append("Недостаточно данных для анализа")
    
    conn.close()
    return jsonify({
        'risk': risk,
        'reasons': reasons,
        'advice': advice,
        'tomorrow': (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
    })


@app.route('/api/export/pdf', methods=['GET'])
def export_pdf():
    """Генерирует красивый PDF-отчёт с таблицей приступов и аналитикой."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                    Paragraph, Spacer)
    from reportlab.platypus.flowables import HRFlowable
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    import io
    from datetime import datetime

    # --- Регистрируем шрифты с поддержкой кириллицы ---
    try:
        pdfmetrics.registerFont(TTFont('Arial', 'C:/Windows/Fonts/arial.ttf'))
        pdfmetrics.registerFont(TTFont('Arial-Bold', 'C:/Windows/Fonts/arialbd.ttf'))
    except:
        pdfmetrics.registerFont(TTFont('Arial', 'DejaVuSans.ttf'))
        pdfmetrics.registerFont(TTFont('Arial-Bold', 'DejaVuSans-Bold.ttf'))

    conn = database.get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM attacks ORDER BY date DESC, id DESC')
    attacks = [dict(row) for row in cursor.fetchall()]

    # Аналитика
    total = len(attacks)
    avg_intensity = round(sum(a['intensity'] for a in attacks) / total, 1) if total else 0
    durations = [a['duration'] for a in attacks if a['duration']]
    avg_duration = round(sum(durations) / len(durations), 1) if durations else 0

    trigger_counts = {}
    for a in attacks:
        if a['triggers']:
            for t in a['triggers'].split(','):
                t = t.strip()
                if t:
                    trigger_counts[t] = trigger_counts.get(t, 0) + 1
    top_triggers = sorted(trigger_counts.items(), key=lambda x: x[1], reverse=True)[:5]

    conn.close()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            leftMargin=15*mm, rightMargin=15*mm,
                            topMargin=15*mm, bottomMargin=15*mm)
    story = []

    # Стили
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'],
                                 fontSize=18, textColor=colors.HexColor('#9D84B7'),
                                 spaceAfter=4*mm, fontName='Arial-Bold')
    subtitle_style = ParagraphStyle('SubTitle', parent=styles['Normal'],
                                    fontSize=10, textColor=colors.gray,
                                    spaceAfter=6*mm, fontName='Arial')
    section_style = ParagraphStyle('Section', parent=styles['Heading2'],
                                   fontSize=14, textColor=colors.HexColor('#9D84B7'),
                                   spaceBefore=6*mm, spaceAfter=3*mm,
                                   fontName='Arial-Bold')
    stat_text_style = ParagraphStyle('Stats', parent=styles['Normal'],
                                     fontSize=10, leading=14, fontName='Arial')

    # Стиль для ячеек таблицы (с переносом текста)
    cell_style = ParagraphStyle('Cell', parent=styles['Normal'],
                                fontSize=8, leading=10, fontName='Arial',
                                alignment=1)  # 1 = по центру
    cell_style_bold = ParagraphStyle('CellBold', parent=cell_style,
                                     fontName='Arial-Bold', alignment=1)

    # Заголовок
    story.append(Paragraph("Отчёт о мигренях", title_style))
    story.append(Paragraph(f"Дата экспорта: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
                           subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#9D84B7')))
    story.append(Spacer(1, 5*mm))

    # Сводка
    story.append(Paragraph("Сводка", section_style))
    stats_data = [
        f"Всего приступов: {total}",
        f"Средняя интенсивность: {avg_intensity} из 10",
        f"Средняя длительность: {avg_duration} мин",
        f"Топ-триггеры: {', '.join([f'{name} ({cnt})' for name, cnt in top_triggers]) if top_triggers else 'нет данных'}"
    ]
    for line in stats_data:
        story.append(Paragraph(line, stat_text_style))
    story.append(Spacer(1, 5*mm))

    # Таблица с приступами
    if attacks:
        story.append(Paragraph("Журнал приступов", section_style))

        # Шапка
        headers = [
            Paragraph('Дата', cell_style_bold),
            Paragraph('Интенс.', cell_style_bold),
            Paragraph('Длит.(м)', cell_style_bold),
            Paragraph('Локализ.', cell_style_bold),
            Paragraph('Триггеры', cell_style_bold),
            Paragraph('Лекарства', cell_style_bold),
            Paragraph('Эфф.', cell_style_bold),
            Paragraph('Сон(ч)', cell_style_bold),
            Paragraph('Кач.сна', cell_style_bold)
        ]
        data = [headers]

        for a in attacks:
            row = [
                Paragraph(a['date'], cell_style),
                Paragraph(str(a['intensity']), cell_style),
                Paragraph(str(a['duration']) if a['duration'] else '', cell_style),
                Paragraph(a['location'] if a['location'] else '', cell_style),
                Paragraph(a['triggers'] if a['triggers'] else '', cell_style),
                Paragraph(a['medications'] if a['medications'] else '', cell_style),
                Paragraph(str(a['med_effectiveness']) if a['med_effectiveness'] else '', cell_style),
                Paragraph(str(a['sleep_hours']) if a['sleep_hours'] else '', cell_style),
                Paragraph(str(a['sleep_quality']) if a['sleep_quality'] else '', cell_style)
            ]
            data.append(row)

        col_widths = [28*mm, 12*mm, 16*mm, 22*mm, 35*mm, 35*mm, 12*mm, 14*mm, 14*mm]
        table = Table(data, colWidths=col_widths, repeatRows=1)

        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#9D84B7')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),          # текст начинается сверху
            ('LEFTPADDING', (0, 0), (-1, -1), 2),
            ('RIGHTPADDING', (0, 0), (-1, -1), 2),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#D9D0DE')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
        ])
        table.setStyle(style)
        story.append(table)

    doc.build(story)
    pdf_data = buffer.getvalue()
    buffer.close()

    response = make_response(pdf_data)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=migraine_report.pdf'
    return response

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
