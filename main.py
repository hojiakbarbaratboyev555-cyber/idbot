import asyncio
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

from fastapi import FastAPI
import uvicorn

TOKEN = "8227196818:AAFewQP3eKMtghRC7qSojVHhQz2jBKtgmwU"

bot = Bot(token=TOKEN)
dp = Dispatcher()
app = FastAPI()

# STATES
class Form(StatesGroup):
    user = State()
    channel = State()
    group = State()

# BUTTONS
keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="👤 Foydalanuvchi IDsi", callback_data="user")],
    [InlineKeyboardButton(text="📢 Kanal IDsi", callback_data="channel")],
    [InlineKeyboardButton(text="👥 Guruh IDsi", callback_data="group")]
])

# START
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer("🔎 Kerakli bo‘limni tanlang:", reply_markup=keyboard)

# USER
@dp.callback_query(F.data == "user")
async def user_btn(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "📌 Foydalanuvchi ID olish shartlari:\n\n"
        "1. Foydalanuvchi botga yozgan bo‘lishi kerak\n"
        "2. Username @ bilan bo‘lishi kerak\n\n"
        "⬇️ Username kiriting:"
    )
    await state.set_state(Form.user)

# CHANNEL
@dp.callback_query(F.data == "channel")
async def channel_btn(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "📌 Kanal ID olish shartlari:\n\n"
        "1. Bot kanalga admin bo‘lishi kerak\n"
        "2. Kanal public bo‘lishi kerak\n\n"
        "⬇️ Kanal username kiriting:"
    )
    await state.set_state(Form.channel)

# GROUP
@dp.callback_query(F.data == "group")
async def group_btn(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.answer(
        "📌 Guruh ID olish shartlari:\n\n"
        "1. Bot guruhda bo‘lishi kerak\n"
        "2. Guruh public bo‘lishi kerak\n\n"
        "⬇️ Guruh username kiriting:"
    )
    await state.set_state(Form.group)

# UNIVERSAL FUNCTION
async def get_chat_id(message: types.Message, state: FSMContext):
    username = message.text.strip()

    if not username.startswith("@"):
        await message.answer("❗ Username @ bilan boshlanishi kerak")
        return

    try:
        chat = await bot.get_chat(username)

        await message.answer(
            f"✅ Topildi!\n\n"
            f"📛 Username: {chat.username}\n"
            f"🆔 ID: {chat.id}\n"
            f"📌 Turi: {chat.type}"
        )

    except Exception:
        await message.answer(
            "❌ Bunday username mavjud emas yoki bot kira olmaydi.\nQaytadan urinib ko‘ring."
        )

    await state.clear()

# HANDLERS
@dp.message(Form.user)
async def user_handler(message: types.Message, state: FSMContext):
    await get_chat_id(message, state)

@dp.message(Form.channel)
async def channel_handler(message: types.Message, state: FSMContext):
    await get_chat_id(message, state)

@dp.message(Form.group)
async def group_handler(message: types.Message, state: FSMContext):
    await get_chat_id(message, state)

# FASTAPI ROUTE
@app.get("/")
def home():
    return {"status": "Bot ishlayapti"}

# STARTUP
@app.on_event("startup")
async def on_startup():
    asyncio.create_task(dp.start_polling(bot))

# MAIN
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    uvicorn.run(app, host="0.0.0.0", port=port)
