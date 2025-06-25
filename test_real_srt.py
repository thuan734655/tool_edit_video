#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test thực tế: Upload SRT và tạo TTS để kiểm tra app hoạt động đúng
"""

import requests
import json
import time
import os

# SRT test content - Vietnamese drama
test_srt_content = """1
00:00:01,000 --> 00:00:03,459
Phụ thân, con thà chết chứ không gả cho Thất tiểu đệ!

2
00:00:04,139 --> 00:00:05,099
Ninh nhi, đừng hồ đồ.

3
00:00:05,458 --> 00:00:08,000
Mười năm trước, phụ thân Tiểu Đệ đã cứu mạng Hứa gia chúng ta.

4
00:00:08,000 --> 00:00:10,000
Nên mới có lời hứa thành thân năm con mười tám tuổi.

5
00:00:10,000 --> 00:00:12,820
Nếu con hủy kèo, sẽ bị người đời nói là vong ân bội nghĩa.

6
00:00:16,440 --> 00:00:17,518
Hừ, con không quan tâm!"""

def test_srt_upload_and_tts():
    """Test complete workflow: SRT upload → TTS generation"""
    
    print("🧪 TESTING REAL SRT PROCESSING")
    print("=" * 60)
    
    # Test server connection
    try:
        response = requests.get("http://localhost:5000/api/gpu_status", timeout=5)
        if response.status_code == 200:
            print("✅ Server is running")
        else:
            print("❌ Server not responding properly")
            return
    except Exception as e:
        print(f"❌ Cannot connect to server: {e}")
        print("🔧 Make sure to run: python simple_app.py")
        return
    
    # Create a fake task ID (normally from video upload)
    task_id = "test_task_123"
    
    # Step 1: Save SRT to temp file
    srt_file_path = "test_upload.srt"
    with open(srt_file_path, 'w', encoding='utf-8') as f:
        f.write(test_srt_content)
    
    print(f"📄 Created test SRT file: {srt_file_path}")
    
    try:
        # Step 2: Upload SRT via API
        print("\n🔄 Step 1: Uploading SRT file...")
        
        with open(srt_file_path, 'rb') as f:
            files = {'srt_file': ('test.srt', f, 'text/plain')}
            response = requests.post(
                f"http://localhost:5000/api/upload_srt/{task_id}",
                files=files,
                timeout=10
            )
        
        if response.status_code == 200:
            upload_result = response.json()
            print(f"✅ SRT upload successful!")
            print(f"📊 Segments found: {upload_result.get('segments_count', 0)}")
            
            # Print segments details
            segments = upload_result.get('segments', [])
            for segment in segments:
                print(f"  🎬 #{segment['index']}: {segment['start']:.3f}s-{segment['end']:.3f}s - '{segment['text'][:40]}...'")
        else:
            print(f"❌ SRT upload failed: {response.status_code}")
            print(f"Response: {response.text}")
            return
        
        # Step 3: Generate TTS from uploaded SRT
        print("\n🔄 Step 2: Generating TTS from SRT...")
        
        tts_payload = {
            'voice_speed': 1.0,
            'voice_language': 'vi',
            'voice_type': 'female'
        }
        
        response = requests.post(
            f"http://localhost:5000/api/generate_voice_from_srt/{task_id}",
            json=tts_payload,
            timeout=10
        )
        
        if response.status_code == 200:
            tts_result = response.json()
            print(f"✅ TTS generation started!")
            print(f"📄 Source: {tts_result.get('source_type')}")
            print(f"🗣️ Language: {tts_result.get('voice_language')}")
            print(f"🎤 Voice: {tts_result.get('voice_type')}")
            print(f"📊 Total segments: {tts_result.get('total_segments')}")
        else:
            print(f"❌ TTS generation failed: {response.status_code}")
            print(f"Response: {response.text}")
            return
        
        # Step 4: Monitor TTS progress
        print("\n🔄 Step 3: Monitoring TTS progress...")
        
        max_wait = 60  # Wait up to 60 seconds
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            response = requests.get(f"http://localhost:5000/api/status/{task_id}", timeout=5)
            
            if response.status_code == 200:
                status = response.json()
                voice_status = status.get('voice_status', 'unknown')
                voice_progress = status.get('voice_progress', 0)
                
                print(f"🔄 TTS Status: {voice_status} - Progress: {voice_progress}%")
                
                if voice_status == 'completed':
                    print(f"🎉 TTS GENERATION COMPLETED!")
                    voice_path = status.get('voice_path')
                    if voice_path and os.path.exists(voice_path):
                        file_size = os.path.getsize(voice_path)
                        print(f"📁 Voice file created: {voice_path}")
                        print(f"📏 File size: {file_size} bytes")
                        print(f"✅ SUCCESS: SRT → TTS pipeline working correctly!")
                        
                        # Test download
                        download_response = requests.get(f"http://localhost:5000/api/download/{task_id}/voice")
                        if download_response.status_code == 200:
                            print(f"✅ Voice download test: OK")
                        else:
                            print(f"⚠️ Voice download test failed: {download_response.status_code}")
                    else:
                        print(f"❌ Voice file not found: {voice_path}")
                    break
                elif voice_status == 'error':
                    error_msg = status.get('voice_error', 'Unknown error')
                    print(f"❌ TTS GENERATION FAILED: {error_msg}")
                    break
                else:
                    time.sleep(2)  # Wait 2 seconds before checking again
            else:
                print(f"⚠️ Status check failed: {response.status_code}")
                time.sleep(2)
        else:
            print(f"⏰ TTS generation timeout after {max_wait} seconds")
        
    except Exception as e:
        print(f"❌ Test error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Cleanup
        if os.path.exists(srt_file_path):
            os.remove(srt_file_path)
            print(f"\n🧹 Cleaned up test file: {srt_file_path}")
    
    print("\n" + "=" * 60)
    print("🧪 REAL SRT PROCESSING TEST COMPLETE")

if __name__ == "__main__":
    test_srt_upload_and_tts() 