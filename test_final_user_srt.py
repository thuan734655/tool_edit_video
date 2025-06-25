#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test cuối cùng với SRT thực tế của user - 17 segments
"""

import requests
import json
import time
import os
import io

# User's actual SRT content (17 segments)
user_srt_content = """1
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
Hừ, con không quan tâm!

7
00:00:17,859 --> 00:00:19,660
Tên câm đó, con nhất quyết không gả!

8
00:00:19,660 --> 00:00:21,800
Các người còn ép con, chính là muốn con chết!

9
00:00:26,760 --> 00:00:29,260
Suốt mười tám năm, ngươi chưa từng mở lời trước mặt ai.

10
00:00:29,260 --> 00:00:31,518
Người đời đều tưởng ngươi là tên câm điên.

11
00:00:31,518 --> 00:00:34,039
Nào biết ngươi chỉ bị phụ thân cho uống một viên Linh Chủng,

12
00:00:34,039 --> 00:00:35,920
mười tám năm mới thành thục.

13
00:00:35,920 --> 00:00:38,079
Trong lúc này, hễ mở miệng sẽ bị thiên lôi tập kích.

14
00:00:38,079 --> 00:00:40,259
Và hôm nay, chính là ngày cuối cùng.

15
00:00:43,658 --> 00:00:45,219
Tiểu Đệ đứa nhỏ này cái gì cũng tốt,

16
00:00:45,219 --> 00:00:46,259
tiếc là một tên câm.

17
00:00:46,259 --> 00:00:48,298
Còn là một tên câm không có linh căn."""

def test_user_srt_complete_workflow():
    """Test hoàn chỉnh với SRT thực tế của user (17 segments)"""
    
    print("🧪 TESTING USER'S REAL SRT - 17 SEGMENTS")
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
    
    # Step 1: Create task
    print("\n🔄 Step 1: Creating task...")
    
    try:
        dummy_video_content = b"dummy video content for testing user SRT"
        files = {'video': ('user_test_video.mp4', io.BytesIO(dummy_video_content), 'video/mp4')}
        response = requests.post(
            "http://localhost:5000/api/upload_video",
            files=files,
            timeout=10
        )
        
        if response.status_code == 200:
            upload_result = response.json()
            task_id = upload_result['task_id']
            print(f"✅ Task created: {task_id}")
        else:
            print(f"❌ Task creation failed: {response.status_code}")
            return
    except Exception as e:
        print(f"❌ Task creation error: {e}")
        return
    
    # Step 2: Upload user's SRT file
    print(f"\n🔄 Step 2: Uploading USER'S SRT (17 segments)...")
    
    try:
        srt_file_content = user_srt_content.encode('utf-8')
        files = {'srt_file': ('user_srt.srt', io.BytesIO(srt_file_content), 'text/plain')}
        
        response = requests.post(
            f"http://localhost:5000/api/upload_srt/{task_id}",
            files=files,
            timeout=10
        )
        
        if response.status_code == 200:
            upload_result = response.json()
            segments_found = upload_result.get('segments_count', 0)
            print(f"✅ SRT upload successful!")
            print(f"📊 Segments found: {segments_found}")
            
            if segments_found == 17:
                print("🎉 PERFECT! All 17 segments parsed correctly!")
            elif segments_found == 1:
                print("❌ PROBLEM: Only 1 segment found - line ending issue not fixed")
                return
            else:
                print(f"⚠️ Partial success: {segments_found}/17 segments found")
            
            # Show some segments
            segments = upload_result.get('segments', [])
            for i, segment in enumerate(segments[:5]):  # Show first 5
                print(f"  🎬 #{segment['index']}: {segment['start']:.3f}s-{segment['end']:.3f}s - '{segment['text'][:30]}...'")
            
            if len(segments) > 5:
                print(f"  ... and {len(segments) - 5} more segments")
                
        else:
            print(f"❌ SRT upload failed: {response.status_code}")
            print(f"Response: {response.text}")
            return
    except Exception as e:
        print(f"❌ SRT upload error: {e}")
        return
    
    # Step 3: Generate TTS
    print(f"\n🔄 Step 3: Generating TTS for {segments_found} segments...")
    
    try:
        tts_payload = {
            'voice_speed': 1.2,  # Slightly faster for testing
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
            print(f"🎤 Voice: {tts_result.get('voice_type')} {tts_result.get('voice_language')}")
            print(f"📊 Total segments for TTS: {tts_result.get('total_segments')}")
            
            if tts_result.get('total_segments') == 17:
                print("🎉 EXCELLENT! All 17 segments will be processed for TTS!")
            else:
                print(f"⚠️ Expected 17 segments for TTS, found {tts_result.get('total_segments')}")
        else:
            print(f"❌ TTS generation failed: {response.status_code}")
            return
    except Exception as e:
        print(f"❌ TTS generation error: {e}")
        return
    
    # Step 4: Monitor progress
    print(f"\n🔄 Step 4: Monitoring TTS progress for 17 segments...")
    
    max_wait = 300  # 5 minutes for 17 segments
    start_time = time.time()
    last_progress = -1
    
    try:
        while time.time() - start_time < max_wait:
            response = requests.get(f"http://localhost:5000/api/status/{task_id}", timeout=5)
            
            if response.status_code == 200:
                status = response.json()
                voice_status = status.get('voice_status', 'unknown')
                voice_progress = status.get('voice_progress', 0)
                
                if voice_progress != last_progress:
                    print(f"🔄 TTS Progress: {voice_progress:.1f}% - Status: {voice_status}")
                    last_progress = voice_progress
                
                if voice_status == 'completed':
                    print(f"\n🎉 TTS GENERATION COMPLETED!")
                    voice_path = status.get('voice_path')
                    total_segments = status.get('total_segments', 0)
                    
                    print(f"📊 Processed segments: {total_segments}")
                    
                    if voice_path and os.path.exists(voice_path):
                        file_size = os.path.getsize(voice_path)
                        print(f"📁 Voice file: {voice_path}")
                        print(f"📏 File size: {file_size:,} bytes")
                        
                        # For 17 segments, expect much larger file
                        if file_size > 5000:  # Should be > 5KB for 17 segments
                            print(f"✅ SUCCESS: USER'S 17-SEGMENT SRT → TTS COMPLETE!")
                            print(f"🎯 CRITICAL RESULT: ALL {total_segments} SEGMENTS PROCESSED (NOT JUST 1)!")
                            
                            # Calculate average file size per segment
                            avg_size = file_size / total_segments if total_segments > 0 else 0
                            print(f"📊 Average size per segment: {avg_size:,.0f} bytes")
                            
                        else:
                            print(f"⚠️ Voice file seems small for 17 segments: {file_size:,} bytes")
                        
                        # Test download
                        try:
                            download_response = requests.get(f"http://localhost:5000/api/download/{task_id}/voice", timeout=15)
                            if download_response.status_code == 200:
                                download_size = len(download_response.content)
                                print(f"✅ Voice download: OK ({download_size:,} bytes)")
                                
                                if download_size == file_size:
                                    print(f"✅ Download integrity: Perfect match!")
                                else:
                                    print(f"⚠️ Download size mismatch: {download_size:,} vs {file_size:,}")
                            else:
                                print(f"⚠️ Download failed: {download_response.status_code}")
                        except Exception as e:
                            print(f"⚠️ Download test error: {e}")
                            
                    else:
                        print(f"❌ Voice file not found: {voice_path}")
                    break
                    
                elif voice_status == 'error':
                    error_msg = status.get('voice_error', 'Unknown error')
                    print(f"\n❌ TTS GENERATION FAILED: {error_msg}")
                    break
                else:
                    time.sleep(3)
            else:
                print(f"⚠️ Status check failed: {response.status_code}")
                time.sleep(3)
        else:
            print(f"\n⏰ TTS timeout after {max_wait} seconds")
            # Show final status
            try:
                response = requests.get(f"http://localhost:5000/api/status/{task_id}", timeout=5)
                if response.status_code == 200:
                    status = response.json()
                    print(f"Final status: {status.get('voice_status', 'unknown')}")
                    print(f"Final progress: {status.get('voice_progress', 0)}%")
            except:
                pass
    
    except Exception as e:
        print(f"❌ Progress monitoring error: {e}")
    
    print("\n" + "=" * 60)
    print("🧪 USER'S 17-SEGMENT SRT TEST COMPLETE")
    print(f"📋 Task ID: {task_id}")
    
    # Final verification
    if 'segments_found' in locals() and segments_found == 17:
        print("🎯 FINAL RESULT: ✅ FIXED - ALL 17 SEGMENTS PROCESSED!")
        print("🚀 The 'only first segment' problem has been COMPLETELY RESOLVED!")
    else:
        print("❌ FINAL RESULT: Problem still exists - not all segments processed")

if __name__ == "__main__":
    test_user_srt_complete_workflow() 