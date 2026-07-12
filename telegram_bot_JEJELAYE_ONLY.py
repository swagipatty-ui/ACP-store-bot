cat > telegram_bot_JEJELAYE_ONLY.py << 'EOF'
#!/usr/bin/env python3
"""
🏪 JEJELAYE API TELEGRAM BOT
Direct integration with JEJELAYE API
"""

import logging
import json
import os
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
import requests
from typing import Dict, List

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[logging.FileHandler('bot.log'), logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# ========== CONFIGURATION ==========
TELEGRAM_TOKEN = '8906981304:AAFZLim5RheYPWRBRSHzUB5B8DhzukNyfsc'
ADMIN_ID = 7190018261
MARKUP_PERCENT = 43

# JEJELAYE API CONFIG
JEJELAYE_API_BASE_URL = 'https://jejelayegct.com.ng/api/v1'
JEJELAYE_API_TOKEN = '149|FgZo2xfcofM7AFTGwHLXFe1wQbygvSeJuzTPKhwec21d1df9'

STORE_NAME = "🏪 PREMIUM ACCOUNTS STORE"
DATA_FILE = 'users.json'
CACHE_FILE = 'products_cache.json'

users = {}
products_cache = {}
cache_timestamp = None

# ========== DATA FUNCTIONS ==========
def load_users():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_users(users_data):
    try:
        with open(DATA_FILE, 'w') as f:
            json.dump(users_data, f, indent=2)
    except Exception as e:
        logger.error(f"Save error: {e}")

def ensure_user(uid):
    if uid not in users:
        users[uid] = {
            "balance": 0.0,
            "purchases": 0,
            "joined": datetime.now().isoformat(),
            "purchase_history": []
        }
        save_users(users)

# ========== JEJELAYE API FUNCTIONS ==========
def fetch_jejelaye_products():
    """Fetch products from JEJELAYE API"""
    try:
        url = f"{JEJELAYE_API_BASE_URL}/products"
        headers = {
            "Authorization": f"Bearer {JEJELAYE_API_TOKEN}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        logger.info(f"Fetching from: {url}")
        response = requests.get(url, headers=headers, timeout=15)
        
        logger.info(f"API Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            logger.info(f"Response: {json.dumps(data)[:200]}")
            
            # Handle different response formats
            if isinstance(data, dict):
                products = data.get("data", data.get("products", []))
            elif isinstance(data, list):
                products = data
            else:
                products = []
            
            if products:
                logger.info(f"✅ Fetched {len(products)} products from JEJELAYE API")
                save_cache(products)
                return organize_by_category(products)
            else:
                logger.warning("API returned empty products")
                return load_cache()
        else:
            logger.warning(f"API error {response.status_code}: {response.text[:200]}")
            return load_cache()
            
    except requests.Timeout:
        logger.error("API timeout - using cache")
        return load_cache()
    except requests.ConnectionError:
        logger.error("API connection error - using cache")
        return load_cache()
    except Exception as e:
        logger.error(f"API error: {e} - using cache")
        return load_cache()

def organize_by_category(products):
    """Organize products by category"""
    categories = {}
    
    for prod in products:
        # Get category - try multiple field names
        category = prod.get("category") or prod.get("cat") or prod.get("category_name") or "Uncategorized"
        
        if category not in categories:
            categories[category] = []
        
        # Normalize product
        normalized = {
            "id": str(prod.get("id", "")),
            "name": prod.get("name", "Unknown"),
            "price": float(prod.get("price", 0)),
            "amount": int(prod.get("stock", prod.get("quantity", 0))),
            "description": prod.get("description", ""),
            "category": category
        }
        
        categories[category].append(normalized)
    
    logger.info(f"Organized into {len(categories)} categories")
    return categories

def save_cache(products):
    """Save products to cache file"""
    try:
        cache_data = {
            "timestamp": datetime.now().isoformat(),
            "products": products
        }
        with open(CACHE_FILE, 'w') as f:
            json.dump(cache_data, f, indent=2)
        logger.info("Cache saved")
    except Exception as e:
        logger.error(f"Cache save error: {e}")

def load_cache():
    """Load products from cache file"""
    try:
        if os.path.exists(CACHE_FILE):
            with open(CACHE_FILE, 'r') as f:
                cache_data = json.load(f)
                products = cache_data.get("products", [])
                if products:
                    logger.info(f"Loaded {len(products)} from cache")
                    return organize_by_category(products)
    except Exception as e:
        logger.error(f"Cache load error: {e}")
    
    return {}

def apply_markup(price):
    """Apply markup to price"""
    return round(price * (1 + MARKUP_PERCENT / 100), 2)

# ========== UI FUNCTIONS ==========
def get_main_menu():
    keyboard = [
        [InlineKeyboardButton("💰 Balance", callback_data="menu_balance")],
        [InlineKeyboardButton("🛍️ Browse Products", callback_data="menu_products")],
        [InlineKeyboardButton("💵 Add Funds", callback_data="menu_deposit")],
        [InlineKeyboardButton("📊 Purchases", callback_data="menu_purchases")],
        [InlineKeyboardButton("❓ Help", callback_data="menu_help")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_back_button():
    return InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back to Menu", callback_data="menu_main")]])

# ========== BOT COMMANDS ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command"""
    uid = str(update.effective_user.id)
    user_name = update.effective_user.first_name or "User"
    ensure_user(uid)
    
    welcome = (
        f"{STORE_NAME}\n\n"
        f"👋 Welcome {user_name}!\n\n"
        "🔥 Premium Social Accounts\n"
        "💎 Best Prices\n"
        f"💸 Markup: {MARKUP_PERCENT}%\n"
        "⚡ Instant Delivery\n"
        "🛡️ 100% Safe\n\n"
        "Choose below 👇"
    )
    
    await update.message.reply_text(welcome, reply_markup=get_main_menu(), parse_mode='Markdown')
    logger.info(f"User started: {uid}")

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle all callbacks"""
    q = update.callback_query
    await q.answer()
    
    uid = str(q.from_user.id)
    data = q.data
    ensure_user(uid)
    
    try:
        if data == "menu_main":
            await q.edit_message_text(
                f"{STORE_NAME}\n\n👋 Welcome back!\n\nSelect an option 👇",
                reply_markup=get_main_menu(),
                parse_mode='Markdown'
            )
        
        elif data == "menu_balance":
            bal = users[uid]["balance"]
            purchases = users[uid]["purchases"]
            await q.edit_message_text(
                f"💰 *YOUR BALANCE*\n\n"
                f"Balance: `${bal:.2f}`\n"
                f"Purchases: {purchases}",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("💵 Add Funds", callback_data="menu_deposit")],
                    [InlineKeyboardButton("⬅️ Back", callback_data="menu_main")]
                ]),
                parse_mode='Markdown'
            )
        
        elif data == "menu_products":
            # Fetch fresh products
            products_dict = fetch_jejelaye_products()
            
            if not products_dict:
                await q.edit_message_text(
                    "❌ No products available. Try again later.",
                    reply_markup=get_back_button()
                )
                return
            
            text = f"📦 *CATEGORIES*\n\n"
            text += f"Categories: {len(products_dict)}\n"
            text += f"Total Products: {sum(len(p) for p in products_dict.values())}\n\n"
            
            buttons = []
            for i, (cat_name, prods) in enumerate(products_dict.items()):
                buttons.append([InlineKeyboardButton(f"📁 {cat_name} ({len(prods)})", callback_data=f"cat_{i}")])
            
            buttons.append([InlineKeyboardButton("⬅️ Back", callback_data="menu_main")])
            
            context.user_data['products_dict'] = products_dict
            context.user_data['categories_list'] = list(products_dict.keys())
            
            await q.edit_message_text(text, reply_markup=InlineKeyboardMarkup(buttons), parse_mode='Markdown')
        
        elif data == "menu_deposit":
            await q.edit_message_text(
                "💵 *ADD FUNDS*\n\n"
                "Contact: @magicnigga\n"
                "⏱ Credited in 10 mins",
                reply_markup=get_back_button(),
                parse_mode='Markdown'
            )
        
        elif data == "menu_purchases":
            purchases = users[uid]["purchases"]
            await q.edit_message_text(
                f"📊 *PURCHASES*\n\n"
                f"Total: {purchases}\n"
                f"Member: {users[uid]['joined'][:10]}",
                reply_markup=get_back_button(),
                parse_mode='Markdown'
            )
        
        elif data == "menu_help":
            await q.edit_message_text(
                "❓ *HELP*\n\n"
                "Contact: @magicnigga\n"
                "Hours: 24/7",
                reply_markup=get_back_button(),
                parse_mode='Markdown'
            )
        
        elif data.startswith("cat_"):
            cat_index = int(data.split("_")[1])
            products_dict = context.user_data.get('products_dict', {})
            categories_list = context.user_data.get('categories_list', [])
            
            if cat_index >= len(categories_list):
                await q.edit_message_text("❌ Category not found")
                return
            
            cat_name = categories_list[cat_index]
            products_list = products_dict.get(cat_name, [])
            
            text = f"📦 *{cat_name.upper()}*\n\n"
            text += f"Products: {len(products_list)}\n\n"
            
            buttons = []
            for i, prod in enumerate(products_list[:25]):
                try:
                    orig_price = float(prod["price"])
                    resale_price = apply_markup(orig_price)
                    name = prod["name"][:20]
                    amount = prod.get("amount", 0)
                    pid = prod["id"]
                    
                    buttons.append([InlineKeyboardButton(
                        f"🛒 {name}\n${resale_price} | {amount}",
                        callback_data=f"buy_{i}_{cat_index}_{pid}_{resale_price}"
                    )])
                    text += f"• {name} - ${resale_price}\n"
                except:
                    pass
            
            buttons.append([InlineKeyboardButton("⬅️ Back", callback_data="menu_products")])
            await q.edit_message_text(text, reply_markup=InlineKeyboardMarkup(buttons), parse_mode='Markdown')
        
        elif data.startswith("buy_"):
            parts = data.split("_")
            pid = parts[2]
            resale_price = float(parts[3])
            
            bal = users[uid]["balance"]
            if bal < resale_price:
                await q.edit_message_text(
                    f"❌ INSUFFICIENT FUNDS\n\n"
                    f"Balance: ${bal:.2f}\n"
                    f"Need: ${resale_price:.2f}",
                    reply_markup=get_back_button(),
                    parse_mode='Markdown'
                )
                return
            
            users[uid]["balance"] -= resale_price
            users[uid]["purchases"] += 1
            save_users(users)
            
            await q.edit_message_text(
                f"✅ *PURCHASE SUCCESSFUL!* 🎉\n\n"
                f"Product: {pid}\n"
                f"Price: ${resale_price:.2f}\n"
                f"Balance: ${users[uid]['balance']:.2f}",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🛍️ Shop More", callback_data="menu_products")],
                    [InlineKeyboardButton("🏠 Menu", callback_data="menu_main")]
                ]),
                parse_mode='Markdown'
            )
            logger.info(f"Purchase: {uid} - ${resale_price} - {pid}")
    
    except Exception as e:
        logger.error(f"Callback error: {e}")
        await q.edit_message_text(f"❌ Error: {e}")

def main():
    print("=" * 70)
    print("🏪 JEJELAYE TELEGRAM BOT 🏪")
    print("=" * 70)
    print("🚀 Starting bot...")
    
    global users
    users = load_users()
    logger.info(f"Loaded {len(users)} users")
    
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_callback))
    
    logger.info("✅ BOT STARTED")
    print("✅ Bot is LIVE!")
    
    try:
        app.run_polling()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"❌ Error: {e}")

if __name__ == '__main__':
    main()
EOF
