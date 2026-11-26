# Anti Promo Video Studio (60fps · VieNeu-TTS v3 Turbo · Antigravity Skill)

Bộ **Repo + Skill chuẩn cho Google Antigravity** giúp bạn (và AI) tự động sản xuất video quảng cáo / giới thiệu sản phẩm chuẩn **60fps (H.264 CRF 16)** cho **Facebook Reels / TikTok (`9:16`)**, **Facebook News Feed (`4:5`)** và **YouTube (`16:9`)** chỉ từ **1 file `project.json`** hoặc một câu lệnh chat trong Antigravity.

![Contact Sheet kiểm chứng thành phẩm 9:16 tự động](docs/preview_9x16.jpg)

## Điểm nổi bật
- **Giọng đọc tiếng Việt chuyên nghiệp `VieNeu-TTS v3 Turbo` (48kHz ONNX)**: tự nhiên như người thật, chọn từ 25 giọng 3 miền (*Hải Đăng*, *Mai Anh*, *Thiện Minh*, *Thùy Dung*...), chạy mượt ngay trên CPU máy cá nhân mà không cần cài PyTorch hay trả phí API.
- **Chuỗi xử lý âm thanh Broadcast**: EQ ấm giọng + Compressor + nhạc nền studio 2 giai đoạn (tặng kèm sẵn 2 track sạch bản quyền `hook_pulse.mp3` & `cinema_inspire.mp3`) + tự động giảm nhạc nền `-10 dB` khi có tiếng nói (sidechain ducking) + chuẩn âm lượng **`-14.5 LUFS`**.
- **Đồ họa điện ảnh 60fps + Phụ đề Karaoke nhảy từng từ**: xuất đa luồng song song bằng Playwright Chromium → FFmpeg, font offline `Google Sans` tròn dấu tiếng Việt, hiệu ứng bokeh & tia sáng chuyển cảnh, đã tính sẵn **Safe Zone** cho nút tương tác của Facebook Reels.
- **Tự động kiểm chứng (QC Contact Sheet)**: sau khi xuất xong tự đo `ffprobe`, `ebur128 LUFS` và cắt ảnh tổng hợp tất cả các cảnh (`contact_sheet_*.jpg`) để bạn và AI soi lỗi chỉ trong 5 giây.
- **Tích hợp sẵn Antigravity Skill**: nằm ngay tại `.agents/skills/promo-video-studio/SKILL.md` — mở repo bằng Antigravity là AI tự hiểu trọn quy trình đạo diễn 6 bước.

---

## Cài đặt nhanh trong 3 phút

Yêu cầu sẵn trên máy: **Python 3.11+** và **FFmpeg** (`winget install Gyan.FFmpeg` trên Windows hoặc `brew install ffmpeg` trên macOS).

### Windows (PowerShell)
```powershell
git clone https://github.com/vudanhdu2/anti-promo-video-studio.git
cd anti-promo-video-studio
.\setup.ps1
```

### macOS / Linux
```bash
git clone https://github.com/vudanhdu2/anti-promo-video-studio.git
cd anti-promo-video-studio
chmod +x setup.sh && ./setup.sh
```

---

## Chạy thử ngay dự án mẫu

```powershell
# Windows (xuất cả 2 định dạng 9:16 Reels và 4:5 Feed ở 60fps):
.\.venv\Scripts\python.exe studio\run_pipeline.py --project examples\clb-ai-demo --formats 9x16 4x5

# Hoặc xuất nháp nhanh 30fps chỉ bản 9:16:
.\.venv\Scripts\python.exe studio\run_pipeline.py --project examples\clb-ai-demo --formats 9x16 --fps 30
```

Thành phẩm xuất ra nằm trong `examples/clb-ai-demo/output/`:
- `promo_9x16.mp4` (`1080×1920`, Reels / Stories / TikTok)
- `promo_4x5.mp4` (`1080×1350`, Facebook News Feed)
- `contact_sheet_9x16.jpg` & `contact_sheet_4x5.jpg` (ảnh kiểm chứng tất cả các cảnh)

---

## Dùng với Google Antigravity (`anti`) — Ra lệnh là AI tự làm!

1. Mở thư mục `anti-promo-video-studio` trong **Google Antigravity** (hoặc copy thư mục `.agents/skills/promo-video-studio` vào workspace của bạn).
2. Nhắn trực tiếp cho Antigravity:
   > *"Dùng skill `promo-video-studio` tạo giúp tôi 2 video quảng cáo 9:16 và 4:5 dài khoảng 40 giây cho [tên sản phẩm / cửa hàng / cộng đồng của bạn], dùng giọng VieNeu Hải Đăng."*
3. Antigravity sẽ tự động: viết kịch bản 6–9 cảnh → tạo bộ ảnh bối cảnh đồng bộ → thu giọng **VieNeu-TTS** → hòa âm nhạc nền `-14.5 LUFS` → render 60fps → mở xem Contact Sheet kiểm lỗi rồi giao file MP4 hoàn chỉnh!

---

## Cấu trúc thư mục

```text
anti-promo-video-studio/
├── .agents/skills/promo-video-studio/
│   └── SKILL.md               # Skill dạy Antigravity quy trình làm video 6 bước
├── studio/
│   ├── run_pipeline.py        # Lệnh chạy trọn gói 1 chạm
│   ├── gen_voice.py           # Sinh giọng đọc VieNeu-TTS v3 Turbo 48kHz (có cache)
│   ├── master_audio.py        # Broadcast Vocal EQ + MusicGen BGM + Sidechain + Karaoke JSON
│   ├── engine.html            # Engine đồ họa chuyển động 60fps (7 layout có sẵn)
│   ├── render_video.py        # Render song song đa luồng Playwright -> FFmpeg CRF 16
│   ├── verify_video.py        # Kiểm chứng FFprobe + LUFS + xuất Contact Sheet
│   └── assets/
│       ├── fonts/             # Bộ font Google Sans offline chuẩn tiếng Việt
│       └── bgm/               # 2 bản nhạc nền studio sạch bản quyền
└── examples/
    └── clb-ai-demo/
        ├── project.json       # Toàn bộ kịch bản & cấu hình video mẫu
        └── assets/            # 6 ảnh bối cảnh mẫu sẵn dùng
```

## Tùy biến nhanh cho dự án của bạn
- **Đổi giọng đọc**: sửa `"preset": "Mai Anh"` hoặc `"Thiện Minh"` trong `project.json` (hoặc truyền `--voice "Mai Anh"`).
- **Đổi nhạc nền**: chép bất kỳ file `.mp3` / `.wav` nào vào thư mục dự án và trỏ `audio.bgm_intro` / `audio.bgm_main` trong `project.json`.
- **Các `layout` hỗ trợ sẵn trong `project.json`**: `hook`, `pain`, `breakthrough`, `metric`, `montage` (tự whip-cut 2 ảnh `image` → `image_b`), `pillars` (3 cam kết lớn), `cta`.

---

Chia sẻ từ **Cộng đồng AIHOT** ([aihot.vn](https://aihot.vn)) · Giấy phép mã nguồn mở **MIT**.
