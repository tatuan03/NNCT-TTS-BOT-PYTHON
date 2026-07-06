import edge_tts
import uuid
import os

# Cấu hình giọng đọc mặc định
DEFAULT_VOICE = "vi-VN-HoaiMyNeural" 
# Thư mục chứa file âm thanh tạm thời
TEMP_DIR = "temp_audio"

# Đảm bảo thư mục lưu file tạm luôn tồn tại
if not os.path.exists(TEMP_DIR):
    os.makedirs(TEMP_DIR)

async def generate_audio(text: str, voice: str = DEFAULT_VOICE) -> str:
    """
    Nhận văn bản đầu vào và tạo ra file âm thanh mp3.
    Trả về đường dẫn file để bot Discord phát.
    """
    # Tạo tên file ngẫu nhiên để tránh xung đột khi nhiều người gọi cùng lúc
    file_name = f"{uuid.uuid4().hex}.mp3"
    file_path = os.path.join(TEMP_DIR, file_name)
    
    # Khởi tạo tiến trình TTS
    communicate = edge_tts.Communicate(text, voice)
    
    # Lưu luồng âm thanh thành file mp3
    await communicate.save(file_path)
    
    return file_path

def cleanup_audio(file_path: str):
    """
    Xóa file âm thanh sau khi bot đã phát xong để tránh rác server.
    """
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
        except Exception as e:
            print(f"Lỗi khi xóa file {file_path}: {e}")