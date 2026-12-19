import asyncio, os, logging, aiosqlite
from datetime import date
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

load_dotenv()
TOKEN=os.getenv("BOT_TOKEN","")
OWNER=int(os.getenv("OWNER_ID","0") or 0)
DB=os.getenv("DATABASE_PATH","data/bot.sqlite3")
NAME=os.getenv("BOT_NAME","Muse Token Manager")
FB=os.getenv("FACEBOOK_URL","https://facebook.com/anikhazra0")
YT=os.getenv("YOUTUBE_URL","")
BE=os.getenv("BEHANCE_URL","")

class Claim(StatesGroup):
    code=State()
    custom=State()

def kb(rows):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t,callback_data=d) for t,d in row] for row in rows])

HOME=kb([[("🎁 Daily Free · 3B","daily")],[("💎 Extra Rewards","extra")],[("📊 My Claims","history"),("👤 Creator","socials")]])
AMOUNTS=kb([[ (f"✨ {n}B",f"amount:{n}") for n in (3,4,5)],[(f"✨ {n}B",f"amount:{n}") for n in (7,10,15)],[("✏️ Custom amount","custom")],[("⬅️ Home","home")]])

async def db(query,args=(),fetch=False):
    os.makedirs(os.path.dirname(DB) or ".",exist_ok=True)
    async with aiosqlite.connect(DB) as c:
        c.row_factory=aiosqlite.Row
        cur=await c.execute(query,args); await c.commit()
        return await cur.fetchall() if fetch else cur.lastrowid

async def init():
    await db("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, joined TEXT DEFAULT CURRENT_TIMESTAMP, checkin TEXT)")
    await db("CREATE TABLE IF NOT EXISTS claims(id INTEGER PRIMARY KEY AUTOINCREMENT, uid INTEGER, kind TEXT, amount INTEGER, code TEXT, status TEXT, note TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")

async def home(m):
    await m.answer(f"🌌 <b>{NAME}</b>\n━━━━━━━━━━━━━━\nWelcome, {m.from_user.first_name}!\n\n🎁 Daily Free  ·  💎 Extra Rewards\n📊 Track your claim requests.",reply_markup=HOME)

async def start(m:Message,state:FSMContext):
    await state.clear()
    await db("INSERT OR IGNORE INTO users(id,name) VALUES(?,?)",(m.from_user.id,m.from_user.first_name))
    await home(m)

async def daily(c:CallbackQuery,state:FSMContext):
    await state.update_data(kind="DAILY",amount=3)
    await state.set_state(Claim.code)
    await c.message.edit_text("🎁 <b>DAILY FREE · 3B</b>\n\n🔑 Send your Muse invitation code.\n\nActual reward depends on Muse eligibility and its authorized reward system.")
    await c.answer()

async def extra(c:CallbackQuery):
    await c.message.edit_text("💎 <b>EXTRA REWARDS</b>\nChoose target:",reply_markup=AMOUNTS); await c.answer()

async def amount(c:CallbackQuery,state:FSMContext):
    n=int(c.data.split(":")[1]); await state.update_data(kind="EXTRA",amount=n); await state.set_state(Claim.code)
    await c.message.edit_text(f"💎 <b>{n}B target selected</b>\n\n🔑 Send your Muse invitation code. Target does not guarantee credit."); await c.answer()

async def custom(c:CallbackQuery,state:FSMContext):
    await state.set_state(Claim.custom); await c.message.edit_text("✏️ Enter custom target in billions (1–100)."); await c.answer()

async def custom_msg(m:Message,state:FSMContext):
    try: n=int(m.text.strip()); assert 1<=n<=100
    except: return await m.answer("Enter a whole number from 1 to 100.")
    await state.update_data(kind="EXTRA",amount=n); await state.set_state(Claim.code); await m.answer(f"🎯 {n}B selected. Now send your invitation code.")

async def code_msg(m:Message,state:FSMContext):
    code=(m.text or "").strip()
    if len(code)<4 or len(code)>100 or " " in code: return await m.answer("Send only a valid invitation code.")
    await state.update_data(code=code)
    d=await state.get_data()
    await m.answer(f"🔍 <b>Review</b>\n🎯 Target: {d['amount']}B\n🎟 Code: <code>{code[:3]}••••</code>\n\nSubmit request?",reply_markup=kb([[("🚀 Submit","submit")],[("✏️ Change code","change"),("🏠 Home","home")]]))

async def submit(c:CallbackQuery,state:FSMContext):
    d=await state.get_data()
    if not d.get("code"): return await c.answer("Enter code first.",show_alert=True)
    await c.message.edit_text("⏳ <b>Processing request…</b>\n▰▰▰▱▱")
    note="Demo mode: request stored only. No Muse API connected; no token credit was attempted."
    cid=await db("INSERT INTO claims(uid,kind,amount,code,status,note) VALUES(?,?,?,?,?,?)",(c.from_user.id,d["kind"],d["amount"],d["code"],"PENDING",note))
    await state.clear()
    await c.message.edit_text(f"🧾 <b>Request #{cid}</b>\n🟡 PENDING / DEMO\n🎯 Target: {d['amount']}B\n\n{note}\n\nNo token credit is claimed without Muse confirmation.",reply_markup=HOME)
    await c.answer("Request recorded")

async def history(c:CallbackQuery):
    rows=await db("SELECT id,amount,status,created FROM claims WHERE uid=? ORDER BY id DESC LIMIT 8",(c.from_user.id,),True)
    text="📊 <b>My Claims</b>\n"+("\n".join(f"#{r['id']} · {r['amount']}B · {r['status']} · {r['created']}" for r in rows) if rows else "\nNo requests yet.")
    await c.message.edit_text(text,reply_markup=HOME); await c.answer()

async def socials(c:CallbackQuery):
    links=[f"🎨 <b>{os.getenv('BRAND_NAME','Anik Hazra')}</b>\n{os.getenv('BRAND_ROLE','Brand Visualizer & Video Editor')}",f'📘 <a href="{FB}">Facebook</a>']
    if YT: links.append(f'▶️ <a href="{YT}">YouTube</a>')
    if BE: links.append(f'🖼️ <a href="{BE}">Behance</a>')
    await c.message.edit_text("\n".join(links),reply_markup=HOME,disable_web_page_preview=True); await c.answer()

async def owner(m:Message):
    if m.from_user.id!=OWNER or OWNER==0: return await m.answer("⛔ Owner access only.")
    users=(await db("SELECT COUNT(*) n FROM users",fetch=True))[0]["n"]
    claims=(await db("SELECT COUNT(*) n FROM claims",fetch=True))[0]["n"]
    await m.answer(f"🛡️ <b>OWNER CONSOLE</b>\n👥 Users: {users}\n🧾 Requests: {claims}\n⚙️ Mode: DEMO\n\nUse /recent to inspect latest requests.")

async def recent(m:Message):
    if m.from_user.id!=OWNER or OWNER==0: return
    rows=await db("SELECT id,uid,amount,status,created FROM claims ORDER BY id DESC LIMIT 10",fetch=True)
    await m.answer("🧾 <b>Recent requests</b>\n"+("\n".join(f"#{r['id']} · {r['uid']} · {r['amount']}B · {r['status']}" for r in rows) if rows else "No requests."))

async def main():
    if not TOKEN or TOKEN=="PASTE_TELEGRAM_BOT_TOKEN": raise RuntimeError("Set BOT_TOKEN environment variable.")
    logging.basicConfig(level=logging.INFO); await init()
    bot=Bot(TOKEN,default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp=Dispatcher(storage=MemoryStorage())
    dp.message.register(start,CommandStart()); dp.message.register(owner,Command("owner")); dp.message.register(recent,Command("recent"))
    dp.callback_query.register(daily,F.data=="daily"); dp.callback_query.register(extra,F.data=="extra")
    dp.callback_query.register(amount,F.data.startswith("amount:")); dp.callback_query.register(custom,F.data=="custom")
    dp.callback_query.register(submit,F.data=="submit"); dp.callback_query.register(history,F.data=="history"); dp.callback_query.register(socials,F.data=="socials")
    dp.callback_query.register(lambda c,s: c.message.edit_text("🏠 Main menu",reply_markup=HOME),F.data=="home")
    dp.callback_query.register(lambda c,s: c.answer("Send a new code."),F.data=="change")
    dp.message.register(custom_msg,Claim.custom); dp.message.register(code_msg,Claim.code)
    await dp.start_polling(bot)

if __name__=="__main__": asyncio.run(main())
