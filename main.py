import discord
from discord.ext import commands
import os
import asyncio
from dotenv import load_dotenv

import logging
# Bật ghi log toàn bộ hoạt động mạng của Discord
logging.basicConfig(level=logging.INFO)

# Đọc mã Token từ file .env
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

# Cấu hình Intents (Quyền để bot đọc được tin nhắn chat)
intents = discord.Intents.default()
intents.message_content = True

# Khởi tạo bot với tiền tố lệnh là "!" (Bạn có thể đổi thành dấu khác)
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"=====================================")
    print(f"Đã đăng nhập thành công: {bot.user}")
    print(f"Bot đã sẵn sàng hoạt động!")
    print(f"=====================================")

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return
    
    print(f"[DEBUG] {message.author} vừa gõ: '{message.content}'")
    
    # BẮT BUỘC PHẢI CÓ DÒNG NÀY ĐỂ LỆNH !JOIN HOẠT ĐỘNG
    await bot.process_commands(message)

async def main():
    # Nạp module xử lý lệnh (cogs) kèm theo máy quét lỗi
    try:
        await bot.load_extension("cogs.tts_cog")
        print("[HỆ THỐNG] Đã nạp thành công thư mục lệnh cogs.tts_cog")
    except Exception as e:
        print(f"=====================================")
        print(f"[LỖI NẠP MODULE] File tts_cog.py đang bị lỗi: {e}")
        print(f"=====================================")
    
    # Bắt đầu chạy bot
    async with bot:
        await bot.start(TOKEN)

if __name__ == "__main__":
    asyncio.run(main())