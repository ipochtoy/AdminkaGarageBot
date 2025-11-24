# 📦 @Pochtabotbotbot - Буферный бот для AdminkaGarage

> Telegram бот для быстрой загрузки фото в буфер AdminkaGarage. Интегрируется с Django админкой.

## 📋 Описание

Буферный бот - это простой Telegram бот, который:
- Принимает фото от пользователя
- Отправляет их в Django API (AdminkaGarage)
- Сохраняет в буфер для последующей обработки
- Автоматически распознает GG-лейблы
- Умеет переобработать все фото в буфере

Это **упрощенная версия** основного бота без декодирования баркодов и AI-анализа. Нужен для быстрой загрузки большого количества фото.

## 🎯 Основные возможности

✅ Прием фото из Telegram  
✅ Отправка в Django API (AdminkaGarage)  
✅ Автоматическое распознавание GG-лейблов  
✅ Команда `/reprocess` - переобработать все фото в буфере  
✅ Статистика по загруженным фото  
✅ Простая настройка (всего 2 переменные в .env)

## 🚀 Установка

### Требования
- Python 3.9+
- Telegram Bot Token
- Работающий AdminkaGarage (Django)

### Шаг 1: Создай бота в Telegram

1. Открой [@BotFather](https://t.me/BotFather)
2. Отправь `/newbot`
3. Придумай имя: например `My Shoes Buffer Bot`
4. Придумай username: например `MyShoes_buffer_bot`
5. Получи токен (например: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`)

### Шаг 2: Настрой проект

```bash
# Клонируй/распакуй проект
cd shoesbot

# Создай виртуальное окружение
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Установи зависимости
pip install -r requirements.txt
```

### Шаг 3: Настрой .env

Создай файл `.env`:

```env
# Telegram Bot Token (от @BotFather)
BUFFER_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz

# URL твоего AdminkaGarage (где запущен Django)
CLOUDFLARED_URL=https://your-domain.com
# или для локального тестирования:
# CLOUDFLARED_URL=http://localhost:8000
```

**Важно:** 
- `BUFFER_BOT_TOKEN` - токен от @BotFather
- `CLOUDFLARED_URL` - URL где запущен AdminkaGarage

### Шаг 4: Запусти бота

```bash
# Активируй venv
source .venv/bin/activate

# Запусти бота
python buffer_bot.py
```

Бот запустится и будет слушать сообщения.

## 📖 Использование

### Команды бота:

- **`/start`** - начать работу с ботом
- **`/reprocess`** - переобработать все фото в буфере (распознать GG-лейблы заново)

### Как работать:

1. Открой бота в Telegram
2. Отправь `/start`
3. Отправляй фото товаров (по одному или группой)
4. Бот сохранит их в буфер AdminkaGarage
5. Зайди в админку → "Буфер фото" → увидишь загруженные фото
6. Выбери фото → "Создать карточку" → бот создаст карточку товара

### Переобработка буфера:

Если нужно заново распознать GG-лейблы на всех фото в буфере:
1. Отправь боту `/reprocess`
2. Бот переобработает все фото и покажет статистику

## 🔧 Настройка на production

### Вариант 1: systemd (Linux)

Создай файл `/etc/systemd/system/buffer-bot.service`:

```ini
[Unit]
Description=Buffer Bot for AdminkaGarage
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/shoesbot
Environment="PATH=/path/to/shoesbot/.venv/bin"
ExecStart=/path/to/shoesbot/.venv/bin/python buffer_bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Запусти:
```bash
sudo systemctl daemon-reload
sudo systemctl enable buffer-bot
sudo systemctl start buffer-bot
sudo systemctl status buffer-bot
```

### Вариант 2: Docker

Создай `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY buffer_bot.py .
COPY .env .

CMD ["python", "buffer_bot.py"]
```

Запусти:
```bash
docker build -t buffer-bot .
docker run -d --name buffer-bot --restart always buffer-bot
```

### Вариант 3: Supervisor

Конфиг `/etc/supervisor/conf.d/buffer-bot.conf`:

```ini
[program:buffer-bot]
command=/path/to/shoesbot/.venv/bin/python buffer_bot.py
directory=/path/to/shoesbot
user=your-user
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/var/log/buffer-bot.log
```

## 🔍 Логи и отладка

### Просмотр логов:

```bash
# systemd
sudo journalctl -u buffer-bot -f

# Supervisor
tail -f /var/log/buffer-bot.log

# Docker
docker logs -f buffer-bot
```

### Проблемы и решения:

**Проблема:** "Бот не отвечает"
```bash
# Проверь что бот запущен
ps aux | grep buffer_bot

# Проверь логи
tail -f /path/to/shoesbot/*.log
```

**Проблема:** "Фото не сохраняются"
```bash
# Проверь URL AdminkaGarage в .env
curl https://your-domain.com/photos/api/buffer-upload/

# Проверь что Django запущен
curl https://your-domain.com/admin/
```

**Проблема:** "ImportError: No module named 'telegram'"
```bash
# Переустанови зависимости
source .venv/bin/activate
pip install -r requirements.txt
```

## 📊 Интеграция с AdminkaGarage

Бот отправляет фото на API endpoint:
```
POST https://your-domain.com/photos/api/buffer-upload/
```

Формат запроса:
```json
{
  "photo": "base64_encoded_image",
  "file_id": "telegram_file_id",
  "message_id": 12345,
  "chat_id": 123456789
}
```

AdminkaGarage принимает фото и:
1. Сохраняет в таблицу `PhotoBuffer`
2. Автоматически распознает GG-лейблы
3. Показывает в админке → "Буфер фото"

## 🔐 Безопасность

- ⚠️ **Не коммить .env** с реальными токенами
- ⚠️ Используй HTTPS для CLOUDFLARED_URL
- ⚠️ Ограничь доступ к API только для бота (IP whitelist)
- ⚠️ Регулярно обновляй зависимости: `pip install -U -r requirements.txt`

## 📦 Структура проекта

```
shoesbot/
├── buffer_bot.py          # Основной файл бота
├── requirements.txt       # Зависимости Python
├── .env                   # Конфигурация (не в git!)
├── .venv/                # Виртуальное окружение
└── README_BUFFER_BOT.md  # Эта инструкция
```

## 🤝 Связь с основным проектом

Buffer Bot работает вместе с:
- **AdminkaGarage** (Django) - принимает фото и сохраняет в буфер
- **Filament Admin** - веб-интерфейс для управления буфером

Workflow:
1. Пользователь → отправляет фото в @Pochtabotbotbot
2. Бот → отправляет в AdminkaGarage API
3. AdminkaGarage → сохраняет в буфер + распознает GG
4. Админ → заходит в админку → создает карточки товаров

## 📝 Changelog

### v1.0 (текущая)
- ✅ Базовый функционал загрузки фото
- ✅ Команда /reprocess
- ✅ Автоматическое распознавание GG
- ✅ Статистика загрузок

## 📞 Поддержка

Если что-то не работает:
1. Проверь логи бота
2. Проверь что AdminkaGarage запущен
3. Проверь .env файл (токен и URL)
4. Проверь версию Python (должна быть 3.9+)

## 📄 Лицензия

MIT License

---

**Версия**: 1.0  
**Дата**: 24 ноября 2025

Made with ❤️ for garage sales

