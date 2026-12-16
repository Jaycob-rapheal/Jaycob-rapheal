import os
import sqlite3

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes


TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


def setup_database():
    conn = sqlite3.connect("wallets.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS wallets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER,
            network TEXT,
            address TEXT,
            label TEXT
        )
    """)
    conn.commit()
    conn.close()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🚀 WALLET WATCH\n\n"
        "Welcome to your wallet tracker!\n\n"
        "/add - Add wallet\n"
        "/wallets - View wallets\n"
        "/remove - Remove wallet\n"
        "/networks - View supported networks\n"
        "/help - Help"
    )


async def add_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage:\n/add network address [label]\n\n"
            "Example:\n/add ethereum 0x123... MyWallet"
        )
        return

    network = context.args[0].lower()
    address = context.args[1]
    label = " ".join(context.args[2:]) or "My Wallet"

    allowed = [
        "ethereum", "bnb", "base",
        "polygon", "solana", "ton"
    ]

    if network not in allowed:
        await update.message.reply_text(
            "Unsupported network. Try:\n" +
            ", ".join(allowed)
        )
        return

    if len(address) > 300:
        await update.message.reply_text("Wallet address is too long (maximum 300 characters).")
        return

    if len(label) > 100:
        await update.message.reply_text("Wallet label is too long (maximum 100 characters).")
        return

    conn = sqlite3.connect("wallets.db")
    conn.execute(
        "INSERT INTO wallets (chat_id, network, address, label) VALUES (?, ?, ?, ?)",
        (update.effective_chat.id, network, address, label)
    )
    conn.commit()
    conn.close()

    await update.message.reply_text(
        f"✅ Wallet added!\n\n"
        f"Network: {network.upper()}\n"
        f"Address: {address}\n"
        f"Name: {label}"
    )


async def show_wallets(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conn = sqlite3.connect("wallets.db")
    rows = conn.execute(
        "SELECT id, network, address, label FROM wallets WHERE chat_id = ?",
        (update.effective_chat.id,)
    ).fetchall()
    conn.close()

    if not rows:
        await update.message.reply_text("No wallets added yet.")
        return

    message = "👛 YOUR TRACKED WALLETS\n\n"

    for wallet in rows:
        wallet_text = (
            f"ID: {wallet[0]}\n"
            f"Network: {str(wallet[1]).upper()}\n"
            f"Address: {wallet[2]}\n"
            f"Name: {wallet[3]}\n\n"
        )

        if len(wallet_text) > 4000:
            if message != "👛 YOUR TRACKED WALLETS\n\n":
                await update.message.reply_text(message)
            for start in range(0, len(wallet_text), 4000):
                await update.message.reply_text(wallet_text[start:start + 4000])
            message = "👛 YOUR TRACKED WALLETS (CONTINUED)\n\n"
            continue

        if len(message) + len(wallet_text) > 4000:
            await update.message.reply_text(message)
            message = "👛 YOUR TRACKED WALLETS (CONTINUED)\n\n"

        message += wallet_text

    if message != "👛 YOUR TRACKED WALLETS\n\n" and message != "👛 YOUR TRACKED WALLETS (CONTINUED)\n\n":
        await update.message.reply_text(message)


async def remove_wallet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "Usage: /remove wallet_ID\nExample: /remove 1"
        )
        return

    try:
        wallet_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Please enter a valid wallet ID.")
        return

    conn = sqlite3.connect("wallets.db")
    cursor = conn.execute(
        "DELETE FROM wallets WHERE id = ? AND chat_id = ?",
        (wallet_id, update.effective_chat.id)
    )
    conn.commit()
    deleted = cursor.rowcount
    conn.close()

    if deleted:
        await update.message.reply_text("✅ Wallet removed.")
    else:
        await update.message.reply_text("Wallet ID not found.")


async def networks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🌐 WALLET WATCH NETWORKS\n\n"
        "1. Ethereum\n"
        "2. BNB Chain\n"
        "3. Base\n"
        "4. Polygon\n"
        "5. Solana\n"
        "6. TON\n\n"
        "More networks coming soon!"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "WALLET WATCH HELP\n\n"
        "/add network address [label]\n"
        "/wallets\n"
        "/remove ID\n"
        "/networks\n"
        "/start"
    )


def main():
    if not TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN environment variable is not set")

    setup_database()

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add_wallet))
    app.add_handler(CommandHandler("wallets", show_wallets))
    app.add_handler(CommandHandler("remove", remove_wallet))
    app.add_handler(CommandHandler("networks", networks))
    app.add_handler(CommandHandler("help", help_command))

    print("WALLET WATCH IS RUNNING!")

    app.run_polling()


if __name__ == "__main__":
    main()
