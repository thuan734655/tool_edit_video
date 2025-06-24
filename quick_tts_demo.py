#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import edge_tts
import os

# Demo nhanh cho user test
async def quick_demo():
    """Demo nhanh TTS Tiếng Việt"""
    
    demos = [
        {
            "text": "Xin chào! Tôi là Hoài My, giọng nữ tiếng Việt.",
            "voice": "vi-VN-HoaiMyNeural", 
            "file": "demo_hoi_my.wav",
            "name": "Hoài My (Nữ)"
        },
        {
            "text": "Xin chào! Tôi là Nam Minh, giọng nam tiếng Việt.",
            "voice": "vi-VN-NamMinhNeural",
            "file": "demo_nam_minh.wav", 
            "name": "Nam Minh (Nam)"
        },
        {
            "text": "Phụ thân, con thà chết chứ không gả cho Thất tiểu đệ!",
            "voice": "vi-VN-HoaiMyNeural",
            "file": "demo_drama.wav",
            "name": "Drama (Nữ)"
        },
        {
            "text": "Công nghệ trí tuệ nhân tạo đang phát triển rất nhanh tại Việt Nam.",
            "voice": "vi-VN-NamMinhNeural", 
            "file": "demo_tech.wav",
            "name": "Tech News (Nam)"
        },
        {
            "text": "Ngày xửa ngày xưa, có một cô gái tên Tấm sống với mẹ kế.",
            "voice": "vi-VN-HoaiMyNeural",
            "file": "demo_story.wav",
            "name": "Kể chuyện (Nữ)"
        }
    ]
    
    print("🎤 Tạo Demo TTS Tiếng Việt...")
    print("=" * 50)
    
    success_count = 0
    
    for demo in demos:
        print(f"🎵 Tạo: {demo['name']}...", end=" ")
        
        try:
            communicate = edge_tts.Communicate(demo['text'], demo['voice'])
            await communicate.save(demo['file'])
            
            if os.path.exists(demo['file']):
                size = os.path.getsize(demo['file'])
                print(f"✅ ({size//1024}KB)")
                success_count += 1
            else:
                print("❌")
                
        except Exception as e:
            print(f"❌ {e}")
    
    print("=" * 50)
    print(f"📊 Kết quả: {success_count}/{len(demos)} file tạo thành công")
    
    if success_count > 0:
        print("\n🎧 File audio đã tạo:")
        for demo in demos:
            if os.path.exists(demo['file']):
                print(f"   📁 {demo['file']} - {demo['name']}")
        
        print(f"\n💡 Hãy mở và nghe các file .wav để chọn giọng phù hợp!")
    
    return success_count

if __name__ == "__main__":
    print("🚀 Quick TTS Demo - Giọng nói Tiếng Việt")
    print("⏳ Đang tạo 5 file demo...")
    
    result = asyncio.run(quick_demo())
    
    if result > 0:
        print(f"\n🎉 Demo hoàn thành! Đã tạo {result} file audio.")
        print("🎯 Bây giờ bạn có thể test giọng nói trong ứng dụng!")
    else:
        print("\n❌ Có lỗi xảy ra. Kiểm tra kết nối internet!") 