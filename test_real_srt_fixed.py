#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test thực tế: Tạo task → Upload SRT → TTS để kiểm tra app hoạt động đúng
"""

import requests
import json
import time
import os
import io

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

def test_complete_srt_workflow():
    """Test complete workflow: Create task → Upload SRT → Generate TTS"""
    
    print("🧪 TESTING COMPLETE SRT → TTS WORKFLOW")
    print("=" * 60)
    
    # Test server connection
    try:
        response = requests.get("http://localhost:5000/api/gpu_status", timeout=5)
        if response.status_code == 200:
            print("✅ Server is running")
            gpu_info = response.json()
            print(f"🖥️ CUDA available: {gpu_info.get('cuda_available', False)}")
        else:
            print("❌ Server not responding properly")
            return
    except Exception as e:
        print(f"❌ Cannot connect to server: {e}")
        print("🔧 Make sure to run: python simple_app.py")
        return
    
    # Step 1: Create a task by uploading a dummy video file
    print("\n🔄 Step 1: Creating task with dummy video...")
    
    # Create a minimal dummy video file (just for task creation)
    dummy_video_content = b"dummy video content for testing"
    
    try:
        files = {'video': ('test_video.mp4', io.BytesIO(dummy_video_content), 'video/mp4')}
        response = requests.post(
            "http://localhost:5000/api/upload_video",
            files=files,
            timeout=10
        )
        
        if response.status_code == 200:
            upload_result = response.json()
            task_id = upload_result['task_id']
            print(f"✅ Task created successfully!")
            print(f"📋 Task ID: {task_id}")
        else:
            print(f"❌ Task creation failed: {response.status_code}")
            print(f"Response: {response.text}")
            return
    except Exception as e:
        print(f"❌ Task creation error: {e}")
        return
    
    # Step 2: Upload SRT file
    print(f"\n🔄 Step 2: Uploading SRT file to task {task_id}...")
    
    try:
        # Create SRT file in memory
        srt_file_content = test_srt_content.encode('utf-8')
        files = {'srt_file': ('test.srt', io.BytesIO(srt_file_content), 'text/plain')}
        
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
            
            if len(segments) != 6:
                print(f"⚠️ Expected 6 segments, found {len(segments)}")
            else:
                print(f"✅ All 6 segments parsed correctly!")
        else:
            print(f"❌ SRT upload failed: {response.status_code}")
            print(f"Response: {response.text}")
            return
    except Exception as e:
        print(f"❌ SRT upload error: {e}")
        return
    
    # Step 3: Generate TTS from uploaded SRT
    print(f"\n🔄 Step 3: Generating TTS from SRT...")
    
    try:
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
            
            if tts_result.get('total_segments') != 6:
                print(f"⚠️ Expected 6 segments for TTS, found {tts_result.get('total_segments')}")
            else:
                print(f"✅ All 6 segments will be processed for TTS!")
        else:
            print(f"❌ TTS generation failed: {response.status_code}")
            print(f"Response: {response.text}")
            return
    except Exception as e:
        print(f"❌ TTS generation error: {e}")
        return
    
    # Step 4: Monitor TTS progress
    print(f"\n🔄 Step 4: Monitoring TTS progress...")
    
    max_wait = 120  # Wait up to 2 minutes for 6 segments
    start_time = time.time()
    last_progress = -1
    
    try:
        while time.time() - start_time < max_wait:
            response = requests.get(f"http://localhost:5000/api/status/{task_id}", timeout=5)
            
            if response.status_code == 200:
                status = response.json()
                voice_status = status.get('voice_status', 'unknown')
                voice_progress = status.get('voice_progress', 0)
                
                # Only print progress if it changed
                if voice_progress != last_progress:
                    print(f"🔄 TTS Status: {voice_status} - Progress: {voice_progress}%")
                    last_progress = voice_progress
                
                if voice_status == 'completed':
                    print(f"\n🎉 TTS GENERATION COMPLETED!")
                    voice_path = status.get('voice_path')
                    total_segments = status.get('total_segments', 0)
                    
                    print(f"📊 Processed segments: {total_segments}")
                    
                    if voice_path and os.path.exists(voice_path):
                        file_size = os.path.getsize(voice_path)
                        print(f"📁 Voice file created: {voice_path}")
                        print(f"📏 File size: {file_size:,} bytes")
                        
                        if file_size > 1000:  # Should be more than 1KB for 6 segments
                            print(f"✅ SUCCESS: SRT → TTS pipeline working correctly!")
                            print(f"🎯 Key Result: ALL {total_segments} SEGMENTS PROCESSED (not just first one)")
                        else:
                            print(f"⚠️ Voice file seems too small: {file_size} bytes")
                        
                        # Test download
                        try:
                            download_response = requests.get(f"http://localhost:5000/api/download/{task_id}/voice", timeout=10)
                            if download_response.status_code == 200:
                                print(f"✅ Voice download test: OK ({len(download_response.content):,} bytes)")
                            else:
                                print(f"⚠️ Voice download test failed: {download_response.status_code}")
                        except Exception as e:
                            print(f"⚠️ Voice download test error: {e}")
                    else:
                        print(f"❌ Voice file not found: {voice_path}")
                    break
                elif voice_status == 'error':
                    error_msg = status.get('voice_error', 'Unknown error')
                    print(f"\n❌ TTS GENERATION FAILED: {error_msg}")
                    break
                else:
                    time.sleep(3)  # Wait 3 seconds before checking again
            else:
                print(f"⚠️ Status check failed: {response.status_code}")
                time.sleep(3)
        else:
            print(f"\n⏰ TTS generation timeout after {max_wait} seconds")
            
            # Get final status
            try:
                response = requests.get(f"http://localhost:5000/api/status/{task_id}", timeout=5)
                if response.status_code == 200:
                    status = response.json()
                    print(f"Final status: {status.get('voice_status', 'unknown')}")
                    print(f"Final progress: {status.get('voice_progress', 0)}%")
                    if 'voice_error' in status:
                        print(f"Error: {status['voice_error']}")
            except:
                pass
    
    except Exception as e:
        print(f"❌ Progress monitoring error: {e}")
    
    print("\n" + "=" * 60)
    print("🧪 COMPLETE SRT → TTS WORKFLOW TEST FINISHED")
    print(f"📋 Task ID: {task_id} (check outputs folder for files)")

if __name__ == "__main__":
    test_complete_srt_workflow() 