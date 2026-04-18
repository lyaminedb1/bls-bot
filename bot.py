import os
import sqlite3
import asyncio
import logging
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from scraper import check_appointments

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.environ.get("TELEGRAM_TOKEN")
DB_PATH = "subscribers.db"

# ─── DB Setup ─────────────────────────────────────────────────────────────────

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS subscribers (
            chat_id INTEGER PRIMARY KEY,
            city TEXT DEFAULT 'both',
            subscribed_at TEXT
        )
    """)
    conn.commit()
    conn.close()

def get_subscribers():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT chat_id, city FROM subscribers").fetchall()
    conn.close()
    return rows

def add_subscriber(chat_id, city="both"):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR REPLACE INTO subscribers (chat_id, city, subscribed_at) VALUES (?, ?, ?)",
        (chat_id, city, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()

def remove_subscriber(chat_id):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM subscribers WHERE chat_id = ?", (chat_id,))
    conn.commit()
    conn.close()

# ─── Commands ─────────────────────────────────────────────────────────────────

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🇪🇸 *BLS Spain Visa Alert Bot*\n\n"
        "Je te notifie dès qu'un créneau se libère sur le site BLS Algérie.\n\n"
        "📍 *Commandes :*\n"
        "/subscribe — S'abonner aux alertes (Alger + Oran)\n"
        "/subscribe alger — Alger seulement\n"
        "/subscribe oran — Oran seulement\n"
        "/unsubscribe — Se désabonner\n"
        "/status — Vérifier maintenant\n",
        parse_mode="Markdown"
    )

async def subscribe(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    city = ctx.args[0].lower() if ctx.args else "both"
    if city not in ["alger", "oran", "both"]:
        city = "both"
    add_subscriber(chat_id, city)
    label = {"alger": "Alger", "oran": "Oran", "both": "Alger + Oran"}[city]
    await update.message.reply_text(
        f"✅ Abonné ! Je t'enverrai une alerte dès qu'un créneau apparaît à *{label}*.\n\n"
        f"⏰ Les créneaux s'ouvrent chaque jour à *18h00* — reste connecté !",
        parse_mode="Markdown"
    )

async def unsubscribe(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    remove_subscriber(update.effective_chat.id)
    await update.message.reply_text("❌ Désabonné. Tu ne recevras plus d'alertes.")

async def status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔍 Vérification en cours...")
    slots = await asyncio.to_thread(check_appointments)
    if slots:
        msg = "🚨 *Créneaux disponibles !*\n\n"
        for s in slots:
            msg += f"📍 *{s['city']}* — {s['date']}\n🔗 {s['url']}\n\n"
        await update.message.reply_text(msg, parse_mode="Markdown")
    else:
        await update.message.reply_text("😔 Aucun créneau disponible pour l'instant.")

# ─── Scheduler ────────────────────────────────────────────────────────────────

async def check_and_notify(app: Application):
    """Runs every 60 seconds, checks for slots, notifies subscribers."""
    slots = await asyncio.to_thread(check_appointments)
    if not slots:
        return

    subscribers = get_subscribers()
    for chat_id, city in subscribers:
        relevant = [
            s for s in slots
            if city == "both" or s["city"].lower().startswith(city[:4])
        ]
        if not relevant:
            continue

        msg = "🚨 *CRÉNEAU DISPONIBLE !* Fonce !\n\n"
        for s in relevant:
            msg += f"📍 *{s['city']}*\n📅 {s['date']}\n🔗 {s['url']}\n\n"
        msg += "⚡ Réserve vite, ça part en secondes !"

        try:
            await app.bot.send_message(chat_id=chat_id, text=msg, parse_mode="Markdown")
        except Exception as e:
            logger.error(f"Failed to notify {chat_id}: {e}")

async def scheduler(app: Application):
    """Loop every 60 seconds."""
    while True:
        try:
            now = datetime.now()
            logger.info(f"[{now.strftime('%H:%M:%S')}] Checking BLS...")
            await check_and_notify(app)
        except Exception as e:
            logger.error(f"Scheduler error: {e}")
        await asyncio.sleep(60)

# ─── Main ─────────────────────────────────────────────────────────────────────

async def main():
    init_db()
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("subscribe", subscribe))
    app.add_handler(CommandHandler("unsubscribe", unsubscribe))
    app.add_handler(CommandHandler("status", status))

    async with app:
        await app.start()
        await app.updater.start_polling()
        logger.info("✅ Bot started!")
        await scheduler(app)

if __name__ == "__main__":
    asyncio.run(main())
