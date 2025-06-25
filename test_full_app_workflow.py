#!/usr/bin/env python3
"""
Test Full App Workflow
Kiểm tra toàn bộ quy trình của app sau khi sửa lỗi
"""

import requests
import time
import os
import json

def test_app_workflow():
    """Test the complete workflow"""
    
    # Check if app is running
    try:
        response = requests.get('http://localhost:5000/api/gpu_status', timeout=5)
        if response.status_code != 200:
            print("❌ App is not running. Please start: python simple_app.py")
            return
        print("✅ App is running")
    except Exception as e:
        print(f"❌ Cannot connect to app: {e}")
        print("💡 Please start the app: python simple_app.py")
        return
    
    # Look for uploaded video
    video_file = None
    if os.path.exists("uploads"):
        for file in os.listdir("uploads"):
            if file.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                video_file = file
                break
    
    if not video_file:
        print("❌ No video file found in uploads/")
        print("💡 Please upload a video through the web interface first")
        return
    
    # Extract task_id from filename (assuming format: taskid_v1.mp4)
    task_id = video_file.split('_')[0]
    print(f"🎯 Using task_id: {task_id}")
    
    # Test 1: Check task status
    print(f"\n🧪 TEST 1: Check task status")
    try:
        response = requests.get(f'http://localhost:5000/api/status/{task_id}')
        if response.status_code == 200:
            status = response.json()
            print(f"✅ Task found: {status.get('status', 'unknown')}")
        else:
            print(f"❌ Task not found: {response.status_code}")
            return
    except Exception as e:
        print(f"❌ Error checking status: {e}")
        return
    
    # Test 2: Upload SRT
    print(f"\n🧪 TEST 2: Upload SRT file")
    srt_path = r"d:\videoMMO\subVn\demo - Copy.srt"
    
    if not os.path.exists(srt_path):
        print(f"❌ SRT file not found: {srt_path}")
        return
    
    try:
        with open(srt_path, 'r', encoding='utf-8') as f:
            srt_content = f.read()
        
        response = requests.post(
            f'http://localhost:5000/api/upload_srt/{task_id}',
            files={'srt_file': ('demo.srt', srt_content, 'text/plain')}
        )
        
        if response.status_code == 200:
            result = response.json()
            segments_count = result.get('segments_count', 0)
            print(f"✅ SRT uploaded successfully: {segments_count} segments")
        else:
            print(f"❌ SRT upload failed: {response.status_code} - {response.text}")
            return
    except Exception as e:
        print(f"❌ Error uploading SRT: {e}")
        return
    
    # Test 3: Generate TTS + Video (combined)
    print(f"\n🧪 TEST 3: Generate voice + video (combined)")
    try:
        payload = {
            'voice_language': 'vi',
            'voice_type': 'female',
            'voice_speed': 1.0,
            'audio_settings': {
                'keep_original_audio': True,
                'original_volume': 30,
                'voice_volume': 100
            }
        }
        
        response = requests.post(
            f'http://localhost:5000/api/create_video_with_voice/{task_id}',
            json=payload
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Combined process started: {result.get('message')}")
            print(f"📊 Processing {result.get('total_segments')} segments")
        else:
            print(f"❌ Combined process failed: {response.status_code} - {response.text}")
            return
    except Exception as e:
        print(f"❌ Error starting combined process: {e}")
        return
    
    # Test 4: Monitor progress
    print(f"\n🧪 TEST 4: Monitor progress")
    max_wait = 300  # 5 minutes max
    start_time = time.time()
    
    while time.time() - start_time < max_wait:
        try:
            response = requests.get(f'http://localhost:5000/api/status/{task_id}')
            if response.status_code == 200:
                status = response.json()
                current_status = status.get('status', 'unknown')
                progress = status.get('progress', 0)
                
                print(f"🔄 Status: {current_status} ({progress}%)")
                
                if current_status == 'final_video_completed':
                    final_video_path = status.get('final_video_path')
                    if final_video_path and os.path.exists(final_video_path):
                        file_size = os.path.getsize(final_video_path)
                        print(f"✅ SUCCESS! Final video created:")
                        print(f"📁 File: {final_video_path}")
                        print(f"📏 Size: {file_size:,} bytes")
                        
                        # Check if video has all streams
                        check_video_streams(final_video_path)
                        return True
                    else:
                        print(f"❌ Final video file not found: {final_video_path}")
                        return False
                
                elif current_status == 'error':
                    error_msg = status.get('error', 'Unknown error')
                    print(f"❌ Process failed: {error_msg}")
                    return False
                
                time.sleep(10)  # Wait 10 seconds
            else:
                print(f"❌ Error checking status: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Error monitoring: {e}")
            return False
    
    print(f"❌ Timeout waiting for completion")
    return False

def check_video_streams(video_path):
    """Check video streams using ffprobe"""
    try:
        import subprocess
        cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_streams', video_path]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            data = json.loads(result.stdout)
            streams = data.get('streams', [])
            
            video_count = sum(1 for s in streams if s.get('codec_type') == 'video')
            audio_count = sum(1 for s in streams if s.get('codec_type') == 'audio')
            subtitle_count = sum(1 for s in streams if s.get('codec_type') == 'subtitle')
            
            print(f"📊 FINAL VIDEO STREAMS:")
            print(f"   📹 Video streams: {video_count}")
            print(f"   🔊 Audio streams: {audio_count}")
            print(f"   📝 Subtitle streams: {subtitle_count}")
            
            if video_count >= 1 and audio_count >= 1:
                print(f"✅ Video has required streams")
                if subtitle_count >= 1:
                    print(f"🎉 PERFECT! Video has subtitles too!")
                else:
                    print(f"⚠️ Video missing subtitles, but audio+video OK")
            else:
                print(f"❌ Video missing required streams")
        else:
            print(f"❌ Could not analyze video streams")
    except Exception as e:
        print(f"❌ Error checking streams: {e}")

if __name__ == "__main__":
    print("🧪 FULL APP WORKFLOW TEST")
    print("=" * 50)
    
    success = test_app_workflow()
    
    if success:
        print(f"\n🎉 ALL TESTS PASSED!")
        print(f"✅ App workflow is working correctly")
    else:
        print(f"\n❌ TESTS FAILED!")
        print(f"🔧 Please check the error messages above") 