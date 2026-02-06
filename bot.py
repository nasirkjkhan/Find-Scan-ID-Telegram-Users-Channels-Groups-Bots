import os
import time
import telebot
from telebot import types

# Load token from environment (Railway/GitHub)
TOKEN = os.getenv('BOT_TOKEN')
if not TOKEN:
    print("ERROR: BOT_TOKEN environment variable not set!")
    exit(1)

bot = telebot.TeleBot(TOKEN)

# Persistent main keyboard
def get_main_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_myid = types.KeyboardButton("👤 My ID")
    btn_scan_user = types.KeyboardButton("🔍 Scan User / Bot", request_contact=True)  # This triggers native contact picker
    btn_scan_channel = types.KeyboardButton("📢 Scan Channel")
    btn_scan_group = types.KeyboardButton("👥 Scan Group")
    btn_help = types.KeyboardButton("❓ Help")
    markup.add(btn_myid, btn_scan_user)
    markup.add(btn_scan_channel, btn_scan_group)
    markup.add(btn_help)
    return markup

# User info formatter (used for both forwarded and contact-shared users)
def get_user_info(user):
    if not user:
        return "Unknown"
    info = f"ID: {user.id}\n"
    name = user.first_name or ""
    if user.last_name:
        name += f" {user.last_name}"
    info += f"Name: {name.strip()}"
    if user.username:
        info += f"\nUsername: @{user.username}"
    info += "\nType: Bot" if getattr(user, 'is_bot', False) else "\nType: User"
    return info

# Chat info (channels, groups)
def get_chat_info(chat):
    if not chat:
        return "Unknown"
    info = f"ID: {chat.id}\n"
    if chat.title:
        info += f"Name: {chat.title}"
    if chat.username:
        info += f"\nUsername: @{chat.username}"
    info += f"\nType: {chat.type.capitalize()}"
    return info

# Welcome / Help message
def send_welcome(message):
    text = (
        "🔍 *Scan My ID Bot*\n\n"
        "Get Telegram IDs easily:\n\n"
        "• 👤 *My ID* → Your own ID\n"
        "• 🔍 *Scan User / Bot* → Tap button → Choose contact → Get ID\n"
        "• 📢 *Scan Channel* → Forward any channel post\n"
        "• 👥 *Scan Group* → Forward a group message or use /id in group\n"
        "• Forward any message as alternative\n\n"
        "Use the buttons below!"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=get_main_keyboard())

@bot.message_handler(commands=['start'])
def handle_start(message):
    send_welcome(message)
    bot.send_message(message.chat.id, get_user_info(message.from_user))

@bot.message_handler(commands=['id'])
def handle_id_command(message):
    if message.chat.type != 'private':
        bot.reply_to(message, get_chat_info(message.chat))
    else:
        bot.reply_to(message, get_user_info(message.from_user))

# Highest priority: Handle shared contacts (triggered by the 🔍 Scan User / Bot button)
@bot.message_handler(content_types=['contact'])
def handle_contact(message):
    contact = message.contact
    if contact.user_id:
        try:
            user = bot.get_chat(contact.user_id)  # Full user object (includes is_bot, username, etc.)
            info = get_user_info(user)
        except Exception as e:
            print(f"Error fetching user: {e}")
            name = contact.first_name
            if contact.last_name:
                name += f" {contact.last_name}"
            info = f"ID: {contact.user_id}\nName: {name.strip()}"
        bot.reply_to(message, info)
    else:
        name = contact.first_name
        if contact.last_name:
            name += f" {contact.last_name}"
        bot.reply_to(message, f"Name: {name.strip()}\n\n⚠️ This contact has no Telegram account linked.")

# Handle text buttons and forwarded messages
@bot.message_handler(func=lambda message: True)
def handle_messages(message):
    text = message.text.strip() if message.text else ""

    # Forwarded content (priority)
    if message.forward_from_chat or message.forward_from or message.forward_sender_name:
        response = ""
        if message.forward_from_chat:
            response += get_chat_info(message.forward_from_chat)
            if message.forward_from:
                response += "\n\nOriginal sender:\n" + get_user_info(message.forward_from)
        elif message.forward_from:
            response += get_user_info(message.forward_from)
        elif message.forward_sender_name:
            response += f"ID: Hidden (privacy enabled)\nName: {message.forward_sender_name}"
        if response:
            bot.reply_to(message, response)
            return

    # Button presses (text only)
    if text == "👤 My ID":
        bot.reply_to(message, get_user_info(message.from_user))
        return

    if text == "🔍 Scan User / Bot":
        # This handles if user types the text manually (button normally sends contact)
        bot.reply_to(message, "Tap the 🔍 Scan User / Bot button above → it will open your contacts.\nChoose any contact to get their Telegram ID.")
        return

    if text == "📢 Scan Channel":
        bot.reply_to(message, "Forward any post from a channel to get its ID and details.")
        return

    if text == "👥 Scan Group":
        bot.reply_to(message, "• Forward a message from a group/supergroup\n"
                      "• Or add me to the group and send /id there")
        return

    if text == "❓ Help":
        send_welcome(message)
        return

    # Fallback: own ID in private chat
    if message.chat.type == 'private':
        bot.reply_to(message, "Your info:\n" + get_user_info(message.from_user))

# Run with restart loop
print("Bot is starting...")
while True:
    try:
        bot.infinity_polling(none_stop=True)
    except Exception as e:
        print(f"Error: {e}. Restarting in 10 seconds...")
        time.sleep(10)
