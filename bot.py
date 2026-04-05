import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from app.utils.pdf_utils import extract_text_from_pdf
from app.services.ai_service import generate_summary, generate_flashcards, generate_quiz
from app.models.user_data import store_quiz, get_current_question, check_answer, get_score, get_user_difficulty
from app.models.user_data import update_user
from app.services.reminder_service import schedule_reminder
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import CallbackQueryHandler
import warnings
warnings.filterwarnings("ignore")

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# =========================
# COMMAND HANDLERS
# =========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to Study Companion Bot!\n\n"
        "Send me notes or PDF and I will help you learn 📚"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Commands:\n"
        "/start - Start bot\n"
        "/help - Show help\n"
        "\nYou can also send text or PDF 📄"
    )

# =========================
# TEXT HANDLER
# =========================

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text.strip().upper()
    user_id = update.message.from_user.id

    if user_text in ["A", "B", "C", "D"]:
        result = check_answer(user_id, user_text)
        update_user(user_id, result)

        if result is None:
            await update.message.reply_text("⚠️ No active quiz.")
            return

        if result:
            await update.message.reply_text("✅ Correct!")
        else:
            await update.message.reply_text("❌ Wrong!")

            schedule_reminder(context.bot, user_id)

        next_q = get_current_question(user_id)

        if next_q:
            q_text = f"❓ {next_q['question']}\n\n"
            options = next_q.get("options", [])

            if not options or len(options) < 4:
                await update.message.reply_text("⚠️ Skipping invalid question...")
                return

            labels = ["A", "B", "C", "D"]

            for i, opt in enumerate(options):
                clean_opt = opt.replace("A. ", "").replace("B. ", "").replace("C. ", "").replace("D. ", "")
                q_text += f"{labels[i]}. {clean_opt}\n"

            reply_markup = create_option_buttons(options)

            await update.message.reply_text(q_text, reply_markup=reply_markup)
        else:
            score, total = get_score(user_id)
            await update.message.reply_text(f"🎯 Quiz Finished!\nScore: {score}/{total}")
            await update.message.reply_text("⏰ I will remind you to revise this later!")
            schedule_reminder(context.bot, user_id, delay_seconds=60)

    else:
        await update.message.reply_text("🧠 Send A/B/C/D to answer or upload PDF")
# =========================
# FILE HANDLER
# =========================

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    document = update.message.document

    await update.message.reply_text("📄 File received! Processing...")

    os.makedirs("downloads", exist_ok=True)

    file = await context.bot.get_file(document.file_id)
    file_path = f"downloads/{document.file_name}"

    await file.download_to_drive(file_path)

    from app.utils.pdf_utils import extract_text_from_pdf
    extracted_text = extract_text_from_pdf(file_path)

    if not extracted_text:
        await update.message.reply_text("❌ Could not extract text.")
        return

    user_id = update.message.from_user.id
    difficulty = get_user_difficulty(user_id)

    # 🔥 SUMMARY FIRST
    await update.message.reply_text("🧠 Generating summary...")
    summary = generate_summary(extracted_text)
    await update.message.reply_text(f"📌 Summary:\n\n{summary}")

    # 🔥 FLASHCARDS
    await update.message.reply_text("📌 Creating flashcards...")
    flashcards = generate_flashcards(extracted_text)
    await update.message.reply_text(f"🧠 Flashcards:\n\n{flashcards}")

    # 🔥 QUIZ LAST
    await update.message.reply_text(f"🧠 Generating {difficulty} quiz...")
    quiz_data = generate_quiz(extracted_text, difficulty)

    if isinstance(quiz_data, dict) and "error" in quiz_data:
        await update.message.reply_text("❌ Quiz generation failed.")
        return

    valid_quiz = []

    for q in quiz_data:
        if (
            isinstance(q, dict)
            and "question" in q
            and "options" in q
            and isinstance(q["options"], list)
            and len(q["options"]) == 4
        ):
            valid_quiz.append(q)

    if not valid_quiz:
        await update.message.reply_text("❌ No valid quiz generated.")
        return

    store_quiz(user_id, valid_quiz)

    question = get_current_question(user_id)

    q_text = f"❓ {question['question']}\n\n"
    options = question["options"]
    labels = ["A", "B", "C", "D"]

    for i, opt in enumerate(options):
        # Remove existing labels if present
        clean_opt = opt.replace("A. ", "").replace("B. ", "").replace("C. ", "").replace("D. ", "")
        q_text += f"{labels[i]}. {clean_opt}\n" 

    reply_markup = create_option_buttons(options)

    await update.message.reply_text(q_text, reply_markup=reply_markup)

def create_option_buttons(options):
    labels = ["A", "B", "C", "D"]

    keyboard = []

    for i, opt in enumerate(options):
        clean_opt = opt.replace("A. ", "").replace("B. ", "").replace("C. ", "").replace("D. ", "")
        
        keyboard.append([
            InlineKeyboardButton(f"{labels[i]}. {clean_opt}", callback_data=labels[i])
        ])

    return InlineKeyboardMarkup(keyboard)

async def handle_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    user_answer = query.data  # A/B/C/D

    result = check_answer(user_id, user_answer)
    update_user(user_id, result)

    if result:
        await query.message.reply_text("✅ Correct!")
    else:
        await query.message.reply_text("❌ Wrong!")
        schedule_reminder(context.bot, user_id)

    next_q = get_current_question(user_id)

    if next_q:
        q_text = f"❓ {next_q['question']}\n\n"
        options = next_q.get("options", [])

        labels = ["A", "B", "C", "D"]
        for i, opt in enumerate(options):
            clean_opt = opt.replace("A. ", "").replace("B. ", "").replace("C. ", "").replace("D. ", "")
            q_text += f"{labels[i]}. {clean_opt}\n"

        reply_markup = create_option_buttons(options)
        await query.message.reply_text(q_text, reply_markup=reply_markup)

    else:
        score, total = get_score(user_id)
        await query.message.reply_text(f"🎯 Quiz Finished!\nScore: {score}/{total}")
        await query.message.reply_text("⏰ I will remind you to revise this later!")
        schedule_reminder(context.bot, user_id, delay_seconds=60)
# =========================
# MAIN BOT
# =========================

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("help", help_command))

app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
app.add_handler(CallbackQueryHandler(handle_button))

# =========================
# RUN BOT
# =========================

if __name__ == "__main__":
    print("🚀 Bot is running...")
    app.run_polling()