#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import edge_tts
import os
import time

async def test_simple_tts():
    """Test TTS đơn giản để kiểm tra hoạt động"""
    print("🎤 Test TTS cơ bản...")
    
    text = "Xin chào! Đây là test lồng tiếng Tiếng Việt sau khi fix."
    output_file = "test_fix.wav"
    
    try:
        communicate = edge_tts.Communicate(text, 'vi-VN-HoaiMyNeural')
        await communicate.save(output_file)
        
        if os.path.exists(output_file):
            size = os.path.getsize(output_file)
            print(f"✅ TTS test thành công: {output_file} ({size} bytes)")
            return True
        else:
            print("❌ File không được tạo")
            return False
            
    except Exception as e:
        print(f"❌ Lỗi TTS: {e}")
        return False

def test_sync_tts():
    """Test TTS đồng bộ như trong ứng dụng"""
    print("\n🔄 Test TTS đồng bộ...")
    
    try:
        start_time = time.time()
        success = asyncio.run(test_simple_tts())
        end_time = time.time()
        
        print(f"⏱️ Thời gian: {end_time - start_time:.2f}s")
        return success
        
    except Exception as e:
        print(f"❌ Lỗi sync: {e}")
        return False

def test_multiple_segments():
    """Test nhiều segments giống như trong ứng dụng"""
    print("\n🎯 Test nhiều segments...")
    
    segments = [
        "Câu số một trong bài test.",
        "Câu số hai để kiểm tra.",
        "Câu số ba cuối cùng."
    ]
    
    success_count = 0
    start_time = time.time()
    
    for i, text in enumerate(segments, 1):
        output_file = f"test_segment_{i}.wav"
        
        try:
            async def create_segment():
                communicate = edge_tts.Communicate(text, 'vi-VN-HoaiMyNeural')
                await communicate.save(output_file)
            
            asyncio.run(create_segment())
            
            if os.path.exists(output_file):
                print(f"✅ Segment {i}: thành công")
                success_count += 1
            else:
                print(f"❌ Segment {i}: thất bại")
                
        except Exception as e:
            print(f"❌ Segment {i}: lỗi {e}")
    
    end_time = time.time()
    print(f"📊 Kết quả: {success_count}/{len(segments)} thành công trong {end_time - start_time:.2f}s")
    
    return success_count == len(segments)

def cleanup():
    """Dọn dẹp file test"""
    files = ["test_fix.wav", "test_segment_1.wav", "test_segment_2.wav", "test_segment_3.wav"]
    for file in files:
        try:
            if os.path.exists(file):
                os.remove(file)
        except:
            pass

if __name__ == "__main__":
    print("🚀 Bắt đầu test TTS sau khi fix...")
    print("=" * 50)
    
    # Cleanup
    cleanup()
    
    # Run tests
    test1 = test_sync_tts()
    test2 = test_multiple_segments()
    
    print("\n" + "=" * 50)
    print("📊 KẾT QUẢ TEST:")
    print(f"🔧 TTS cơ bản: {'✅ PASS' if test1 else '❌ FAIL'}")
    print(f"🎯 Nhiều segments: {'✅ PASS' if test2 else '❌ FAIL'}")
    
    if test1 and test2:
        print("\n🎉 TẤT CẢ TEST THÀNH CÔNG! TTS đã hoạt động bình thường.")
    else:
        print("\n⚠️ CÓ LỖI CẦN FIX THÊM!")
    
    # Cleanup
    cleanup()
    print("\n🧹 Đã dọn dẹp file test.") 