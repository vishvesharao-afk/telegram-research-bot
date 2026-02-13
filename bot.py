from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, CallbackQueryHandler
import requests
from datetime import datetime

BOT_TOKEN = "8589670118:AAF5N4PtXUNb5HdvCPiGWXBU9SUSJ-TuAVo"

CURRENT_YEAR = datetime.now().year
YEARS = [CURRENT_YEAR - i for i in range(5)]

# Store user results temporarily
user_data_store = {}

# ---------------- START ----------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔬 Advanced Research Engine\n\n"
        "Use:\n"
        "/recent topic"
    )

# ---------------- PUBMED SEARCH ----------------
def pubmed_search(query, year):
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    params = {
        "db": "pubmed",
        "term": f"{query} AND ({year}[dp])",
        "retmode": "json",
        "retmax": 100
    }
    return requests.get(url, params=params).json()["esearchresult"]["idlist"]

def fetch_details(ids):
    ids = ",".join(ids)
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
    params = {
        "db": "pubmed",
        "id": ids,
        "retmode": "json"
    }
    return requests.get(url, params=params).json()

# ---------------- RECENT COMMAND ----------------
async def recent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = " ".join(context.args)

    if not query:
        await update.message.reply_text("Usage: /recent topic")
        return

    context.user_data["query"] = query

    keyboard = [
        [InlineKeyboardButton(str(year), callback_data=f"year_{year}")]
        for year in YEARS
    ]

    await update.message.reply_text(
        "Select Year:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ---------------- YEAR HANDLER ----------------
async def handle_year(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = context.user_data.get("query")
    year = update.callback_query.data.split("_")[1]

    await update.callback_query.answer()
    await update.callback_query.edit_message_text("Fetching articles... 🔎")

    ids = pubmed_search(query, year)

    if not ids:
        await update.callback_query.message.reply_text("No results found.")
        return

    details = fetch_details(ids)

    articles = []
    for id in ids:
        article = details["result"][id]
        title = article["title"]
        pubdate = article["pubdate"]
        journal = article["fulljournalname"]
        link = f"https://pubmed.ncbi.nlm.nih.gov/{id}/"

        articles.append(
            f"📌 {title}\n"
            f"📰 {journal}\n"
            f"📅 {pubdate}\n"
            f"🔗 {link}\n"
        )

    user_id = update.effective_user.id
    user_data_store[user_id] = articles

    await send_page(update, user_id, 0)

# ---------------- PAGINATION ----------------
async def send_page(update, user_id, page):
    articles = user_data_store[user_id]
    start = page * 10
    end = start + 10
    chunk = articles[start:end]

    message = "\n\n".join(chunk)

    keyboard = []
    if end < len(articles):
        keyboard.append(
            [InlineKeyboardButton("➡ Next", callback_data=f"next_{page+1}")]
        )

    reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None

    await update.callback_query.message.reply_text(message, reply_markup=reply_markup)

# ---------------- NEXT BUTTON ----------------
async def handle_next(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    page = int(update.callback_query.data.split("_")[1])

    await update.callback_query.answer()
    await send_page(update, user_id, page)

# ---------------- RUN ----------------
app = ApplicationBuilder().token(BOT_TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("recent", recent))
app.add_handler(CallbackQueryHandler(handle_year, pattern="^year_"))
app.add_handler(CallbackQueryHandler(handle_next, pattern="^next_"))

print("Bot running...")
app.run_polling()
