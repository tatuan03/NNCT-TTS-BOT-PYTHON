import discord
from discord.ext import commands
import asyncio
import re
from services.tts_engine import generate_audio, cleanup_audio
import os
import psutil

def clean_text(text):
    # 1. Lọc link, định dạng emoji, và dấu tag @ (Như cũ)
    text = re.sub(r'http[s]?://\S+', '', text)
    text = re.sub(r'<a?:\w+:\d+>', '', text)
    text = text.replace('@', '')
    text = text.strip()
    
    # MỚI - LỚP GIÁP 2: Chống spam đè phím (VD: aaaaaaaa -> aa)
    # Nếu một chữ cái bị lặp lại từ 4 lần trở lên, tự động ép xuống còn 2 lần
    text = re.sub(r'(.)\1{3,}', r'\1\1', text)
    
    # MỚI - LỚP GIÁP 3: Chống spam lặp từ (VD: alo alo alo alo alo -> alo alo)
    # Nếu cùng một từ được gõ lặp lại từ 4 lần liên tiếp trở lên, ép xuống còn 2 lần
    text = re.sub(r'(\b\w+\b)(?:\s+\1){3,}', r'\1 \1', text, flags=re.IGNORECASE)
    
    # MỚI - LỚP GIÁP 4: Giới hạn độ dài tuyệt đối (Cắt mỏ neo)
    # Nếu tin nhắn vẫn quá dài (trên 150 ký tự), dùng kéo cắt bỏ phần đuôi
    if len(text) > 150:
        text = text[:150] + "... vân vân"
        
    return text

class TTSCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_channel_id = None
        self.tts_queue = []
        self.is_processing = False
        
        # MỚI: Bộ nhớ ngắn hạn để chống spam
        self.last_author_id = None
        self.last_message_content = None
        self.spam_count = 0

    @commands.command(name="join", help="Gọi bot vào phòng thoại")
    async def join(self, ctx):
        if not ctx.message.author.voice:
            await ctx.send("Bạn phải vào một phòng thoại trước đã!")
            return
        
        channel = ctx.message.author.voice.channel
        
        try:
            if ctx.voice_client is not None:
                await ctx.voice_client.move_to(channel)
                self.active_channel_id = ctx.channel.id 
                await ctx.send(f"Đã chuyển sang phòng: {channel.name}. Sẵn sàng đọc tin nhắn!")
            else:
                await channel.connect()
                self.active_channel_id = ctx.channel.id 
                await ctx.send(f"Đã tham gia phòng: {channel.name}. Sẵn sàng đọc tin nhắn!")
                
        except discord.Forbidden:
            # Bắt lỗi khi bot không có quyền Connect vào phòng thoại
            await ctx.send(f"❌ Bot không có quyền truy cập vào phòng thoại **{channel.name}**. Vui lòng mở khóa phòng hoặc cấp quyền cho bot!")
        except discord.ClientException:
            # Bắt lỗi khi luồng âm thanh của Discord bị lỗi nội bộ
            await ctx.send("❌ Đã xảy ra lỗi kết nối âm thanh với Discord. Vui lòng thử lại sau.")

    @commands.command(name="leave", help="Đuổi bot khỏi phòng")
    async def leave(self, ctx):
        self.active_channel_id = None
        self.tts_queue.clear() 
        
        if ctx.voice_client:
            await ctx.voice_client.disconnect()
            await ctx.send("Đã rời phòng!")
        else:
            await ctx.send("Bot hiện không ở trong phòng nào.")

    async def process_queue(self, voice_client):
        self.is_processing = True
        
        while len(self.tts_queue) > 0:
            if not voice_client or not voice_client.is_connected():
                self.tts_queue.clear()
                break
                
            text = self.tts_queue.pop(0)
            
            try:
                if not text.strip():
                    continue

                file_path = await generate_audio(text)
                
                play_event = asyncio.Event()
                
                def after_playing(error):
                    if error:
                        print(f"Lỗi phát âm thanh: {error}")
                    cleanup_audio(file_path)
                    self.bot.loop.call_soon_threadsafe(play_event.set)
                    
                source = discord.FFmpegPCMAudio(file_path)
                voice_client.play(source, after=after_playing)
                
                await play_event.wait()
                
            except Exception as e:
                print(f"[BỎ QUA TIN NHẮN] Lỗi khi đọc câu '{text}': {e}")
                continue 
            
        self.is_processing = False

    @commands.command(name="say", help="Đọc văn bản theo lệnh")
    async def say(self, ctx, *, text: str):
        if not ctx.message.author.voice:
            await ctx.send("Bạn phải vào phòng thoại để nghe bot đọc!")
            return

        voice_client = ctx.voice_client
        if not voice_client:
            channel = ctx.message.author.voice.channel
            voice_client = await channel.connect()

        self.tts_queue.append(text)
        await ctx.send(f"Đã thêm vào hàng đợi: *{text}*")
        
        if not self.is_processing:
            self.bot.loop.create_task(self.process_queue(voice_client))

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author == self.bot.user or message.content.startswith("!"):
            return

        if self.active_channel_id == message.channel.id:
            voice_client = message.guild.voice_client
            
            if voice_client and voice_client.is_connected():
                
                # MỚI 1: Dùng clean_content thay vì content để dịch ID Tag thành Tên thật
                cleaned_content = clean_text(message.clean_content)
                
                if not cleaned_content:
                    return
                    
                # MỚI 2: Thuật toán chống Spam cùng 1 câu nói
                if self.last_author_id == message.author.id and self.last_message_content == cleaned_content:
                    self.spam_count += 1
                    # Nếu một người nhắn lặp lại câu cũ từ lần thứ 3 trở đi -> Bỏ qua ngay lập tức
                    if self.spam_count >= 2:
                        return
                else:
                    # Nếu nhắn câu khác, hoặc người khác nhắn -> Đặt lại bộ đếm về 0
                    self.last_author_id = message.author.id
                    self.last_message_content = cleaned_content
                    self.spam_count = 0
                
                text_to_read = f"{message.author.display_name} nói {cleaned_content}"
                
                self.tts_queue.append(text_to_read)
                
                if not self.is_processing:
                    self.bot.loop.create_task(self.process_queue(voice_client))

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        # Chỉ quan tâm đến sự thay đổi trạng thái của chính con bot
        if member == self.bot.user:
            
            # Case A: Bot bị kick hoặc ngắt kết nối hoàn toàn
            if after.channel is None:
                self.active_channel_id = None
                self.tts_queue.clear()
                self.is_processing = False
                print("[HỆ THỐNG] Bot đã bị ngắt kết nối khỏi phòng thoại. Đã dọn dẹp hàng đợi.")
            
            # Case B: Bot bị Admin kéo thủ công sang phòng khác
            elif before.channel is not None and before.channel != after.channel:
                # Dọn hàng đợi cũ để tránh bot mang tin nhắn từ phòng cũ sang phòng mới đọc
                self.tts_queue.clear()
                self.is_processing = False
                print(f"[HỆ THỐNG] Bot bị chuyển thủ công sang phòng: {after.channel.name}. Đã dọn dẹp hàng đợi.")

    @commands.command(name="stats", help="Xem lượng RAM và CPU bot đang dùng")
    async def stats(self, ctx):
        # Lấy ID của tiến trình Python đang chạy bot
        process = psutil.Process(os.getpid())
        
        # Tính toán RAM (từ Byte sang Megabyte)
        ram_usage = process.memory_info().rss / (1024 * 1024)
        
        # Lấy % CPU (interval=0.1 để lấy mẫu trong 0.1 giây)
        cpu_usage = process.cpu_percent(interval=0.1)
        
        # Gửi báo cáo lên Discord
        await ctx.send(f"📊 **Thông số hệ thống Bot:**\n"
                       f"- 💾 **RAM:** `{ram_usage:.2f} MB`\n"
                       f"- ⚙️ **CPU:** `{cpu_usage}%`")

async def setup(bot):
    await bot.add_cog(TTSCog(bot))