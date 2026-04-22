import os
import asyncio
import random
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiohttp import web

# =====================
# ENV
# =====================
BOT_TOKEN = os.getenv("8401348680:AAFIP8gecpolJEGzBJWCAzDZrYQRoJRFVXQ")
ADMIN_ID = int(os.getenv("8223476380", "0"))
PORT = int(os.getenv("PORT", 10000))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# =====================
# GAME STATE
# =====================
games = {}


def get_game(chat_id):
    if chat_id not in games:
        games[chat_id] = {
            "started": False,
            "players": {},   # uid -> data
            "money": {},
            "gold": {},
        }
    return games[chat_id]


def is_in_game(game, uid):
    return uid in game["players"]


def is_alive(game, uid):
    return game["players"].get(uid, {}).get("alive", False)


def only_active(func):
    async def wrapper(message: types.Message, *args, **kwargs):
        game = get_game(message.chat.id)
        uid = message.from_user.id

        if not is_in_game(game, uid):
            return await message.answer("❌ Siz o‘yinda emassiz")

        if game["started"] and not is_alive(game, uid):
            return await message.answer("💀 Siz o‘lgansiz")

        return await func(message, *args, **kwargs)

    return wrapper


# =====================
# WEB SERVER (RENDER PORT FIX)
# =====================
async def handle(request):
    return web.Response(text="Mafia bot is running ✅")


async def start_web():
    app = web.Application()
    app.router.add_get("/", handle)

    runner = web.AppRunner(app)
    await runner.setup()

    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()


# =====================
# JOIN GAME
# /game
# =====================
@dp.message(Command("game"))
async def join(message: types.Message):
    game = get_game(message.chat.id)
    uid = message.from_user.id

    if game["started"]:
        return await message.answer("❌ O‘yin allaqachon boshlangan")

    if uid not in game["players"]:
        game["players"][uid] = {
            "name": message.from_user.full_name,
            "alive": True,
            "afk": 0,
            "role": None
        }

    game["money"].setdefault(uid, 0)
    game["gold"].setdefault(uid, 0)

    await message.answer("✅ O‘yinga qo‘shildingiz")


# =====================
# EXIT
# =====================
@dp.message(Command("exit"))
async def exit_game(message: types.Message):
    game = get_game(message.chat.id)
    uid = message.from_user.id

    game["players"].pop(uid, None)

    await message.answer("🚪 Siz chiqdingiz")


# =====================
# START GAME (ADMIN ONLY)
# =====================
@dp.message(Command("startgame"))
async def start_game(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return await message.answer("❌ Faqat admin")

    game = get_game(message.chat.id)

    if len(game["players"]) < 4:
        return await message.answer("❌ Kamida 4 o‘yinchi kerak")

    game["started"] = True

    roles = ["Mafia", "Doctor", "Commissar", "Don"]
    roles += ["Citizen"] * max(0, len(game["players"]) - 4)

    random.shuffle(roles)

    for i, uid in enumerate(game["players"]):
        game["players"][uid]["role"] = roles[i]
        await bot.send_message(uid, f"🎭 Rol: {roles[i]}")

    await message.answer("🎮 O‘yin boshlandi!")


# =====================
# MONEY TRANSFER (ONLY ACTIVE PLAYERS)
# =====================
@dp.message(Command("money"))
@only_active
async def money(message: types.Message):
    if not message.reply_to_message:
        return await message.answer("❌ Reply qiling")

    try:
        amount = int(message.text.split()[1])
    except:
        return await message.answer("❌ /money 100")

    game = get_game(message.chat.id)

    sender = message.from_user.id
    receiver = message.reply_to_message.from_user.id

    if game["money"].get(sender, 0) < amount:
        return await message.answer("❌ Yetarli pul yo‘q")

    game["money"][sender] -= amount
    game["money"][receiver] += amount

    await message.answer("💶 O‘tkazildi")


# =====================
# GOLD TRANSFER (ONLY ACTIVE PLAYERS)
# =====================
@dp.message(Command("gold"))
@only_active
async def gold(message: types.Message):
    if not message.reply_to_message:
        return await message.answer("❌ Reply qiling")

    try:
        amount = int(message.text.split()[1])
    except:
        return await message.answer("❌ /gold 50")

    game = get_game(message.chat.id)

    sender = message.from_user.id
    receiver = message.reply_to_message.from_user.id

    if game["gold"].get(sender, 0) < amount:
        return await message.answer("❌ Olmos yetarli emas")

    game["gold"][sender] -= amount
    game["gold"][receiver] += amount

    await message.answer("💎 O‘tkazildi")


# =====================
# PROFILE
# =====================
@dp.message(Command("profile"))
async def profile(message: types.Message):
    game = get_game(message.chat.id)
    uid = message.from_user.id

    user = game["players"].get(uid)
    if not user:
        return await message.answer("❌ Siz o‘yinda emassiz")

    text = f"""
👤 {user['name']}

💶 Pullar: {game['money'].get(uid, 0)}
💎 Olmos: {game['gold'].get(uid, 0)}

🎭 Rol: {user.get('role')}
"""
    await message.answer(text)


# =====================
# AFK SYSTEM (4 STRIKE EXIT)
# =====================
async def afk_system():
    while True:
        for game in games.values():
            for uid, p in game["players"].items():
                if not p["alive"]:
                    continue

                p["afk"] += 1

                if p["afk"] >= 4:
                    p["alive"] = False
                    game["players"].pop(uid, None)

        await asyncio.sleep(60)


# =====================
# MAIN
# =====================
async def main():
    asyncio.create_task(start_web())   # PORT SERVER
    asyncio.create_task(afk_system())  # AFK LOOP

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
