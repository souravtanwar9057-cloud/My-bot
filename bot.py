import logging
import json
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

# --- SETUP ---
TOKEN = '7553281419:AAHlHmqdXxB2yPkVTMxrgrH5Eah8EwsnDWo'
ADMIN_ID = 8511601960
DB_FILE = 'shop_data.json'

def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, 'r') as f: return json.load(f)
    return {"PRODUCTS": {}}

def save_db(data):
    with open(DB_FILE, 'w') as f: json.dump(data, f)

DATA = load_db()

# --- ADMIN: MANAGE STORE FROM TELEGRAM ---
async def set_product(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    try:
        # Format: /set BGMI_DAY 200
        name = context.args[0].upper()
        price = context.args[1]
        if name not in DATA["PRODUCTS"]: DATA["PRODUCTS"][name] = {"price": price, "keys": []}
        else: DATA["PRODUCTS"][name]["price"] = price
        save_db(DATA)
        await update.message.reply_text(f"✅ Product {name} set to ₹{price}")
    except:
        await update.message.reply_text("💡 Use: /set NAME_PLAN PRICE")

async def add_stock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID: return
    try:
        # Format: /add BGMI_DAY key1, key2
        name = context.args[0].upper()
        keys = [k.strip() for k in " ".join(context.args[1:]).split(",")]
        DATA["PRODUCTS"][name]["keys"].extend(keys)
        save_db(DATA)
        await update.message.reply_text(f"✅ {len(keys)} Keys added to {name}")
    except:
        await update.message.reply_text("💡 Use: /add NAME_PLAN key1, key2")

# --- USER INTERFACE ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    btns = [[InlineKeyboardButton(f"🎮 {k} - ₹{v['price']}", callback_data=f"buy_{k}")] for k, v in DATA["PRODUCTS"].items()]
    msg = "🔥 Premium Store 🔥\nApna Game chunein:" if btns else "Store khali hai!"
    await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(btns), parse_mode="Markdown")

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data.startswith("buy_"):
        item = query.data.replace("buy_", "")
        price = DATA["PRODUCTS"][item]["price"]
        context.user_data['order'] = item
        await query.message.reply_text(f"💎 Item: {item}\n💰 Price: ₹{price}\n\n💳 Pay to: 8000167480@omni \n📸 Screenshot bhejein.", parse_mode="MarkdownV2")

async def handle_screenshot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    item = context.user_data.get('order')
    if not item: return
    kb = [[InlineKeyboardButton("Approve ✅", callback_data=f"ok_{update.message.chat_id}_{item}")]]
    await context.bot.send_photo(chat_id=ADMIN_ID, photo=update.message.photo[-1].file_id,
                                 caption=f"📦 Order: {item}\n👤 User: {update.message.chat_id}",
                                 reply_markup=InlineKeyboardMarkup(kb))
    await update.message.reply_text("Admin check kar raha hai...")

async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query.data.startswith("ok_"): return
    await query.answer()
    _, uid, item = query.data.split("_")
    if DATA["PRODUCTS"][item]["keys"]:
        key = DATA["PRODUCTS"][item]["keys"].pop(0)
        save_db(DATA)
        await context.bot.send_message(uid, f"✅ Your {item} Key: `{key}`", parse_mode="MarkdownV2")
        await query.edit_message_caption(caption="✅ Approved!")
    else:
        await query.edit_message_caption(caption="❌ No Stock!")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("set", set_product))
    app.add_handler(CommandHandler("add", add_stock))
    app.add_handler(CallbackQueryHandler(handle_callback, pattern="^buy_"))
    app.add_handler(CallbackQueryHandler(approve, pattern="^ok_"))
    app.add_handler(MessageHandler(filters.PHOTO, handle_screenshot))
    print("Bot Start ho gaya...")
    app.run_polling()

if __name__ == '__main__':
    main()
