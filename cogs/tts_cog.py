import discord
from discord.ext import commands
import asyncio
from services.tts_engine import generate_audio, cleanup_audio

class TTSCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.active_channel_id = None
        
        # MỚI: Thêm danh sách chờ và cờ đánh dấu trạng thái
        self.tts_queue = []
        self.is_processing = False

    @commands.command(name="join", help="Gọi bot vào phòng thoại")
    async def join(self, ctx):
        if not ctx.message.author.voice:
            await ctx.send("Bạn phải vào một phòng thoại trước đã!")
            return
        
        channel = ctx.message.author.voice.channel
        self.active_channel_id = ctx.channel.id 
        
        if ctx.voice_client is not None:
            await ctx.voice_client.move_to(channel)
            await ctx.send(f"Đã chuyển sang phòng: {channel.name}. Sẵn sàng đọc tin nhắn!")
        else:
            await channel.connect()
            await ctx.send(f"Đã tham gia phòng: {channel.name}. Sẵn sàng đọc tin nhắn!")

    @commands.command(name="leave", help="Đuổi bot khỏi phòng")
    async def leave(self, ctx):
        self.active_channel_id = None
        # MỚI: Xóa sạch hàng đợi khi bot rời phòng
        self.tts_queue.clear() 
        
        if ctx.voice_client:
            await ctx.voice_client.disconnect()
            await ctx.send("Đã rời phòng!")
        else:
            await ctx.send("Bot hiện không ở trong phòng nào.")

    # MỚI: Hệ thống xử lý hàng đợi (Đã thêm bọc lỗi Try-Catch)
    async def process_queue(self, voice_client):
        self.is_processing = True
        
        while len(self.tts_queue) > 0:
            if not voice_client or not voice_client.is_connected():
                self.tts_queue.clear()
                break
                
            # Lấy câu đầu tiên ra khỏi hàng đợi
            text = self.tts_queue.pop(0)
            
            # ĐƯA VÀO KHỐI TRY...EXCEPT ĐỂ BẢO VỆ DÂY CHUYỀN
            try:
                # Bỏ qua nếu tin nhắn rỗng (chỉ có khoảng trắng)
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
                # Nếu API từ chối đọc (ví dụ do toàn icon), in ra lỗi và bỏ qua câu này
                print(f"[BỎ QUA TIN NHẮN] Lỗi khi đọc câu '{text}': {e}")
                continue # Lệnh này giúp vòng lặp chạy tiếp câu sau thay vì crash
            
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

        # Thay vì chê bot đang bận, đưa tin nhắn vào hàng đợi
        self.tts_queue.append(text)
        await ctx.send(f"Đã thêm vào hàng đợi: *{text}*")
        
        # Nếu bộ máy chưa chạy, kích hoạt bộ máy
        if not self.is_processing:
            self.bot.loop.create_task(self.process_queue(voice_client))

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author == self.bot.user or message.content.startswith("!"):
            return

        if self.active_channel_id == message.channel.id:
            voice_client = message.guild.voice_client
            
            if voice_client and voice_client.is_connected():
                # Bỏ cái logic return cũ đi, tống thẳng tin nhắn vào hàng đợi
                self.tts_queue.append(message.content)
                
                # Kích hoạt máy đọc nếu nó đang rảnh
                if not self.is_processing:
                    self.bot.loop.create_task(self.process_queue(voice_client))

async def setup(bot):
    await bot.add_cog(TTSCog(bot))