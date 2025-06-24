#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import edge_tts
import os
from datetime import datetime

# Giọng nói Tiếng Việt có sẵn
VIETNAMESE_VOICES = {
    'vi-VN-HoaiMyNeural': {
        'name': 'Hoài My',
        'gender': 'Nữ',
        'description': 'Giọng nữ miền Nam, ngọt ngào, tự nhiên, phù hợp video giải trí'
    },
    'vi-VN-NamMinhNeural': {
        'name': 'Nam Minh', 
        'gender': 'Nam',
        'description': 'Giọng nam miền Bắc, ấm áp, tin cậy, phù hợp thuyết trình'
    }
}

# Các văn bản mẫu để test với nhiều tình huống khác nhau
DEMO_TEXTS = {
    "greeting": {
        "text": "Xin chào mọi người! Tôi là giọng nói Tiếng Việt từ Microsoft Edge TTS. Rất vui được gặp các bạn.",
        "type": "Chào hỏi"
    },
    "news": {
        "text": "Tin tức công nghệ hôm nay: Trí tuệ nhân tạo đang thay đổi cách chúng ta làm việc và sống. Công nghệ AI giúp tự động hóa nhiều quy trình phức tạp.",
        "type": "Tin tức"
    },
    "story": {
        "text": "Ngày xửa ngày xưa, ở một ngôi làng nhỏ bên sông, có một cô gái tên Tấm. Cô sống cùng mẹ kế và em gái cùng cha khác mẹ. Mỗi ngày, Tấm phải làm rất nhiều việc nhà.",
        "type": "Truyện kể"
    },
    "technical": {
        "text": "Ứng dụng này sử dụng công nghệ Microsoft Edge Text-to-Speech để tạo ra giọng nói tự nhiên. Hệ thống được tối ưu hóa cho tiếng Việt với chất lượng cao.",
        "type": "Kỹ thuật"
    },
    "emotion_happy": {
        "text": "Tôi rất hạnh phúc và phấn khích! Hôm nay là một ngày tuyệt vời. Cảm ơn mọi người đã lắng nghe!",
        "type": "Cảm xúc vui"
    },
    "emotion_calm": {
        "text": "Hãy thở sâu và thư giãn. Mọi thứ sẽ ổn thôi. Chúng ta cùng nhau vượt qua những khó khăn này.",
        "type": "Cảm xúc bình tĩnh"
    },
    "education": {
        "text": "Bài học hôm nay chúng ta sẽ học về lịch sử Việt Nam. Việt Nam có một nền văn hóa lâu đời và truyền thống anh hùng.",
        "type": "Giáo dục"
    },
    "business": {
        "text": "Kính chào quý khách hàng. Chúng tôi xin giới thiệu sản phẩm mới với nhiều tính năng ưu việt và chất lượng cao.",
        "type": "Doanh nghiệp"
    },
    "poetry": {
        "text": "Trăng kia trăng khuya, sao kia sao sáng. Ánh trăng sao đẹp như tranh, thơ mộng và lãng mạn.",
        "type": "Thơ ca"
    },
    "conversation": {
        "text": "A: Chào bạn, hôm nay thế nào? B: Tôi khỏe, cảm ơn bạn. Còn bạn thì sao? A: Tôi cũng rất tốt. Cảm ơn bạn đã quan tâm.",
        "type": "Hội thoại"
    }
}

# Các tốc độ đọc khác nhau
SPEECH_RATES = {
    "slow": {"rate": "-20%", "desc": "Chậm (dễ nghe)"},
    "normal": {"rate": "+0%", "desc": "Bình thường"},
    "fast": {"rate": "+20%", "desc": "Nhanh (năng động)"}
}

async def create_voice_sample(voice_id, text, output_path, rate="+0%"):
    """Tạo file audio với tốc độ đọc tùy chỉnh"""
    try:
        # SSML để điều chỉnh tốc độ
        ssml_text = f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="vi-VN"><prosody rate="{rate}">{text}</prosody></speak>'
        
        communicate = edge_tts.Communicate(ssml_text, voice_id)
        await communicate.save(output_path)
        return True
    except Exception as e:
        print(f"❌ Lỗi tạo giọng: {e}")
        return False

async def create_comprehensive_demo():
    """Tạo demo toàn diện cho tất cả giọng nói Tiếng Việt"""
    
    print("🎤 Tạo Demo Toàn Diện - Giọng Nói Tiếng Việt")
    print("=" * 60)
    
    # Tạo thư mục demo
    demo_dir = "vietnamese_tts_comprehensive_demo"
    os.makedirs(demo_dir, exist_ok=True)
    
    # Tạo file README
    readme_content = f"""# 🎤 Demo Giọng Nói Tiếng Việt - Microsoft Edge TTS

## Thông tin
- **Thời gian tạo**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **Số giọng nói**: {len(VIETNAMESE_VOICES)}
- **Số loại văn bản**: {len(DEMO_TEXTS)}
- **Số tốc độ đọc**: {len(SPEECH_RATES)}

## 🔊 Danh sách giọng nói có sẵn

"""
    
    for voice_id, info in VIETNAMESE_VOICES.items():
        readme_content += f"### {info['name']} ({info['gender']})\n"
        readme_content += f"- **Mã giọng**: `{voice_id}`\n"
        readme_content += f"- **Mô tả**: {info['description']}\n\n"
    
    readme_content += "## 📁 Cấu trúc thư mục\n\n"
    readme_content += "```\n"
    readme_content += "vietnamese_tts_comprehensive_demo/\n"
    readme_content += "├── README.md\n"
    
    total_files = 0
    
    # Tạo demo cho từng giọng nói
    for voice_id, voice_info in VIETNAMESE_VOICES.items():
        voice_name = voice_info['name'].replace(' ', '_')
        voice_dir = os.path.join(demo_dir, f"{voice_name}_{voice_info['gender']}")
        os.makedirs(voice_dir, exist_ok=True)
        
        print(f"\n🎵 Tạo demo cho giọng: {voice_info['name']} ({voice_info['gender']})")
        readme_content += f"├── {voice_name}_{voice_info['gender']}/\n"
        
        # Tạo demo với tốc độ bình thường cho tất cả loại văn bản
        for text_id, text_info in DEMO_TEXTS.items():
            output_file = os.path.join(voice_dir, f"{text_id}.wav")
            print(f"   📝 {text_info['type']}: {text_id}.wav", end=" ")
            
            success = await create_voice_sample(
                voice_id, 
                text_info['text'], 
                output_file
            )
            
            if success:
                print("✅")
                total_files += 1
                readme_content += f"│   ├── {text_id}.wav ({text_info['type']})\n"
            else:
                print("❌")
        
        # Tạo demo với các tốc độ khác nhau (chỉ với văn bản greeting)
        speed_dir = os.path.join(voice_dir, "speed_variations")
        os.makedirs(speed_dir, exist_ok=True)
        readme_content += f"│   └── speed_variations/\n"
        
        for speed_id, speed_info in SPEECH_RATES.items():
            output_file = os.path.join(speed_dir, f"greeting_{speed_id}.wav")
            print(f"   🏃 Tốc độ {speed_info['desc']}: greeting_{speed_id}.wav", end=" ")
            
            success = await create_voice_sample(
                voice_id,
                DEMO_TEXTS['greeting']['text'],
                output_file,
                speed_info['rate']
            )
            
            if success:
                print("✅")
                total_files += 1
                readme_content += f"│       ├── greeting_{speed_id}.wav ({speed_info['desc']})\n"
            else:
                print("❌")
    
    readme_content += "```\n\n"
    readme_content += f"**Tổng cộng**: {total_files} file audio\n\n"
    
    # Thêm hướng dẫn sử dụng
    readme_content += """## 🎯 Hướng dẫn sử dụng

### 1. Nghe thử các mẫu
- Mở thư mục tương ứng với giọng nói bạn muốn test
- Phát các file .wav để nghe thử
- So sánh chất lượng giữa các giọng nam/nữ

### 2. Test các loại nội dung
- **greeting**: Lời chào thân thiện
- **news**: Đọc tin tức
- **story**: Kể chuyện
- **technical**: Nội dung kỹ thuật  
- **emotion_happy**: Cảm xúc vui vẻ
- **emotion_calm**: Cảm xúc bình tĩnh
- **education**: Giảng dạy
- **business**: Doanh nghiệp
- **poetry**: Thơ ca
- **conversation**: Hội thoại

### 3. Test tốc độ đọc
Trong thư mục `speed_variations/`:
- **greeting_slow.wav**: Đọc chậm (-20%)
- **greeting_normal.wav**: Đọc bình thường (0%)
- **greeting_fast.wav**: Đọc nhanh (+20%)

## 💡 Khuyến nghị

### Giọng Hoài My (Nữ):
- ✅ **Phù hợp**: Video giải trí, quảng cáo, truyện kể
- ✅ **Ưu điểm**: Ngọt ngào, dễ thương, thu hút
- ✅ **Sử dụng tốt nhất**: Nội dung nhẹ nhàng, thân thiện

### Giọng Nam Minh (Nam):
- ✅ **Phù hợp**: Thuyết trình, tin tức, giáo dục
- ✅ **Ưu điểm**: Uy tín, tin cậy, chuyên nghiệp  
- ✅ **Sử dụng tốt nhất**: Nội dung nghiêm túc, chính thức

## 🔧 Code mẫu để sử dụng

```python
import asyncio
import edge_tts

async def create_vietnamese_tts(text, voice="vi-VN-HoaiMyNeural", speed="+0%"):
    # SSML với tốc độ tùy chỉnh
    ssml = f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="vi-VN"><prosody rate="{speed}">{text}</prosody></speak>'
    
    communicate = edge_tts.Communicate(ssml, voice)
    await communicate.save("output.wav")

# Sử dụng
asyncio.run(create_vietnamese_tts("Xin chào!", "vi-VN-HoaiMyNeural", "+10%"))
```

## 🎉 Kết luận

Microsoft Edge TTS cung cấp 2 giọng nói Tiếng Việt chất lượng cao hoàn toàn **MIỄN PHÍ**:

1. **vi-VN-HoaiMyNeural** - Giọng nữ tự nhiên
2. **vi-VN-NamMinhNeural** - Giọng nam chuyên nghiệp

Cả hai giọng đều:
- ✅ Chất lượng studio (22kHz)
- ✅ Hỗ trợ SSML (tốc độ, cảm xúc)
- ✅ Không giới hạn sử dụng
- ✅ Không cần API key
- ✅ Hoạt động offline sau khi tải"""
    
    # Lưu README
    readme_path = os.path.join(demo_dir, "README.md")
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write(readme_content)
    
    print(f"\n🎉 Demo hoàn thành!")
    print(f"📁 Thư mục: {demo_dir}")
    print(f"📄 Hướng dẫn: {readme_path}")
    print(f"🎵 Tổng cộng: {total_files} file audio")
    print(f"\n💡 Mở thư mục và nghe thử các file .wav để chọn giọng phù hợp!")

async def quick_comparison():
    """Tạo so sánh nhanh 2 giọng với cùng 1 câu"""
    
    print("\n🆚 Tạo so sánh nhanh 2 giọng...")
    
    comparison_text = "Xin chào! Tôi là giọng nói Tiếng Việt. Chất lượng âm thanh rất tự nhiên và dễ nghe. Bạn thích giọng nào hơn?"
    
    for voice_id, voice_info in VIETNAMESE_VOICES.items():
        filename = f"comparison_{voice_info['name'].replace(' ', '_')}_{voice_info['gender']}.wav"
        print(f"🎤 Tạo: {filename}", end=" ")
        
        success = await create_voice_sample(voice_id, comparison_text, filename)
        print("✅" if success else "❌")

if __name__ == "__main__":
    print("🚀 Khởi động Demo Toàn Diện Giọng Nói Tiếng Việt...")
    print("⏳ Quá trình này sẽ mất khoảng 2-3 phút...\n")
    
    # Chạy demo đầy đủ
    asyncio.run(create_comprehensive_demo())
    
    # Tạo so sánh nhanh
    asyncio.run(quick_comparison())
    
    print("\n🎊 Hoàn thành! Hãy mở các file .wav để nghe thử các giọng nói!") 