#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import edge_tts
import os
import time
from datetime import datetime

# Text mẫu để test các giọng nói
SAMPLE_TEXTS = {
    "greeting": "Xin chào! Tôi là trợ lý AI. Rất vui được gặp bạn.",
    "news": "Tin tức hôm nay: Công nghệ trí tuệ nhân tạo đang phát triển mạnh mẽ tại Việt Nam.",
    "story": "Ngày xửa ngày xưa, có một cô gái tên Tấm sống với mẹ kế và em gái cùng cha khác mẹ.",
    "technical": "Ứng dụng này sử dụng công nghệ Microsoft Edge Text-to-Speech để tạo ra giọng nói tự nhiên.",
    "emotion": "Tôi rất hạnh phúc và biết ơn vì được giúp đỡ mọi người trong công việc hàng ngày."
}

async def get_vietnamese_voices():
    """Lấy danh sách tất cả giọng nói Tiếng Việt"""
    print("🔍 Đang tìm kiếm tất cả giọng nói Tiếng Việt...")
    
    voices = await edge_tts.list_voices()
    vietnamese_voices = []
    
    for voice in voices:
        if voice['Locale'].startswith('vi-'):
            vietnamese_voices.append({
                'name': voice['ShortName'],
                'display_name': voice['FriendlyName'],
                'gender': voice['Gender'],
                'locale': voice['Locale'],
                'status': voice.get('Status', 'Available')
            })
    
    return vietnamese_voices

async def generate_voice_sample(voice_name, text, output_path):
    """Tạo file audio mẫu cho một giọng nói"""
    try:
        communicate = edge_tts.Communicate(text, voice_name)
        await communicate.save(output_path)
        return True
    except Exception as e:
        print(f"❌ Lỗi tạo giọng {voice_name}: {e}")
        return False

async def test_all_vietnamese_voices():
    """Test tất cả giọng nói Tiếng Việt"""
    
    # Tạo thư mục output
    output_dir = "vietnamese_voice_samples"
    os.makedirs(output_dir, exist_ok=True)
    
    # Lấy danh sách giọng
    voices = await get_vietnamese_voices()
    
    if not voices:
        print("❌ Không tìm thấy giọng nói Tiếng Việt nào!")
        return
    
    print(f"\n🎤 Tìm thấy {len(voices)} giọng nói Tiếng Việt:")
    print("=" * 80)
    
    # Tạo file báo cáo
    report_file = os.path.join(output_dir, "vietnamese_voices_report.md")
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("# 🎤 Báo cáo Giọng nói Tiếng Việt - Edge TTS\n\n")
        f.write(f"**Thời gian tạo**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**Tổng số giọng**: {len(voices)}\n\n")
        f.write("## 📋 Danh sách giọng nói\n\n")
        
        success_count = 0
        
        for i, voice in enumerate(voices, 1):
            voice_name = voice['name']
            display_name = voice['display_name']
            gender = voice['gender']
            locale = voice['locale']
            
            print(f"\n[{i}/{len(voices)}] Testing: {voice_name}")
            print(f"   📝 Tên hiển thị: {display_name}")
            print(f"   👤 Giới tính: {gender}")
            print(f"   🌏 Vùng miền: {locale}")
            
            # Ghi thông tin vào báo cáo
            f.write(f"### {i}. {voice_name}\n\n")
            f.write(f"- **Tên hiển thị**: {display_name}\n")
            f.write(f"- **Giới tính**: {gender}\n")
            f.write(f"- **Vùng miền**: {locale}\n")
            f.write(f"- **Trạng thái**: {voice.get('status', 'Available')}\n")
            
            # Test với từng loại văn bản
            voice_folder = os.path.join(output_dir, f"{i:02d}_{voice_name}")
            os.makedirs(voice_folder, exist_ok=True)
            
            test_results = []
            
            for text_type, text_content in SAMPLE_TEXTS.items():
                output_file = os.path.join(voice_folder, f"{text_type}.wav")
                
                print(f"   🎵 Tạo mẫu '{text_type}'...", end=" ")
                
                success = await generate_voice_sample(voice_name, text_content, output_file)
                
                if success:
                    file_size = os.path.getsize(output_file) if os.path.exists(output_file) else 0
                    test_results.append(f"✅ {text_type} ({file_size/1024:.1f}KB)")
                    print("✅")
                else:
                    test_results.append(f"❌ {text_type}")
                    print("❌")
                
                # Delay nhỏ để tránh rate limit
                await asyncio.sleep(0.1)
            
            # Ghi kết quả test
            f.write("- **Kết quả test**:\n")
            for result in test_results:
                f.write(f"  - {result}\n")
            f.write(f"- **Thư mục mẫu**: `{voice_folder}`\n\n")
            
            if all("✅" in result for result in test_results):
                success_count += 1
                print(f"   🎉 Thành công!")
            else:
                print(f"   ⚠️  Một số lỗi xảy ra")
            
            print("-" * 60)
        
        # Tổng kết
        f.write("## 📊 Tổng kết\n\n")
        f.write(f"- **Tổng số giọng**: {len(voices)}\n")
        f.write(f"- **Thành công**: {success_count}\n")
        f.write(f"- **Thất bại**: {len(voices) - success_count}\n")
        f.write(f"- **Tỷ lệ thành công**: {success_count/len(voices)*100:.1f}%\n\n")
        
        # Khuyến nghị
        f.write("## 💡 Khuyến nghị sử dụng\n\n")
        f.write("### Giọng nữ phù hợp:\n")
        female_voices = [v for v in voices if v['gender'].lower() == 'female']
        for voice in female_voices:
            f.write(f"- **{voice['name']}**: {voice['display_name']}\n")
        
        f.write("\n### Giọng nam phù hợp:\n")
        male_voices = [v for v in voices if v['gender'].lower() == 'male']
        for voice in male_voices:
            f.write(f"- **{voice['name']}**: {voice['display_name']}\n")
        
        f.write("\n### Cách sử dụng trong code:\n")
        f.write("```python\n")
        f.write("import edge_tts\n")
        f.write("import asyncio\n\n")
        f.write("async def create_vietnamese_audio(text, voice_name, output_path):\n")
        f.write("    communicate = edge_tts.Communicate(text, voice_name)\n")
        f.write("    await communicate.save(output_path)\n\n")
        f.write("# Ví dụ sử dụng:\n")
        if voices:
            f.write(f"# asyncio.run(create_vietnamese_audio('Xin chào', '{voices[0]['name']}', 'test.wav'))\n")
        f.write("```\n")
    
    print(f"\n🎉 Hoàn thành! Kết quả được lưu tại: {output_dir}")
    print(f"📄 Báo cáo chi tiết: {report_file}")
    
    return voices

def create_demo_script():
    """Tạo script demo để test giọng nói"""
    demo_script = """#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import edge_tts
import os

async def demo_vietnamese_voice(voice_name, text="Xin chào! Đây là demo giọng nói Tiếng Việt.", output_file="demo.wav"):
    '''Demo nhanh một giọng nói Tiếng Việt'''
    try:
        communicate = edge_tts.Communicate(text, voice_name)
        await communicate.save(output_file)
        print(f"✅ Tạo thành công: {output_file}")
        return True
    except Exception as e:
        print(f"❌ Lỗi: {e}")
        return False

# Các giọng nói phổ biến
POPULAR_VOICES = {
    'vi-VN-HoaiMyNeural': 'Hoài My (Nữ - Miền Nam)',
    'vi-VN-NamMinhNeural': 'Nam Minh (Nam - Miền Bắc)'
}

async def quick_demo():
    print("🎤 Demo nhanh các giọng Tiếng Việt phổ biến:")
    
    for voice_code, description in POPULAR_VOICES.items():
        print(f"\\n🔊 Testing {description}")
        output_file = f"demo_{voice_code.split('-')[-1].replace('Neural', '')}.wav"
        
        await demo_vietnamese_voice(
            voice_name=voice_code,
            text="Xin chào! Tôi là giọng nói tiếng Việt từ Microsoft Edge TTS. Chất lượng âm thanh rất tự nhiên và dễ nghe.",
            output_file=output_file
        )

if __name__ == "__main__":
    asyncio.run(quick_demo())
"""
    
    with open("demo_vietnamese_voices.py", 'w', encoding='utf-8') as f:
        f.write(demo_script)
    
    print("📝 Đã tạo script demo: demo_vietnamese_voices.py")

if __name__ == "__main__":
    print("🚀 Bắt đầu khám phá giọng nói Tiếng Việt...")
    print("⏳ Quá trình này có thể mất vài phút...")
    
    # Tạo script demo
    create_demo_script()
    
    # Chạy test đầy đủ
    asyncio.run(test_all_vietnamese_voices()) 