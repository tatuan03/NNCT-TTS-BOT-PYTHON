# Discord TTS Bot (Auto-Read & Queue System)

Bot Discord chuyển đổi văn bản thành giọng nói (Text-to-Speech) sử dụng thư viện `discord.py` và API Microsoft Edge TTS. Bot được tối ưu hóa cho các kênh đàm thoại trong server với cơ chế xếp hàng thông minh và tự động đọc tin nhắn thường.

## 🚀 Tính năng nổi bật

- **Tự động đọc tin nhắn thường (Auto-Read):** Không cần gõ lệnh `!say`, chỉ cần nhắn tin bình thường bot sẽ tự động bắt chữ và phát âm thanh ngay lập tức.
- **Khóa mục tiêu kênh (Channel Lock):** Bot chỉ đọc duy nhất tại kênh văn bản nơi bạn gõ lệnh `!join`. Hoàn toàn không "nghe lén" hay làm phiền các kênh chat khác trong server.
- **Hàng đợi âm thanh thông minh (Queue System):** Khi nhiều thành viên chat dồn dập cùng lúc, bot sẽ tự động xếp hàng và đọc lần lượt từng câu từ trên xuống dưới, không bị đè âm thanh hay sót chữ.
- **Áo giáp chống sập luồng (Fault Tolerance):** Tự động phát hiện và bỏ qua các tin nhắn lỗi (chứa toàn icon, ký tự đặc biệt, hoặc teencode nặng bị API từ chối) để điềm nhiên đọc tiếp các câu hợp lệ phía sau thay vì bị crash hệ thống.

## 🛠 Yêu cầu hệ thống

- **Python:** Phiên bản 3.11 trở lên.
- **FFmpeg:** Đã được cài đặt trên thiết bị và thêm vào biến môi trường (Environment Variables) để xử lý luồng âm thanh.

## ⚙️ Cấu hình cấu trúc File .env

DISCORD_TOKEN=Mã_Token_Bot_Của_Bạn_Ở_Đây

## 📦 Cài đặt các thư viện lõi

Mở Terminal tại thư mục gốc của dự án và chạy các lệnh sau để cài đặt/cập nhật phiên bản thư viện mới nhất (bao gồm cả giao thức mã hóa voice DAVE mới của Discord):

```bash
pip install -U "discord.py[voice]" PyNaCl edge-tts python-dotenv


## 📂 Cấu trúc thư mục dự án

Bot_TTS/
│
├── cogs/
│   └── tts_cog.py        # Logic xử lý các lệnh voice (!join, !leave, !say) và hàng đợi Queue
│
├── services/
│   └── tts_engine.py     # Kết nối API Microsoft Edge TTS để tạo và dọn dẹp file .mp3 tạm
│
├── .env                  # Lưu trữ mã Token bảo mật của Bot
├── main.py               # File chạy chính, nạp cấu hình và khởi động Bot
└── README.md             # Tài liệu hướng dẫn này
