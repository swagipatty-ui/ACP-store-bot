#!/usr/bin/env python3
"""
🏪 PROFESSIONAL SOCIAL ACCOUNTS RESALE BOT
JEJELAYE API Only - Single Source of Truth
43% Markup Applied to All Prices
"""

import logging
import json
import os
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters
import requests
from typing import List, Dict, Tuple

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[logging.FileHandler('bot.log'), logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# ========== CONFIGURATION ==========
TELEGRAM_TOKEN = 'YOUR_BOT_TOKEN_HERE'
ADMIN_ID = YOUR_ADMIN_ID_HERE

# JEJELAYE API (Only Source)
JEJELAYE_API_BASE_URL = 'https://jejelayegct.com.ng/api/v1'
JEJELAYE_API_TOKEN = '149|FgZo2xfcofM7AFTGwHLXFe1wQbygvSeJuzTPKhwec21d1df9'
API_NAME = "JEJELAYE"

# Business Settings
MARKUP_PERCENT = 43  # 43% markup on all prices
CURRENCY = 'USD'
USDT_ADDRESS = '9iSxbfgskyBdXEfniWTZ4pGUi4qXRnRGSuFu8dAVanbZ'
ADMIN_USERNAME = '@magicnigga'
STORE_NAME = "🏪 PREMIUM ACCOUNTS STORE"

DATA_FILE = 'users.json'
CACHE_FILE = 'products_cache.json'

# ========== DATA MANAGEMENT ==========
def load_users():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_users(users):
    try:
        with open(DATA_FILE, 'w') as f:
            json.dump(users, f, indent=2)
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

# ========== API FUNCTIONS ==========
def get_jejelaye_products() -> Tuple[Dict[str, List[Dict]], str]:
    """Fetch all products from JEJELAYE API"""
    try:
        url = f"{JEJELAYE_API_BASE_URL}/products"
        headers = {
            "Authorization": f"Bearer {JEJELAYE_API_TOKEN}",
            "Content-Type": "application/json"
        }
        
        logger.info("Fetching products from JEJELAYE API...")
        r = requests.get(url, headers=headers, timeout=15)
        
        if r.status_code == 200:
            data = r.json()
            logger.info(f"JEJELAYE API Status: {data.get('status')}")
            
            # Handle different response formats
            if isinstance(data, dict):
                products = data.get("data", data.get("products", data.get("items", [])))
                if isinstance(products, list):
                    return convert_products_to_categories(products), API_NAME
            elif isinstance(data, list):
                return convert_products_to_categories(data), API_NAME
        
        logger.warning(f"JEJELAYE API returned status {r.status_code}")
        logger.warning(f"Response: {r.text[:500]}")
        return {}, API_NAME
    except requests.Timeout:
        logger.error("JEJELAYE API timeout")
        return {}, API_NAME
    except requests.ConnectionError:
        logger.error("JEJELAYE API connection error")
        return {}, API_NAME
    except Exception as e:
        logger.error(f"JEJELAYE API error: {e}")
        return {}, API_NAME

def convert_products_to_categories(products: List[Dict]) -> Dict[str, List[Dict]]:
    """Convert flat product list to categorized format"""
    try:
        categories = {}
        
        for prod in products:
            # Extract category
            category_name = prod.get("category", "General Products")
            
            if category_name not in categories:
                categories[category_name] = []
            
            # Normalize product structure
            normalized_prod = {
                "id": prod.get("id", prod.get("product_id", "")),
                "name": prod.get("name", prod.get("title", "Product")),
                "price": float(prod.get("price", prod.get("cost", 0))),
                "amount": prod.get("stock", prod.get("quantity", prod.get("amount", 0))),
                "description": prod.get("description", ""),
                "api_source": API_NAME
            }
            
            categories[category_name].append(normalized_prod)
        
        logger.info(f"✅ Converted {len(products)} products into {len(categories)} categories")
        return categories
    except Exception as e:
        logger.error(f"Conversion error: {e}")
        return {}

def apply_markup(price: float) -> float:
    """Apply 43% markup to price"""
    return round(price * (1 + MARKUP_PERCENT/100), 2)

# ========== UI FUNCTIONS ==========
def get_main_menu():
    keyboard = [
        [InlineKeyboardButton("💰 Check Balance", callback_data="menu_balance")],
        [InlineKeyboardButton("🛍️ Browse Products", callback_data="menu_products")],
        [InlineKeyboardButton("💵 Add Funds", callback_data="menu_deposit")],
        [InlineKeyboardButton("📊 My Purchases", callback_data="menu_purchases")],
        [InlineKeyboardButton("❓ Help & Support", callback_data="menu_help")]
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
    
    welcome_text = (
        f"{STORE_NAME}\n\n"
        f"👋 Welcome, {user_name}!\n\n"
        "🔥 *Premium Social Accounts at Unbeatable Prices*\n"
        f"💎 *Curated from Top Suppliers*\n"
        f"💸 *Markup: {MARKUP_PERCENT}% Above Cost*\n"
        "⚡ *Instant Account Delivery*\n"
        "🛡️ *100% Trusted & Verified*\n\n"
        "Choose an option below to explore! 👇"
    )
    
    await update.message.reply_text(
        welcome_text,
        reply_markup=get_main_menu(),
        parse_mode='Markdown'
    )
    logger.info(f"User started: {uid}")

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle all callback queries"""
    q = update.callback_query
    await q.answer()
    
    uid = str(q.from_user.id)
    data = q.data
    ensure_user(uid)
    
    try:
        # Main menu
        if data == "menu_main":
            await q.edit_message_text(
                f"{STORE_NAME}\n\n👋 Welcome back!\n\nChoose an option below 👇",
                reply_markup=get_main_menu(),
                parse_mode='Markdown'
            )
        
        # Balance
        elif data == "menu_balance":
            bal = users[uid]["balance"]
            purchases = users[uid]["purchases"]
            
            await q.edit_message_text(
                f"💰 *YOUR ACCOUNT BALANCE*\n\n"
                f"Current Balance: `${bal:.2f}`\n"
                f"Total Purchases: {purchases}\n\n"
                f"{'✅ You have sufficient funds!' if bal > 0 else '💵 Add funds to start shopping'}",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("💵 Add Funds", callback_data="menu_deposit")],
                    [InlineKeyboardButton("⬅️ Back", callback_data="menu_main")]
                ]),
                parse_mode='Markdown'
            )
        
        # Products
        elif data == "menu_products":
            await q.edit_message_text("⏳ Loading catalog from JEJELAYE...")
            
            unified, _ = get_jejelaye_products()
            
            if not unified:
                await q.edit_message_text(
                    "❌ No products available at the moment. Please try again later.",
                    reply_markup=get_back_button()
                )
                return
            
            # Store unified products in context
            context.user_data['unified_products'] = unified
            context.user_data['categories_list'] = sorted(unified.keys())
            
            text = (
                f"🛍️ *SELECT A CATEGORY*\n\n"
                f"Total Categories: {len(unified)}\n"
                f"Total Products: {sum(len(p) for p in unified.values())}\n\n"
                "Click below to browse! 👇"
            )
            buttons = []
            
            for i, cat_name in enumerate(context.user_data['categories_list']):
                count = len(unified[cat_name])
                buttons.append([
                    InlineKeyboardButton(f"📁 {cat_name} ({count})", callback_data=f"cat_{i}")
                ])
            
            buttons.append([InlineKeyboardButton("⬅️ Back", callback_data="menu_main")])
            
            await q.edit_message_text(
                text,
                reply_markup=InlineKeyboardMarkup(buttons),
                parse_mode='Markdown'
            )
        
        # Deposit
        elif data == "menu_deposit":
            await q.edit_message_text(
                f"💵 *ADD FUNDS*\n\n"
                f"Send USDT (TRC20):\n`{USDT_ADDRESS}`\n\n"
                f"Then proof to: {ADMIN_USERNAME}\n\n"
                f"⏱ Credited in ~10 minutes",
                reply_markup=get_back_button(),
                parse_mode='Markdown'
            )
        
        # Purchase History
        elif data == "menu_purchases":
            purchases = users[uid]["purchases"]
            text = (
                f"📊 *YOUR PURCHASES*\n\n"
                f"Total Purchases: {purchases}\n"
                f"Member Since: {users[uid]['joined'][:10]}\n\n"
                "Keep shopping for more great deals! 🛍️"
            )
            await q.edit_message_text(
                text,
                reply_markup=get_back_button(),
                parse_mode='Markdown'
            )
        
        # Help
        elif data == "menu_help":
            await q.edit_message_text(
                f"❓ *HELP & SUPPORT*\n\n"
                f"📱 *Contact: {ADMIN_USERNAME}*\n\n"
                f"Hours: 24/7\n"
                f"Response: Usually under 5 mins\n\n"
                f"Common Issues:\n"
                f"• Balance not updating? Contact admin\n"
                f"• Product out of stock? We restock daily\n"
                f"• Need assistance? Click contact above",
                reply_markup=get_back_button(),
                parse_mode='Markdown'
            )
        
        # Category selection
        elif data.startswith("cat_"):
            try:
                cat_index = int(data.split("_")[1])
                unified = context.user_data.get('unified_products', {})
                categories_list = context.user_data.get('categories_list', [])
                
                if cat_index >= len(categories_list):
                    await q.edit_message_text("❌ Category not found")
                    return
                
                cat_name = categories_list[cat_index]
                products_list = unified.get(cat_name, [])
                
                if not products_list:
                    await q.edit_message_text("📭 No products in this category")
                    return
                
                text = f"📦 *{cat_name.upper()}*\n\n"
                text += f"Available: {len(products_list)} products\n\n"
                
                buttons = []
                
                for i, prod in enumerate(products_list[:30]):
                    try:
                        orig_price = float(prod.get("price", 0))
                        resale_price = apply_markup(orig_price)
                        
                        name = prod.get("name", "Product")[:30]
                        pid = str(prod.get("id", ""))
                        stock = prod.get("amount", 0)
                        
                        # Create callback with all needed info
                        callback_id = f"buy_{i}_{cat_index}_{pid}_{resale_price}_{orig_price}"
                        
                        buttons.append([
                            InlineKeyboardButton(
                                f"🛒 {name}\n   ${resale_price} | 📦 {stock}",
                                callback_data=callback_id
                            )
                        ])
                        
                        text += f"• {name}\n  💰 ${resale_price} | 📦 {stock}\n"
                    except Exception as e:
                        logger.error(f"Product error: {e}")
                
                if len(products_list) > 30:
                    text += f"\n_Showing 30 of {len(products_list)} products. Contact {ADMIN_USERNAME} for more._\n"
                
                buttons.append([InlineKeyboardButton("⬅️ Back", callback_data="menu_products")])
                
                await q.edit_message_text(
                    text,
                    reply_markup=InlineKeyboardMarkup(buttons),
                    parse_mode='Markdown'
                )
            except Exception as e:
                logger.error(f"Category error: {e}")
                await q.edit_message_text("❌ Error loading category")
        
        # Product purchase
        elif data.startswith("buy_"):
            try:
                parts = data.split("_")
                _, prod_idx, cat_idx, pid, your_price, orig_price = parts[0:6]
                
                your_price = float(your_price)
                
            except Exception as e:
                logger.error(f"Parse error: {e}")
                await q.edit_message_text("❌ Invalid product data")
                return
            
            bal = users[uid]["balance"]
            
            if bal < your_price:
                await q.edit_message_text(
                    f"❌ *INSUFFICIENT BALANCE*\n\n"
                    f"You have: `${bal:.2f}`\n"
                    f"Need: `${your_price:.2f}`\n"
                    f"Short: `${your_price - bal:.2f}`\n\n"
                    f"💵 Add funds to continue",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("💵 Add Funds", callback_data="menu_deposit")],
                        [InlineKeyboardButton("⬅️ Back", callback_data="menu_main")]
                    ]),
                    parse_mode='Markdown'
                )
                return
            
            # Deduct balance
            users[uid]["balance"] -= your_price
            users[uid]["purchases"] += 1
            users[uid]["purchase_history"].append({
                "date": datetime.now().isoformat(),
                "product": pid,
                "price": your_price,
                "api": API_NAME
            })
            save_users(users)
            
            await q.edit_message_text(
                f"✅ *PURCHASE SUCCESSFUL!* 🎉\n\n"
                f"Product ID: `{pid}`\n"
                f"Price: `${your_price:.2f}`\n\n"
                f"💰 New Balance: `${users[uid]['balance']:.2f}`\n"
                f"📦 Total Purchases: {users[uid]['purchases']}\n\n"
                f"Thank you for your purchase! 🙏",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🛍️ Shop More", callback_data="menu_products")],
                    [InlineKeyboardButton("🏠 Main Menu", callback_data="menu_main")]
                ]),
                parse_mode='Markdown'
            )
            logger.info(f"Purchase: {uid} - ${your_price:.2f} - Product {pid}")
    
    except Exception as e:
        logger.error(f"Callback error: {e}")
        await q.edit_message_text(f"❌ Error: {str(e)}")

# ========== MAIN ==========
def main():
    """Start the bot"""
    
    print("=" * 70)
    print("🏪 PROFESSIONAL ACCOUNTS RESALE BOT 🏪")
    print("=" * 70)
    print(f"✅ Telegram Token: {TELEGRAM_TOKEN[:20]}...")
    print(f"✅ Admin ID: {ADMIN_ID}")
    print(f"✅ API: {JEJELAYE_API_BASE_URL}")
    print(f"✅ Markup: {MARKUP_PERCENT}%")
    print(f"✅ Single API Mode: JEJELAYE ONLY")
    print("=" * 70)
    print("🚀 STARTING BOT...")
    print("=" * 70)
    
    # Load users
    global users
    users = load_users()
    logger.info(f"✅ Loaded {len(users)} users")
    
    # Validate config
    if TELEGRAM_TOKEN == 'YOUR_BOT_TOKEN_HERE':
        print("❌ ERROR: TELEGRAM_TOKEN not set!")
        print("Edit the file and add your token from @BotFather")
        return
    
    if ADMIN_ID == 'YOUR_ADMIN_ID_HERE':
        print("❌ ERROR: ADMIN_ID not set!")
        print("Edit the file and add your ID from @userinfobot")
        return
    
    # Create application
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    
    # Add handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_callback))
    
    logger.info("🏪 JEJELAYE-ONLY BOT STARTED")
    print("✅ Bot is LIVE and listening for commands...")
    print("📱 Send /start to your bot to begin")
    
    try:
        app.run_polling()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"❌ Error: {e}")

if __name__ == '__main__':
    main()
