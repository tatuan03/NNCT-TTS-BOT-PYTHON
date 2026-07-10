import os
import uuid
import asyncio
from gtts import gTTS

# Đảm bảo thư mục lưu file tạm tồn tại
os.makedirs("temp_audio", exist_ok=True)

async def generate_audio(text: str) -> str:
    # Tạo tên file ngẫu nhiên để tránh xung đột khi nhiều người chat cùng lúc
    file_path = f"temp_audio/{uuid.uuid4()}.mp3"
    
    # Hàm tạo âm thanh bằng Google TTS
    def create_tts():
        # lang='vi' chính là gọi "chị Google" tiếng Việt xuất chuẩn
        tts = gTTS(text=text, lang='vi', slow=False)
        tts.save(file_path)
        
    # Chạy lệnh mượt mà trong nền để không làm treo hàng đợi (Queue) của Bot
    await asyncio.to_thread(create_tts)
    
    return file_path

def cleanup_audio(file_path: str):
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        print(f"Lỗi khi xóa file tạm: {e}")