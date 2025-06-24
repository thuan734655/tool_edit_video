# 🎤 Hướng dẫn sử dụng TTS (Text-to-Speech) 

## 🎉 Chúc mừng! TTS Engine đã được tích hợp hoàn toàn

AI Video Editor hiện đã tích hợp **Microsoft Edge TTS** - một trong những TTS engine tốt nhất hiện tại với chất lượng giọng nói tự nhiên và hỗ trợ 50+ ngôn ngữ.

## ✅ Tính năng TTS đã có

### 1. 🌍 Hỗ trợ 9 ngôn ngữ chính
- 🇻🇳 **Tiếng Việt** (HoaiMy - Nữ, NamMinh - Nam)
- 🇺🇸 **English** (Aria - Nữ, Davis - Nam) 
- 🇨🇳 **中文** (Xiaoxiao - Nữ, Yunxi - Nam)
- 🇯🇵 **日本語** (Nanami - Nữ, Keita - Nam)
- 🇰🇷 **한국어** (SunHi - Nữ, InJoon - Nam)
- 🇹🇭 **ไทย** (Premwadee - Nữ, Niwat - Nam)
- 🇫🇷 **Français** (Denise - Nữ, Henri - Nam)
- 🇪🇸 **Español** (Elvira - Nữ, Alvaro - Nam)
- 🇩🇪 **Deutsch** (Katja - Nữ, Conrad - Nam)

### 2. 🎯 Hai cách tạo lồng tiếng

#### Cách 1: Từ văn bản (Text-to-Speech)
1. Nhập văn bản vào khung "Script cho lồng tiếng"
2. Chọn ngôn ngữ và giọng nói
3. Nhấn "Tạo lồng tiếng Edge TTS"

#### Cách 2: Từ file SRT (SRT-to-Speech) ⭐ **MỚI**
1. Upload file SRT (có thể từ phụ đề tự động hoặc file có sẵn)
2. Chọn ngôn ngữ lồng tiếng (có thể khác với ngôn ngữ phụ đề)
3. Nhấn "Tạo lồng tiếng Edge TTS"
4. Hệ thống sẽ tự động tạo lồng tiếng cho từng đoạn phụ đề

### 3. 🎬 Timeline Editor
- **Drag & Drop**: Kéo thả để thay đổi thời gian phụ đề
- **Resize**: Thay đổi độ dài hiển thị phụ đề
- **Click to Jump**: Click vào phụ đề để nhảy tới thời điểm đó trong video
- **Zoom**: Thu phóng timeline để chỉnh sửa chính xác

## 🚀 Workflow hoàn chỉnh

### Workflow 1: Tạo video từ đầu
```
1. Upload video → 2. Tạo phụ đề AI → 3. Tạo lồng tiếng từ phụ đề → 4. Xuất video hoàn chỉnh
```

### Workflow 2: Sử dụng SRT có sẵn
```
1. Upload video → 2. Upload file SRT → 3. Tạo lồng tiếng từ SRT → 4. Xuất video hoàn chỉnh
```

### Workflow 3: Dịch và lồng tiếng
```
1. Upload video → 2. Tạo phụ đề (ví dụ: Tiếng Anh) → 3. Dịch phụ đề thành Tiếng Việt → 4. Tạo lồng tiếng Tiếng Việt → 5. Xuất video
```

## 🎤 Giọng nói có sẵn

### Tiếng Việt
- **HoaiMy** (Nữ): Giọng ngọt ngào, tự nhiên, phù hợp nội dung giải trí
- **NamMinh** (Nam): Giọng ấm áp, tin cậy, phù hợp thuyết trình

### English
- **Aria** (Nữ): Giọng Mỹ chuẩn, chuyên nghiệp
- **Davis** (Nam): Giọng Mỹ nam tính, thích hợp video doanh nghiệp

### 中文 (Trung Quốc)
- **Xiaoxiao** (Nữ): Giọng Bắc Kinh chuẩn, dễ nghe
- **Yunxi** (Nam): Giọng nam trầm ấm, trang trọng

## ⚡ Hiệu suất TTS

### Tốc độ xử lý:
- **1 phút audio**: ~10-15 giây tạo
- **Không cần GPU**: TTS chạy trên CPU, tiết kiệm VRAM
- **Chất lượng cao**: 22kHz, stereo, chuẩn studio

### Ưu điểm Edge TTS:
- ✅ **Miễn phí hoàn toàn**
- ✅ **Không giới hạn sử dụng**
- ✅ **Chất lượng giọng tự nhiên**
- ✅ **Hỗ trợ nhiều ngôn ngữ**
- ✅ **Không cần internet key**

## 🛠️ Tùy chỉnh nâng cao

### Thay đổi giọng nói
Bạn có thể thêm giọng nói khác bằng cách cập nhật `voice_map` trong `simple_app.py`:

```python
voice_map = {
    'vi': 'vi-VN-HoaiMyNeural',  # Có thể thay bằng vi-VN-NamMinhNeural
    'en': 'en-US-AriaNeural',    # Có thể thay bằng en-US-DavisNeural
    # Thêm giọng khác...
}
```

### Danh sách giọng Edge TTS đầy đủ:
Chạy lệnh này để xem tất cả giọng có sẵn:
```bash
python test_edge_tts.py
```

## 🐛 Xử lý sự cố

### 1. Lỗi "TTS creation error"
- **Nguyên nhân**: Không có kết nối internet
- **Giải pháp**: Kiểm tra kết nối mạng

### 2. Audio không phát được
- **Nguyên nhân**: Lỗi codec hoặc trình duyệt
- **Giải pháp**: Tải file audio về và phát bằng VLC

### 3. Giọng không khớp ngôn ngữ
- **Nguyên nhân**: Chọn sai ngôn ngữ lồng tiếng
- **Giải pháp**: Đảm bảo chọn đúng ngôn ngữ trong dropdown

## 🎯 Mẹo sử dụng hiệu quả

### 1. Chọn giọng phù hợp
- **Video giáo dục**: Giọng nam (tin cậy)
- **Video giải trí**: Giọng nữ (năng động)
- **Video doanh nghiệp**: Giọng trang trọng

### 2. Tối ưu chất lượng phụ đề
- Sử dụng **Large-v3** model cho phụ đề chính xác
- Kiểm tra và sửa phụ đề trước khi tạo lồng tiếng
- Chia câu dài thành câu ngắn để lồng tiếng tự nhiên hơn

### 3. Timeline editing
- Điều chỉnh thời gian phụ đề để khớp với nhịp độ lời nói
- Tăng khoảng cách giữa các câu để tạo breathing room
- Sử dụng zoom để chỉnh sửa chính xác

## 🎊 Kết luận

Với Edge TTS được tích hợp, AI Video Editor giờ đây là một công cụ hoàn chỉnh cho việc:
- ✅ Tạo phụ đề tự động
- ✅ Tạo lồng tiếng chất lượng cao  
- ✅ Chỉnh sửa timeline chuyên nghiệp
- ✅ Xuất video hoàn chỉnh

**Hãy thử ngay và tạo ra những video tuyệt vời! 🎬✨** 