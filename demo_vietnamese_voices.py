#!/usr/bin/env python3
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
        print(f"\n🔊 Testing {description}")
        output_file = f"demo_{voice_code.split('-')[-1].replace('Neural', '')}.wav"
        
        await demo_vietnamese_voice(
            voice_name=voice_code,
            text="Xin chào! Tôi là giọng nói tiếng Việt từ Microsoft Edge TTS. Chất lượng âm thanh rất tự nhiên và dễ nghe.",
            output_file=output_file
        )

if __name__ == "__main__":
    asyncio.run(quick_demo())
