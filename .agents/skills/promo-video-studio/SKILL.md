---
name: promo-video-studio
description: Tự động sản xuất video quảng cáo / giới thiệu sản phẩm chuẩn 60fps (9:16 Reels/Stories, 4:5 Facebook Feed, 16:9 YouTube) bằng Google Antigravity + giọng đọc tiếng Việt chuyên nghiệp VieNeu-TTS v3 Turbo (48kHz ONNX) + Broadcast Vocal EQ + nhạc nền studio + phụ đề Karaoke nhảy từng từ + kiểm chứng Contact Sheet tự động. Kích hoạt khi người dùng muốn làm video quảng cáo, video tuyển thành viên, video giới thiệu sản phẩm/cộng đồng từ kịch bản hoặc đường dẫn trang web.
---

# Skill: Anti Promo Video Studio (60fps · VieNeu-TTS v3 Turbo · Meta Ads Ready)

Quy trình 6 bước chuẩn điện ảnh giúp **Google Antigravity** tạo ra video quảng cáo / giới thiệu sắc nét, giữ chân người xem trên **Facebook Reels (9:16)**, **News Feed (4:5)** và **YouTube (16:9)** mà không cần mở Premiere/CapCut thủ công.

---

## Kiến trúc & Quy chuẩn Bắt buộc

1. **Giọng đọc tiếng Việt chuyên nghiệp mặc định là `VieNeu-TTS v3 Turbo` (48kHz)**:
   - Không tự ý hạ cấp sang giọng đọc máy `edge-tts` cho bản giao khách.
   - Chạy mượt ngay trên CPU/GPU máy cá nhân thông qua `vieneu==3.8.3` + `onnxruntime` (không bắt buộc PyTorch nặng).
   - Các giọng đọc khuyên dùng:
     - **`Hải Đăng`** *(Nam · miền Bắc · Tự nhiên — khuyên dùng cho quảng cáo cộng đồng / công nghệ / doanh nghiệp)*
     - **`Mai Anh`** *(Nữ · miền Bắc · Tin tức — khuyên dùng cho giới thiệu sản phẩm / review)*
     - **`Thiện Minh`** *(Nam · miền Bắc · Kể chuyện)*
     - **`Thùy Dung`** *(Nữ · miền Nam · Tin tức)*
   - Quy tắc viết câu `speak` cho VieNeu: tách chữ viết tắt tiếng Anh khi cần (ví dụ `"A I"`, `"a i hot chấm v n"`), bỏ dấu `—` kéo dài thay bằng dấu phẩy `,`, kết thúc câu bằng dấu chấm `.`.

2. **Kịch bản nhịp nhanh chuẩn Quảng cáo (35–45 giây, 6–9 cảnh, cắt nhịp mỗi 3–5 giây)**:
   - **Cảnh 1 — Hook 3 giây (`layout: "hook"`)**: Gọi đúng tên đối tượng mục tiêu ngay câu đầu + hình ảnh quen thuộc / đánh thẳng điểm chạm.
   - **Cảnh 2 — Nỗi đau (`layout: "pain"`)**: 2 nỗi đau cụ thể nhất, gọn dưới 10 từ/ý.
   - **Cảnh 3 — Bước ngoặt (`layout: "breakthrough"`)**: Chuyển ánh sáng tối → ấm áp, giới thiệu giải pháp.
   - **Cảnh 4 — Bằng chứng thật (`layout: "metric"`)**: Con số biết nói (số thành viên, số đơn, số đánh giá) + ảnh bối cảnh thật/đời thực.
   - **Cảnh 5 — Tính năng / Giá trị (`layout: "montage"`)**: Cắt nhịp 2 ảnh liên tiếp (`image` + `image_b`), tối đa 4 thẻ chip ngắn.
   - **Cảnh 6 — Cam kết & CTA (`layout: "pillars"` hoặc `"cta"`)**: Xóa rào cản nghi ngại + tên miền rõ ràng + mã QR + nút hành động cụ thể.

3. **Thẩm mỹ Điện ảnh & Safe Zone Meta Ads**:
   - Để tối thiểu **75–80% khung hình ảnh nền thông thoáng** — không che mặt nhân vật bằng các khung hộp tối nặng nề.
   - Dùng bộ font **Google Sans** offline (tròn dấu tiếng Việt, `tabular-nums` cho số đếm).
   - Dùng màu chữ nổi khối sắc nét (`#ffffff`, `#38bdf8`, `#34d399`, `#fbbf24`) kèm `text-shadow` đậm; **tránh** kết hợp `background-clip: text` với `filter: drop-shadow` dễ làm tối chữ trên Chromium.
   - **Safe Zone 9:16**: giữ phụ đề Karaoke cách đáy tối thiểu `240px` để không bị nút CTA & mô tả Reels che khuất.

4. **Âm thanh chuẩn Phát thanh (Broadcast Audio Chain)**:
   - Lọc giọng nói: `highpass 75Hz` + EQ ấm (`+1.8dB @ 190Hz`) + rõ lời (`+2.6dB @ 3.2kHz`) + sáng (`+1.3dB @ 9.5kHz`) + Compressor.
   - Nhạc nền 2 giai đoạn: nhịp nhanh phần mở đầu → chuyển mượt (equal-power crossfade) sang giai điệu truyền cảm hứng, nén nền (sidechain ducking) tự động giảm `~10 dB` khi có tiếng nói.
   - Chuẩn hóa âm lượng **EBU R128 `-14.5 LUFS`** (`Peak <= -1.0 dBTP`) để phát loa điện thoại to, rõ, không bị vỡ.

---

## Quy trình 6 Bước Thực hiện trên Antigravity

### Bước 1: Tạo thư mục dự án mới & viết `project.json`
Sao chép mẫu `examples/clb-ai-demo/` sang thư mục dự án mới (ví dụ `projects/ten-san-pham/`), chỉnh sửa `project.json`:
- Khai báo `brand`, `top_badge`, `voice.preset`, `audio.bgm_intro`, `audio.bgm_main`.
- Khai báo mảng `scenes` gồm 6–9 cảnh (mỗi cảnh chọn `layout`, ảnh nền, `speak` cho VieNeu và `sub` có thẻ màu `{cyan:...}`, `{emerald:...}`, `{amber:...}`, `{red:...}`).

### Bước 2: Chuẩn bị bộ ảnh bối cảnh (`assets/*.jpg`)
- Dùng ảnh thực tế sắc nét của doanh nghiệp/sản phẩm HOẶC sinh bộ ảnh editorial dọc `9:16` liền mạch không chữ/không watermark/không viền mờ bằng công cụ tạo ảnh (`image-generator`).
- Bắt buộc **mở xem trực tiếp từng ảnh** trước khi render để loại ảnh có viền ghép, chữ méo hoặc chi tiết thừa.

### Bước 3: Chạy dây chuyền trọn gói 1 lệnh
```bash
python studio/run_pipeline.py --project projects/ten-san-pham --formats 9x16 4x5
```
Các cờ hữu ích:
- `--voice "Mai Anh"` — đổi giọng đọc VieNeu.
- `--fps 30` — xuất nhanh 30fps để duyệt nháp trước khi xuất bản 60fps chính thức.
- `--workers 4` — số luồng Playwright chạy song song.
- `--skip-voice` — giữ nguyên giọng đọc cũ khi chỉ chỉnh giao diện/ảnh.

### Bước 4: Nghiệm thu thật (Không bao giờ giao khi chưa soi khung hình!)
1. Kiểm tra thông số `ffprobe` & độ to `ebur128` (`-14.5 LUFS ± 0.8 LU`, `Peak <= -1.0 dBFS`).
2. **Nghe trực tiếp** file `work/master_audio.m4a` để bảo đảm VieNeu phát âm chuẩn 100%, không nuốt chữ, nhạc nền không át lời.
3. **Mở xem trực tiếp** ảnh `output/contact_sheet_9x16.jpg` và `output/contact_sheet_4x5.jpg` để kiểm tra: không tràn lề, không dính chữ Karaoke, không che mặt nhân vật, chữ đọc rõ trên nền sáng/tối.

### Bước 5: Tinh chỉnh & Xuất bản cuối
Nếu phát hiện lỗi ở Bước 4, sửa `project.json` hoặc `studio/engine.html` rồi chạy lại với `--skip-voice` (chỉ mất ~1 phút) và kiểm chứng lại Contact Sheet cho tới khi đạt 100%.

### Bước 6: Bàn giao
Gửi người dùng đủ 2 file `output/promo_9x16.mp4` (Reels/Stories) và `output/promo_4x5.mp4` (Facebook Feed) kèm 3 mẫu nội dung bài đăng (Primary Text) để nạp thẳng vào Meta Ads Manager.
