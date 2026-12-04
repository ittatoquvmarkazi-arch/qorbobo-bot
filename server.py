"""
Qorbobo boti — server qismi (Render, bepul, 24/7).
Ismni qabul qiladi va navbatga qo'yadi. Videoni kompyuterdagi ishchi dastur Flow'da yasab yuboradi.
"""
import os
import time
import uuid
from collections import deque

from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

BOT_TOKEN = os.environ["BOT_TOKEN"]
ALLOWED_USER_ID = int(os.environ["ALLOWED_USER_ID"])
WORKER_KEY = os.environ["WORKER_KEY"]
BASE_URL = os.environ.get("BASE_URL") or os.environ.get("RENDER_EXTERNAL_URL", "")
PORT = int(os.environ.get("PORT", "10000"))
SECRET = "qorbobo-webhook"

bot = Bot(BOT_TOKEN)
dp = Dispatcher()
navbat = deque()
oxirgi_aloqa = {"vaqt": 0.0}   # kompyuter oxirgi marta qachon so'radi


@dp.message(CommandStart())
async def start(m: Message):
    if m.from_user.id != ALLOWED_USER_ID:
        await m.answer("Bu bot shaxsiy.")
        return
    await m.answer("Assalomu alaykum! Ism yozing — Qorbobo o'sha ism bilan tabrik aytadi. 🎅")


@dp.message(F.text)
async def ism(m: Message):
    if m.from_user.id != ALLOWED_USER_ID:
        await m.answer("Bu bot shaxsiy.")
        return
    ism = m.text.strip().replace('"', "")
    if ism.startswith("/") or not ism or len(ism) > 30:
        await m.answer("Faqat ism yozing (30 belgigacha).")
        return
    if time.time() - oxirgi_aloqa["vaqt"] > 60:
        await m.answer("💤 Kompyuter hozir o'chiq yoki dastur yopiq. boshlash.bat ni ishga tushirib, ismni qayta yuboring.")
        return
    navbat.append({"id": uuid.uuid4().hex[:8], "ism": ism, "chat_id": m.chat.id})
    await m.answer(f"🎬 {ism} uchun video Flow'da tayyorlanmoqda... ({len(navbat)}-navbat, 2–6 daqiqa)")


async def keyingi(request):
    if request.query.get("key") != WORKER_KEY:
        return web.Response(status=403)
    oxirgi_aloqa["vaqt"] = time.time()
    if navbat:
        return web.json_response(navbat.popleft())
    return web.Response(status=204)


async def health(request):
    return web.Response(text="ok")


async def on_startup(bot: Bot):
    await bot.set_webhook(f"{BASE_URL}/webhook", secret_token=SECRET)


def main():
    dp.startup.register(on_startup)
    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_get("/keyingi", keyingi)
    SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=SECRET).register(app, path="/webhook")
    setup_application(app, dp, bot=bot)
    web.run_app(app, host="0.0.0.0", port=PORT)


if __name__ == "__main__":
    main()
