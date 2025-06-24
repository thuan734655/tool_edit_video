# 🎤 Báo cáo Giọng nói Tiếng Việt - Edge TTS

**Thời gian tạo**: 2025-06-23 20:37:38
**Tổng số giọng**: 2

## 📋 Danh sách giọng nói

### 1. vi-VN-HoaiMyNeural

- **Tên hiển thị**: Microsoft HoaiMy Online (Natural) - Vietnamese (Vietnam)
- **Giới tính**: Female
- **Vùng miền**: vi-VN
- **Trạng thái**: GA
- **Kết quả test**:
  - ✅ greeting (35.4KB)
  - ✅ news (30.0KB)
  - ✅ story (34.9KB)
  - ✅ technical (32.8KB)
  - ✅ emotion (29.1KB)
- **Thư mục mẫu**: `vietnamese_voice_samples\01_vi-VN-HoaiMyNeural`

### 2. vi-VN-NamMinhNeural

- **Tên hiển thị**: Microsoft NamMinh Online (Natural) - Vietnamese (Vietnam)
- **Giới tính**: Male
- **Vùng miền**: vi-VN
- **Trạng thái**: GA
- **Kết quả test**:
  - ✅ greeting (36.1KB)
  - ✅ news (30.1KB)
  - ✅ story (34.5KB)
  - ✅ technical (33.9KB)
  - ✅ emotion (28.0KB)
- **Thư mục mẫu**: `vietnamese_voice_samples\02_vi-VN-NamMinhNeural`

## 📊 Tổng kết

- **Tổng số giọng**: 2
- **Thành công**: 2
- **Thất bại**: 0
- **Tỷ lệ thành công**: 100.0%

## 💡 Khuyến nghị sử dụng

### Giọng nữ phù hợp:
- **vi-VN-HoaiMyNeural**: Microsoft HoaiMy Online (Natural) - Vietnamese (Vietnam)

### Giọng nam phù hợp:
- **vi-VN-NamMinhNeural**: Microsoft NamMinh Online (Natural) - Vietnamese (Vietnam)

### Cách sử dụng trong code:
```python
import edge_tts
import asyncio

async def create_vietnamese_audio(text, voice_name, output_path):
    communicate = edge_tts.Communicate(text, voice_name)
    await communicate.save(output_path)

# Ví dụ sử dụng:
# asyncio.run(create_vietnamese_audio('Xin chào', 'vi-VN-HoaiMyNeural', 'test.wav'))
```
