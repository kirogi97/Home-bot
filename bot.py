import os
import logging
from pathlib import Path
from datetime import datetime, timedelta
from dotenv import load_dotenv
from telegram import Update, Document
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import requests
import json

# Load environment variables
load_dotenv()

# Configuration
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_USER_ID = int(os.getenv("ALLOWED_USER_ID", "0"))
OLLAMA_API_URL = os.getenv("OLLAMA_API_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama2")
FILES_DIR = Path(os.getenv("FILES_DIR", "/app/data/files"))
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "10"))

# Setup logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Ensure files directory exists
FILES_DIR.mkdir(parents=True, exist_ok=True)

# Initialize scheduler
scheduler = BackgroundScheduler()
scheduler.start()


def is_authorized(user_id: int) -> bool:
    """Check if user is authorized."""
    return user_id == ALLOWED_USER_ID


async def check_auth(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check if user is authorized."""
    if not is_authorized(update.effective_user.id):
        logger.warning(f"Unauthorized access attempt from user {update.effective_user.id}")
        return False
    return True


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    if not await check_auth(update, context):
        return
    
    welcome_message = """
🤖 *Welcome to Your Personal Ops Assistant!*

Available commands:
📝 *Reminders & Scheduling*
/remind <minutes> <message> - Set a reminder
/schedule <cron> <message> - Schedule recurring task
/list_jobs - List all scheduled jobs
/cancel_job <job_id> - Cancel a scheduled job

📁 *File Manager*
/list_files - List all files
/read_file <filename> - Read file content
/upload - Upload a file (send as document)
/delete_file <filename> - Delete a file

🧠 *LLM Assistant*
/ask <question> - Ask the local LLM
/chat <message> - Chat with the LLM

📋 *General*
/help - Show this help message
/status - Show bot status
"""
    await update.message.reply_text(welcome_message, parse_mode="Markdown")


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    if not await check_auth(update, context):
        return
    await start(update, context)


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command."""
    if not await check_auth(update, context):
        return
    
    # Check Ollama availability
    ollama_status = "✅ Connected"
    try:
        response = requests.get(f"{OLLAMA_API_URL}/api/tags", timeout=5)
        if response.status_code != 200:
            ollama_status = "❌ Error"
    except Exception as e:
        ollama_status = f"❌ Not available: {str(e)}"
    
    jobs_count = len(scheduler.get_jobs())
    files_count = len(list(FILES_DIR.glob("*")))
    
    status_message = f"""
📊 *Bot Status*

🔐 Authorized User: {ALLOWED_USER_ID}
🧠 LLM (Ollama): {ollama_status}
📁 Files: {files_count}
⏰ Scheduled Jobs: {jobs_count}
"""
    await update.message.reply_text(status_message, parse_mode="Markdown")


# ========== REMINDER & SCHEDULING FUNCTIONS ==========

async def send_reminder(context: ContextTypes.DEFAULT_TYPE):
    """Send reminder message."""
    job = context.job
    await context.bot.send_message(
        chat_id=job.chat_id,
        text=f"⏰ Reminder: {job.data['message']}"
    )


async def remind_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set a reminder. Usage: /remind <minutes> <message>"""
    if not await check_auth(update, context):
        return
    
    try:
        if len(context.args) < 2:
            await update.message.reply_text("Usage: /remind <minutes> <message>")
            return
        
        minutes = int(context.args[0])
        message = " ".join(context.args[1:])
        
        # Schedule the reminder
        when = datetime.now() + timedelta(minutes=minutes)
        job = context.job_queue.run_once(
            send_reminder,
            when=when,
            chat_id=update.effective_chat.id,
            name=f"reminder_{update.effective_chat.id}_{datetime.now().timestamp()}",
            data={"message": message}
        )
        
        await update.message.reply_text(
            f"✅ Reminder set for {minutes} minutes from now:\n'{message}'"
        )
    except (ValueError, IndexError) as e:
        await update.message.reply_text(f"Error: {str(e)}\nUsage: /remind <minutes> <message>")


async def schedule_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Schedule a recurring task. Usage: /schedule <cron_expression> <message>"""
    if not await check_auth(update, context):
        return
    
    try:
        if len(context.args) < 2:
            await update.message.reply_text(
                "Usage: /schedule <cron> <message>\n"
                "Example: /schedule '0 9 * * *' Good morning!"
            )
            return
        
        cron_expr = context.args[0]
        message = " ".join(context.args[1:])
        
        # Parse cron expression (minute hour day month day_of_week)
        parts = cron_expr.split()
        if len(parts) != 5:
            await update.message.reply_text(
                "Invalid cron expression. Use format: 'minute hour day month day_of_week'\n"
                "Example: '0 9 * * *' for daily at 9 AM"
            )
            return
        
        job_id = f"cron_{update.effective_chat.id}_{datetime.now().timestamp()}"
        chat_id = update.effective_chat.id
        bot = context.bot
        
        # Create a synchronous wrapper for APScheduler
        def cron_job_wrapper():
            import asyncio
            try:
                # Run async send_message in sync context
                asyncio.run(bot.send_message(
                    chat_id=chat_id,
                    text=f"⏰ Scheduled: {message}"
                ))
            except Exception as e:
                logger.error(f"Error in cron job {job_id}: {e}")
        
        scheduler.add_job(
            cron_job_wrapper,
            CronTrigger.from_crontab(cron_expr),
            id=job_id,
            name=message
        )
        
        await update.message.reply_text(
            f"✅ Recurring task scheduled (ID: {job_id}):\n"
            f"Cron: {cron_expr}\n"
            f"Message: {message}"
        )
    except Exception as e:
        await update.message.reply_text(f"Error scheduling task: {str(e)}")


async def list_jobs_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List all scheduled jobs."""
    if not await check_auth(update, context):
        return
    
    jobs = scheduler.get_jobs()
    
    if not jobs:
        await update.message.reply_text("No scheduled jobs.")
        return
    
    job_list = "📋 *Scheduled Jobs:*\n\n"
    for job in jobs:
        job_list += f"• ID: `{job.id}`\n"
        job_list += f"  Name: {job.name}\n"
        job_list += f"  Next run: {job.next_run_time}\n\n"
    
    await update.message.reply_text(job_list, parse_mode="Markdown")


async def cancel_job_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel a scheduled job. Usage: /cancel_job <job_id>"""
    if not await check_auth(update, context):
        return
    
    if len(context.args) != 1:
        await update.message.reply_text("Usage: /cancel_job <job_id>")
        return
    
    job_id = context.args[0]
    
    try:
        scheduler.remove_job(job_id)
        await update.message.reply_text(f"✅ Job {job_id} cancelled.")
    except Exception as e:
        await update.message.reply_text(f"Error: {str(e)}")


# ========== FILE MANAGER FUNCTIONS ==========

def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent directory traversal."""
    return os.path.basename(filename)


async def list_files_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List all files in the files directory."""
    if not await check_auth(update, context):
        return
    
    files = list(FILES_DIR.glob("*"))
    
    if not files:
        await update.message.reply_text("No files found.")
        return
    
    file_list = "📁 *Files:*\n\n"
    for file in files:
        if file.is_file():
            size = file.stat().st_size
            size_str = f"{size / 1024:.2f} KB" if size < 1024 * 1024 else f"{size / (1024 * 1024):.2f} MB"
            file_list += f"• `{file.name}` ({size_str})\n"
    
    await update.message.reply_text(file_list, parse_mode="Markdown")


async def read_file_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Read file content. Usage: /read_file <filename>"""
    if not await check_auth(update, context):
        return
    
    if len(context.args) != 1:
        await update.message.reply_text("Usage: /read_file <filename>")
        return
    
    filename = sanitize_filename(context.args[0])
    file_path = FILES_DIR / filename
    
    if not file_path.exists():
        await update.message.reply_text(f"File '{filename}' not found.")
        return
    
    try:
        file_size = file_path.stat().st_size
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read(4096)  # Limit to first 4KB
            if file_size > 4096:
                content += "\n... (truncated)"
        
        await update.message.reply_text(f"📄 *{filename}*\n\n```\n{content}\n```", parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"Error reading file: {str(e)}")


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle file uploads."""
    if not await check_auth(update, context):
        return
    
    document = update.message.document
    
    # Check file size
    if document.file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
        await update.message.reply_text(
            f"File too large. Maximum size: {MAX_FILE_SIZE_MB} MB"
        )
        return
    
    filename = sanitize_filename(document.file_name)
    file_path = FILES_DIR / filename
    
    try:
        file = await context.bot.get_file(document.file_id)
        await file.download_to_drive(file_path)
        
        size_str = f"{document.file_size / 1024:.2f} KB"
        await update.message.reply_text(f"✅ File saved: `{filename}` ({size_str})", parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"Error saving file: {str(e)}")


async def delete_file_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Delete a file. Usage: /delete_file <filename>"""
    if not await check_auth(update, context):
        return
    
    if len(context.args) != 1:
        await update.message.reply_text("Usage: /delete_file <filename>")
        return
    
    filename = sanitize_filename(context.args[0])
    file_path = FILES_DIR / filename
    
    if not file_path.exists():
        await update.message.reply_text(f"File '{filename}' not found.")
        return
    
    try:
        file_path.unlink()
        await update.message.reply_text(f"✅ File deleted: `{filename}`", parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"Error deleting file: {str(e)}")


# ========== LLM FUNCTIONS ==========

async def ask_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ask the LLM a question. Usage: /ask <question>"""
    if not await check_auth(update, context):
        return
    
    if len(context.args) < 1:
        await update.message.reply_text("Usage: /ask <question>")
        return
    
    question = " ".join(context.args)
    
    await update.message.reply_text("🤔 Thinking...")
    
    try:
        response = requests.post(
            f"{OLLAMA_API_URL}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": question,
                "stream": False
            },
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            answer = result.get("response", "No response from LLM")
            
            # Split long messages
            if len(answer) > 4000:
                answer = answer[:4000] + "... (truncated)"
            
            await update.message.reply_text(f"🧠 *Answer:*\n\n{answer}", parse_mode="Markdown")
        else:
            await update.message.reply_text(f"Error: LLM returned status {response.status_code}")
    except requests.exceptions.Timeout:
        await update.message.reply_text("Error: LLM request timed out")
    except Exception as e:
        await update.message.reply_text(f"Error connecting to LLM: {str(e)}")


async def chat_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Chat with the LLM. Usage: /chat <message>"""
    if not await check_auth(update, context):
        return
    
    if len(context.args) < 1:
        await update.message.reply_text("Usage: /chat <message>")
        return
    
    message = " ".join(context.args)
    
    await update.message.reply_text("💬 ...")
    
    try:
        response = requests.post(
            f"{OLLAMA_API_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "user", "content": message}
                ],
                "stream": False
            },
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            answer = result.get("message", {}).get("content", "No response from LLM")
            
            # Split long messages
            if len(answer) > 4000:
                answer = answer[:4000] + "... (truncated)"
            
            await update.message.reply_text(answer)
        else:
            await update.message.reply_text(f"Error: LLM returned status {response.status_code}")
    except requests.exceptions.Timeout:
        await update.message.reply_text("Error: LLM request timed out")
    except Exception as e:
        await update.message.reply_text(f"Error connecting to LLM: {str(e)}")


def main():
    """Start the bot."""
    if not TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not set!")
        return
    
    if ALLOWED_USER_ID == 0:
        logger.error("ALLOWED_USER_ID not set!")
        return
    
    logger.info(f"Starting bot for authorized user: {ALLOWED_USER_ID}")
    
    # Create application
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Register handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("status", status_command))
    
    # Reminder & Scheduling
    application.add_handler(CommandHandler("remind", remind_command))
    application.add_handler(CommandHandler("schedule", schedule_command))
    application.add_handler(CommandHandler("list_jobs", list_jobs_command))
    application.add_handler(CommandHandler("cancel_job", cancel_job_command))
    
    # File Manager
    application.add_handler(CommandHandler("list_files", list_files_command))
    application.add_handler(CommandHandler("read_file", read_file_command))
    application.add_handler(CommandHandler("delete_file", delete_file_command))
    application.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    
    # LLM
    application.add_handler(CommandHandler("ask", ask_command))
    application.add_handler(CommandHandler("chat", chat_command))
    
    # Start bot
    logger.info("Bot started successfully!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
