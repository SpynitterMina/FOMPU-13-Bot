import logging
import json
import os
import asyncio
from telegram import Update, KeyboardButton, ReplyKeyboardMarkup, BotCommand
from telegram.constants import ParseMode, ChatAction
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# Load the library.json file
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE_DIR, "library.json"), encoding="utf-8") as f:
    LIBRARY = json.load(f)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "8635650575:AAEBwvT-4Gc5IZlKPX72AmveDlSU5SzmUN0")

# 🔴 PUT YOUR TELEGRAM USER ID HERE 🔴
ADMIN_IDS = [1025303243] 

sessions = {}
USERS_FILE = os.path.join(BASE_DIR, "users.json")

# ── User Persistence ──────────────────────────────────────────────────────────
def load_users():
    """Load known user IDs from a JSON file."""
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            try:
                return set(json.load(f))
            except json.JSONDecodeError:
                return set()
    return set()

def save_user(uid, users_set):
    """Save a new user ID to the JSON file."""
    if uid not in users_set:
        users_set.add(uid)
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(list(users_set), f)

KNOWN_USERS = load_users()

# ── Helpers ───────────────────────────────────────────────────────────────────
def kb(options, add_back=True, columns=2):
    """Build keyboard with configurable columns per row."""
    rows = []
    for i in range(0, len(options), columns):
        row = [KeyboardButton(o) for o in options[i:i+columns]]
        rows.append(row)
    if add_back:
        rows.append([KeyboardButton("⬅️ رجوع"), KeyboardButton("🏠 القائمة الرئيسية")])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=False)

def session(uid):
    if uid not in sessions:
        sessions[uid] = {"depth": 0, "year": None, "term": None, "block": None, "subject": None, "type": None}
    return sessions[uid]

def reset(uid):
    sessions[uid] = {"depth": 0, "year": None, "term": None, "block": None, "subject": None, "type": None}

def has_content(obj):
    if not obj:
        return False
    for v in obj.values():
        if isinstance(v, dict) and v:
            return True
    return False

def get_path(s):
    """Generate a breadcrumb trail for the user's current location."""
    parts = [p for p in [s['year'], s['term'], s['block'], s['subject']] if p]
    return " ➔ ".join(parts)

# ── Show years ────────────────────────────────────────────────────────────────
async def show_years(update, uid):
    reset(uid)
    years = list(LIBRARY.keys())
    await update.message.reply_text(
        "📚 *مكتبة FOMPU Med Bot*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "اختر *السنة الدراسية:*",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=kb(years, add_back=False, columns=2),
    )

# ── Commands ──────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    first_name = update.effective_user.first_name or "يا صديق"
    
    # Save user to database for broadcasting
    save_user(uid, KNOWN_USERS)
    
    reset(uid)
    years = list(LIBRARY.keys())
    await update.message.reply_text(
        f"👋 أهلاً بك *{first_name}!*\n\n"
        "🏥 *FOMPU Med Bot* — مكتبتك الشاملة لمحاضرات كلية طب بورسعيد\n\n"
        "اختار *السنة الدراسية* لتبدأ 👇",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=kb(years, add_back=False, columns=2),
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    save_user(uid, KNOWN_USERS)
    
    await update.message.reply_text(
        "🤖 *كيف تستخدم البوت؟*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "١. اختار *السنة* ثم *الترم* ثم *البلوك*.\n"
        "٢. حدد *المادة* (مثل Pathology).\n"
        "٣. اختار نوع المحتوى (*محاضرات 📖* أو *لابات 🔬*).\n"
        "٤. اضغط على اسم المحاضرة وسيقوم البوت بإرسال الفيديوهات، الصوتيات، وملفات الـ PDF فوراً.\n\n"
        "📌 *للعودة للخلف:* استخدم زر ⬅️ رجوع\n"
        "📌 *للبدء من جديد:* استخدم زر 🏠 القائمة الرئيسية",
        parse_mode=ParseMode.MARKDOWN,
    )

async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    save_user(uid, KNOWN_USERS)
    
    await update.message.reply_text(
        "👨‍💻 *عن البوت*\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "تم تصميم هذا البوت لتسهيل الوصول لجميع مصادر ومحاضرات *كلية طب بورسعيد (FOMPU)* بشكل منظم وسريع.\n\n"
        "صُنع بـ ❤️ لتوفير وقت ومجهود الطلاب.",
        parse_mode=ParseMode.MARKDOWN,
    )

# ── Admin Broadcast Command ───────────────────────────────────────────────────
async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    
    # Security Check
    if uid not in ADMIN_IDS:
        return  # Silently ignore if not an admin

    # Check if a message was provided
    if not context.args:
        await update.message.reply_text(
            "⚠️ *خطأ:* لم تقم بكتابة رسالة.\n\n"
            "الاستخدام الصحيح:\n"
            "`/broadcast المحاضرة الجديدة نزلت يا شباب!`",
            parse_mode=ParseMode.MARKDOWN
        )
        return
        
    text = " ".join(context.args)
    await update.message.reply_text(f"🚀 *جاري الإرسال إلى {len(KNOWN_USERS)} طالب...*", parse_mode=ParseMode.MARKDOWN)
    
    success_count = 0
    for user_id in KNOWN_USERS:
        try:
            # Send the broadcast message formatted cleanly
            await context.bot.send_message(
                chat_id=user_id, 
                text=f"📢 *إعلان هام:*\n━━━━━━━━━━━━━━━━━━━━\n\n{text}", 
                parse_mode=ParseMode.MARKDOWN
            )
            success_count += 1
            await asyncio.sleep(0.05) # Prevent Telegram from banning the bot for spam
        except Exception as e:
            logger.error(f"Failed to send broadcast to {user_id}: {e}")
    
    await update.message.reply_text(
        f"✅ *اكتمل الإرسال!*\nتم التوصيل بنجاح لـ {success_count} من أصل {len(KNOWN_USERS)} طالب.", 
        parse_mode=ParseMode.MARKDOWN
    )

# ── Main handler ──────────────────────────────────────────────────────────────
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid  = update.effective_user.id
    save_user(uid, KNOWN_USERS) # Record user if they just typed something
    
    text = update.message.text.strip()
    s    = session(uid)

    if text == "🏠 القائمة الرئيسية":
        await show_years(update, uid)
        return

    if text == "⬅️ رجوع":
        d = s["depth"]
        if d <= 1:
            await show_years(update, uid)
        elif d == 2:
            reset(uid)
            await show_years(update, uid)
        elif d == 3:
            s["depth"] = 1; s["block"] = s["subject"] = s["type"] = None
            terms = list(LIBRARY[s["year"]].keys())
            await update.message.reply_text(
                f"📅 *{s['year']}* — اختار *الترم:*",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=kb(terms, columns=2)
            )
        elif d == 4:
            s["depth"] = 2; s["subject"] = s["type"] = None
            blocks = list(LIBRARY[s["year"]][s["term"]].keys())
            await update.message.reply_text(
                f"🧱 *{s['term']}* — اختار *البلوك:*",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=kb(blocks, columns=2)
            )
        elif d == 5:
            s["depth"] = 3; s["type"] = None
            block_data = LIBRARY[s["year"]][s["term"]][s["block"]]
            subjects = [k for k, v in block_data.items() if has_content(v)] or list(block_data.keys())
            await update.message.reply_text(
                f"📖 *{s['block']}* — اختار *المادة:*",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=kb(subjects, columns=2)
            )
        elif d == 6:
            s["depth"] = 4
            type_data = LIBRARY[s["year"]][s["term"]][s["block"]][s["subject"]]
            await update.message.reply_text(
                f"📂 *{s['subject']}* — اختار النوع:",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=kb(list(type_data.keys()), columns=2)
            )
        return

    # ── Depth 0: Year ─────────────────────────────────────────────────────────
    if s["depth"] == 0:
        if text in LIBRARY:
            s["year"] = text; s["depth"] = 1
            await update.message.reply_text(
                f"📅 *{text}* — اختار *الترم:*",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=kb(list(LIBRARY[text].keys()), columns=2)
            )
        else:
            await show_years(update, uid)

    # ── Depth 1: Term ─────────────────────────────────────────────────────────
    elif s["depth"] == 1:
        Y = LIBRARY[s["year"]]
        if text in Y:
            s["term"] = text; s["depth"] = 2
            await update.message.reply_text(
                f"🧱 *{text}* — اختار *البلوك:*",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=kb(list(Y[text].keys()), columns=2)
            )
        else:
            await update.message.reply_text("⚠️ خيار غير صحيح، الرجاء اختيار الترم 👇", reply_markup=kb(list(Y.keys()), add_back=False, columns=2))

    # ── Depth 2: Block ────────────────────────────────────────────────────────
    elif s["depth"] == 2:
        T = LIBRARY[s["year"]][s["term"]]
        if text in T:
            s["block"] = text; s["depth"] = 3
            block_data = T[text]
            subjects = [k for k, v in block_data.items() if has_content(v)]
            if not subjects:
                await update.message.reply_text(
                    f"⚠️ *{text}*\nلا يوجد محتوى مضاف في هذا البلوك حالياً.\nسيتم الإضافة قريباً إن شاء الله 🙏",
                    parse_mode=ParseMode.MARKDOWN,
                    reply_markup=kb(list(T.keys()), columns=2)
                )
                s["depth"] = 2
            else:
                await update.message.reply_text(
                    f"🧭 *المسار:* {get_path(s)}\n\n"
                    f"📖 اختار *المادة:*",
                    parse_mode=ParseMode.MARKDOWN,
                    reply_markup=kb(subjects, columns=2)
                )
        else:
            await update.message.reply_text("⚠️ خيار غير صحيح، الرجاء اختيار البلوك 👇", reply_markup=kb(list(T.keys()), columns=2))

    # ── Depth 3: Subject ──────────────────────────────────────────────────────
    elif s["depth"] == 3:
        B = LIBRARY[s["year"]][s["term"]][s["block"]]
        if text in B:
            s["subject"] = text; s["depth"] = 4
            type_data = B[text]
            await update.message.reply_text(
                f"📂 *المادة:* {text}\n"
                f"اختار نوع المحتوى:",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=kb(list(type_data.keys()), columns=2)
            )
        else:
            subjects = [k for k, v in B.items() if has_content(v)] or list(B.keys())
            await update.message.reply_text("⚠️ خيار غير صحيح، الرجاء اختيار مادة 👇", reply_markup=kb(subjects, columns=2))

    # ── Depth 4: Lectures or Labs ─────────────────────────────────────────────
    elif s["depth"] == 4:
        subject_data = LIBRARY[s["year"]][s["term"]][s["block"]][s["subject"]]
        if text in subject_data:
            s["type"] = text; s["depth"] = 5
            items = list(subject_data[text].keys())
            emoji = "🔬" if "Lab" in text else "🎬"
            await update.message.reply_text(
                f"{emoji} *القسم:* {text}\n"
                f"اختار الدرس للتحميل:",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=kb(items, columns=1)   # Lectures one per row for readability
            )
        else:
            await update.message.reply_text("⚠️ خيار غير صحيح 👇", reply_markup=kb(list(subject_data.keys()), columns=2))

    # ── Depth 5: Individual lecture → send files ──────────────────────────────
    elif s["depth"] == 5:
        lec_map  = LIBRARY[s["year"]][s["term"]][s["block"]][s["subject"]][s["type"]]
        if text in lec_map:
            lec_data = lec_map[text]
            chat_id  = update.message.chat_id
            
            has_pdf  = bool(lec_data.get("pdf"))
            has_vid  = bool(lec_data.get("videos"))
            has_aud  = bool(lec_data.get("audios"))

            if not has_pdf and not has_vid and not has_aud:
                await update.message.reply_text(
                    f"⚠️ *{text}*\n\nالمحتوى قيد التجهيز ولم يتم رفعه بعد.\nتابعنا قريباً! 🙏",
                    parse_mode=ParseMode.MARKDOWN,
                    reply_markup=kb(list(lec_map.keys()), columns=1)
                )
                return

            # Visual Indicator: Sending Chat Action
            await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)

            # Build a beautiful header message
            header_msg = (
                f"📁 *المادة:* {s['subject']}\n"
                f"📌 *القسم:* {s['type']}\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"🔖 *الدرس:* {text}\n\n"
                f"⏳ *جاري إرسال الملفات...*"
            )
            await update.message.reply_text(header_msg, parse_mode=ParseMode.MARKDOWN)

            # Send PDF
            if has_pdf:
                await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.UPLOAD_DOCUMENT)
                await context.bot.send_document(
                    chat_id=chat_id, 
                    document=lec_data["pdf"], 
                    caption=f"📄 *{text}*\n📎 ملف الـ PDF",
                    parse_mode=ParseMode.MARKDOWN
                )

            # Send Videos
            for i, vid in enumerate(lec_data.get("videos", []), 1):
                await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.UPLOAD_VIDEO)
                label = f" (Part {i})" if len(lec_data["videos"]) > 1 else ""
                await context.bot.send_video(
                    chat_id=chat_id, 
                    video=vid,
                    caption=f"🎬 *{text}*{label}", 
                    supports_streaming=True,
                    parse_mode=ParseMode.MARKDOWN
                )

            # Send Audios
            for i, aud in enumerate(lec_data.get("audios", []), 1):
                await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.UPLOAD_VOICE)
                label = f" (Part {i})" if len(lec_data["audios"]) > 1 else ""
                await context.bot.send_audio(
                    chat_id=chat_id, 
                    audio=aud,
                    caption=f"🎵 *{text}*{label}",
                    parse_mode=ParseMode.MARKDOWN
                )

            # Small delay so the success message arrives last cleanly
            await asyncio.sleep(0.5)
            await update.message.reply_text(
                "✅ *تم الإرسال بنجاح!*\nاختر درساً آخر أو ارجع للقائمة السابقة 👇",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=kb(list(lec_map.keys()), columns=1)
            )
        else:
            await update.message.reply_text("⚠️ لم يتم العثور على الدرس، الرجاء الاختيار من القائمة 👇", reply_markup=kb(list(lec_map.keys()), columns=1))

# ── Post init: set bot commands for the Menu button ──────────────────────────
async def post_init(app):
    await app.bot.set_my_commands([
        BotCommand("start", "🏠 القائمة الرئيسية"),
        BotCommand("help",  "❓ طريقة الاستخدام"),
        BotCommand("about", "👨‍💻 عن البوت"),
    ])

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help",  help_command))
    app.add_handler(CommandHandler("about", about_command))
    
    # Add Broadcast Handler
    app.add_handler(CommandHandler("broadcast", broadcast_command))
    
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    logger.info("Bot is running…")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()