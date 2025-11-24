"""Буферный Telegram бот - просто сохраняет фото в Django без обработки."""
import os
import sys
import asyncio
from io import BytesIO
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
import aiohttp
import base64

load_dotenv()

BUFFER_BOT_TOKEN = os.getenv("BUFFER_BOT_TOKEN") or os.getenv("BOT_TOKEN")

# Определяем базовый URL для Django
CLOUDFLARED_URL = os.getenv("CLOUDFLARED_URL", "https://pochtoy.us")
if not CLOUDFLARED_URL.startswith("http"):
    CLOUDFLARED_URL = f"https://{CLOUDFLARED_URL}"

DJANGO_API_URL = os.getenv("DJANGO_API_URL", f"{CLOUDFLARED_URL}/photos/api/buffer-upload/")
DJANGO_BASE_URL = CLOUDFLARED_URL

# Счетчики для статистики
photo_stats = {
    'total_received': 0,
    'successfully_saved': 0,
    'errors': 0,
    'last_report_chat': None
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Буферный бот. Отправляй фото - я сохраню их для сортировки.\n\n/reprocess - переобработать все фото в буфере (распознать GG заново)")


async def reprocess_buffer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Переобработать все фото в буфере - распознать GG лейблы."""
    await update.message.reply_text("🔄 Запускаю переобработку всех фото в буфере...")
    
    try:
        detect_url = f"{DJANGO_BASE_URL}/photos/api/detect-gg-in-buffer/"
        # Отправляем запрос в Django для переобработки
        async with aiohttp.ClientSession() as session:
            async with session.post(
                detect_url,
                json={},
                timeout=aiohttp.ClientTimeout(total=300)  # 5 минут макс
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    found = data.get('found_count', 0)
                    sorting_url = f"{DJANGO_BASE_URL}/photos/sorting/"
                    await update.message.reply_text(f"✅ Готово! Распознано GG лейблов: {found}\n\nТеперь открой {sorting_url} и жми 'Автогруппировка'")
                else:
                    error_text = await resp.text()
                    await update.message.reply_text(f"❌❌❌\n\nОшибка распознавания: HTTP {resp.status}\n{error_text[:200]}")
    except Exception as e:
        await update.message.reply_text(f"❌❌❌\n\nОшибка: {e}")


async def send_report(context: ContextTypes.DEFAULT_TYPE, chat_id: int):
    """Отправляет отчет о загруженных фото."""
    total = photo_stats['total_received']
    saved = photo_stats['successfully_saved']
    errors = photo_stats['errors']
    
    text = f"📊 Загрузка завершена:\n\n"
    text += f"✅ Успешно: {saved}\n"
    if errors > 0:
        text += f"❌ Ошибок: {errors}\n"
    sorting_url = f"{DJANGO_BASE_URL}/photos/sorting/"
    text += f"\nОткрой {sorting_url} для сортировки"
    
    await context.bot.send_message(chat_id, text)


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получил фото → отправил в Django буфер."""
    try:
        if not update.message or not update.message.photo:
            return
        
        chat_id = update.effective_chat.id
        message_id = update.message.message_id
        largest = update.message.photo[-1]
        file_id = largest.file_id
        
        # Увеличиваем счетчик
        photo_stats['total_received'] += 1
        photo_stats['last_report_chat'] = chat_id
        
        # Первое фото - отправляем уведомление
        if photo_stats['total_received'] == 1:
            await update.message.reply_text("📥 Принимаю фото. Отправляй еще, потом скажу статистику...")
        
        # Скачиваем фото
        tg_file = await context.bot.get_file(file_id)
        buf = BytesIO()
        await tg_file.download_to_memory(out=buf)
        image_data = buf.getvalue()
        
        # Конвертим в base64
        img_b64 = base64.b64encode(image_data).decode('utf-8')
        
        # Быстрое распознавание GG лейбла (без полной обработки)
        # Пропускаем для ускорения - распознавание будет позже через /reprocess
        gg_label = ''
        
        # Отправляем в Django
        payload = {
            'file_id': file_id,
            'message_id': message_id,
            'chat_id': chat_id,
            'image': img_b64,
            'gg_label': gg_label,
        }
        
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(DJANGO_API_URL, json=payload, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                    if resp.status == 200:
                        print(f"✅ Photo {file_id[:20]} saved to buffer")
                        photo_stats['successfully_saved'] += 1
                        
                        # Каждые 10 фото - промежуточный отчет
                        if photo_stats['total_received'] % 10 == 0:
                            await update.message.reply_text(
                                f"📊 Принято: {photo_stats['total_received']}, "
                                f"сохранено: {photo_stats['successfully_saved']}"
                            )
                    else:
                        error_text = await resp.text()
                        print(f"❌ Django error: {resp.status} - {error_text[:200]}")
                        photo_stats['errors'] += 1
                        # Уведомляем об ошибке если их уже несколько
                        if photo_stats['errors'] == 3:
                            await update.message.reply_text(
                                f"⚠️ Проблема с сохранением в Django. "
                                f"Проверь что Django запущен по адресу: {DJANGO_BASE_URL}"
                            )
            except aiohttp.ClientError as e:
                print(f"❌ Connection error: {e}")
                photo_stats['errors'] += 1
                if photo_stats['errors'] == 3:
                    await update.message.reply_text(
                        f"⚠️ Не могу подключиться к Django. "
                        f"Проверь что Django запущен по адресу: {DJANGO_BASE_URL}"
                    )
        
        # Таймер для финального репорта (если 5 секунд нет новых фото)
        # Только если JobQueue установлен
        try:
            if hasattr(context, 'job_queue') and context.job_queue is not None:
                # Отменяем предыдущий таймер
                try:
                    for job in context.job_queue.get_jobs_by_name(f'report_{chat_id}'):
                        job.schedule_removal()
                except:
                    pass
                
                # Ставим новый таймер на 5 секунд
                # Используем замыкание чтобы передать chat_id
                async def send_report_job(c: ContextTypes.DEFAULT_TYPE):
                    await send_report(c, chat_id)
                
                context.job_queue.run_once(
                    send_report_job,
                    5,
                    name=f'report_{chat_id}'
                )
        except:
            # JobQueue не установлен - просто пропускаем таймеры
            pass
                    
    except Exception as e:
        print(f"Error in handle_photo: {e}")
        photo_stats['errors'] += 1
        import traceback
        traceback.print_exc()
        # Notify user about critical error
        try:
            await update.message.reply_text(f"❌❌❌\n\nОшибка загрузки фото:\n{str(e)[:200]}")
        except:
            pass


def main():
    if not BUFFER_BOT_TOKEN:
        print("❌ BUFFER_BOT_TOKEN not set")
        print("   Добавь BUFFER_BOT_TOKEN в .env файл")
        return
    
    print("Starting Buffer Bot...")
    print(f"Django URL: {DJANGO_BASE_URL}")
    print(f"API URL: {DJANGO_API_URL}")
    
    app = Application.builder().token(BUFFER_BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reprocess", reprocess_buffer))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    
    print("✅ Buffer Bot started. Listening for photos...")
    app.run_polling()


if __name__ == "__main__":
    main()

