import logging
import os
import json
import re
from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes

BOT_TOKEN = os.environ.get("BOT_TOKEN", "8635650575:AAEBwvT-4Gc5IZlKPX72AmveDlSU5SzmUN0")

logging.basicConfig(level=logging.INFO)

# Dictionary to store the ongoing JSON build for each user
sessions = {}

def get_session(uid):
    if uid not in sessions:
        sessions[uid] = {
            "active_lecture": None,
            "active_category": None,
            "data": {
                "📖 Lectures": {},
                "🔬 Labs": {}
            }
        }
    return sessions[uid]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_msg = (
        "🤖 *Smart JSON Builder Bot is Ready!*\n\n"
        "**How to use:**\n"
        "1️⃣ Forward a lecture/lab title (e.g., `| LECTURE 1 ( Carcinogens ) ` or `PRE LAB ( PCR )`)\n"
        "2️⃣ Forward all PDFs, Videos, and Audios for that item.\n"
        "3️⃣ Forward the next title when ready.\n"
        "4️⃣ Send /json to get the perfectly categorized code.\n"
        "5️⃣ Send /clear to wipe the memory for a new subject."
    )
    await update.message.reply_text(welcome_msg, parse_mode="Markdown")

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text
    session = get_session(uid)

    # 1. Extract the name from inside the parentheses
    match = re.search(r'\(\s*(.*?)\s*\)', text)
    if match:
        lecture_name = match.group(1).strip()
    else:
        lecture_name = text.strip()

    # 2. Determine if it is a Lab or a Lecture
    # This regex catches Lab, prelab, PRE-LAB, pre_lab, etc. (case-insensitive)
    if re.search(r'(?i)\b(pre[\s\-_]*lab|lab)\b', text):
        category = "🔬 Labs"
    else:
        category = "📖 Lectures"

    # 3. Set the active item in the session
    session["active_lecture"] = lecture_name
    session["active_category"] = category

    if lecture_name not in session["data"][category]:
        session["data"][category][lecture_name] = {"pdf": "", "videos": [], "audios": []}

    await update.message.reply_text(
        f"📝 **Detected Category:** `{category}`\n"
        f"🎯 **Active Item set to:** `{lecture_name}`\n\n"
        f"⏳ Now forward the files (PDF, Audio, Video)...",
        parse_mode="Markdown"
    )

async def handle_files(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    session = get_session(uid)
    
    active_lecture = session["active_lecture"]
    category = session["active_category"]

    if not active_lecture or not category:
        await update.message.reply_text("⚠️ **Wait!** Please forward a Lecture or Lab Title text message first.", parse_mode="Markdown")
        return

    msg = update.message
    
    # Check file type and append to the correct active lecture and category
    if msg.document:
        fid = msg.document.file_id
        session["data"][category][active_lecture]["pdf"] = fid
        await update.message.reply_text(f"✅ Added **PDF** to `{active_lecture}` ({category})", parse_mode="Markdown")
        
    elif msg.audio or msg.voice:
        fid = msg.audio.file_id if msg.audio else msg.voice.file_id
        session["data"][category][active_lecture]["audios"].append(fid)
        await update.message.reply_text(f"✅ Added **Audio** to `{active_lecture}` ({category})", parse_mode="Markdown")
        
    elif msg.video:
        fid = msg.video.file_id
        session["data"][category][active_lecture]["videos"].append(fid)
        await update.message.reply_text(f"✅ Added **Video** to `{active_lecture}` ({category})", parse_mode="Markdown")

async def generate_json(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    session = get_session(uid)
    
    # Check if there is actual data inside either category
    has_lectures = bool(session["data"]["📖 Lectures"])
    has_labs = bool(session["data"]["🔬 Labs"])
    
    if not has_lectures and not has_labs:
        await update.message.reply_text("📭 You haven't added any lectures or labs yet!")
        return

    # Dump the dictionary into a nicely formatted JSON string with indents
    final_output = json.dumps(session["data"], ensure_ascii=False, indent=2)

    if len(final_output) > 4000:
        chunks = [final_output[i:i+4000] for i in range(0, len(final_output), 4000)]
        for chunk in chunks:
            await update.message.reply_text(f"```json\n{chunk}\n```", parse_mode="Markdown")
    else:
        await update.message.reply_text(f"```json\n{final_output}\n```", parse_mode="Markdown")
        
    await update.message.reply_text("💡 *Tip:* Send /clear to wipe the memory and start building the next subject.", parse_mode="Markdown")

async def clear_session(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid in sessions:
        sessions[uid] = {
            "active_lecture": None,
            "active_category": None,
            "data": {
                "📖 Lectures": {},
                "🔬 Labs": {}
            }
        }
    await update.message.reply_text("🧹 Memory cleared! Send a new Title to start.", parse_mode="Markdown")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("json", generate_json))
    app.add_handler(CommandHandler("clear", clear_session))
    
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(filters.Document.ALL | filters.VIDEO | filters.AUDIO | filters.VOICE, handle_files))
    
    print("\n🤖 Smart JSON Builder Bot is running!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()