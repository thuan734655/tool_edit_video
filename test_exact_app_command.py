#!/usr/bin/env python3
"""
Test Exact App Command Structure
Mô phỏng chính xác command mà app sẽ tạo ra
"""

import os
import subprocess

def test_exact_app_command():
    """Test the exact command structure that app will generate"""
    
    # Files (same as app would use)
    video_path = "uploads"
    final_audio_path = "outputs/vietnamese_voice_timeline.wav"
    srt_path = "outputs/test_uploaded_subtitles.srt"
    final_video_path = "test_exact_app_output.mp4"
    
    # Find video file
    video_file = None
    if os.path.exists(video_path):
        for file in os.listdir(video_path):
            if file.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                video_file = os.path.join(video_path, file)
                break
    
    if not video_file:
        print("❌ No video file found")
        return
    
    if not os.path.exists(final_audio_path):
        print("❌ No TTS audio file found")
        return
    
    # Create a test SRT file that mimics what app creates
    srt_content = """1
00:00:01,000 --> 00:00:03,459
Phụ thân, con thà chết chứ không gả cho Thất tiểu đệ!

2
00:00:04,139 --> 00:00:05,099
Ninh nhi, đừng hồ đồ.

3
00:00:05,459 --> 00:00:08,000
Mười năm trước, phụ thân Tiểu Đệ đã cứu mạng Hứa gia chúng ta."""
    
    os.makedirs("outputs", exist_ok=True)
    with open(srt_path, 'w', encoding='utf-8') as f:
        f.write(srt_content)
    
    print(f"🎬 TESTING EXACT APP COMMAND STRUCTURE")
    print(f"📹 Video: {video_file}")
    print(f"🎵 Audio: {final_audio_path}")
    print(f"📝 SRT: {srt_path}")
    print(f"📁 Output: {final_video_path}")
    
    # Simulate app settings
    keep_original_audio = True
    original_volume = 30
    voice_volume = 100
    
    # EXACT APP COMMAND STRUCTURE
    print(f"\n🔧 Building command exactly like app...")
    
    # FIXED: Build complete command with proper input order
    cmd = [
        'ffmpeg',
        '-i', video_file,      # Input 0: Original video
        '-i', final_audio_path # Input 1: TTS audio timeline
    ]
    
    # Add SRT as input FIRST (if available)
    subtitle_added = False
    if srt_path and os.path.exists(srt_path):
        print(f"🔍 Original SRT path: {srt_path}")
        print(f"🔍 SRT file exists: {os.path.exists(srt_path)}")
        cmd.extend(['-i', srt_path])  # Input 2: SRT subtitles
        subtitle_added = True
        print(f"📝 Added SRT as input 2")
    
    # Build audio filter based on settings
    if keep_original_audio and original_volume > 0:
        # Mix original audio with TTS voice
        original_vol_filter = original_volume / 100.0
        voice_vol_filter = voice_volume / 100.0
        
        audio_filter = f'[0:a]volume={original_vol_filter}[orig];[1:a]volume={voice_vol_filter}[voice];[orig][voice]amix=inputs=2:duration=longest[audio]'
        
        cmd.extend([
            '-filter_complex', audio_filter,
            '-map', '0:v',    # Video from original
            '-map', '[audio]' # Mixed audio
        ])
        print(f"🎛️ Audio mixing: Original {original_volume}% + Voice {voice_volume}%")
    else:
        # Only use TTS voice
        voice_vol_filter = voice_volume / 100.0
        cmd.extend([
            '-filter_complex', f'[1:a]volume={voice_vol_filter}[audio]',
            '-map', '0:v',    # Video from original
            '-map', '[audio]' # TTS audio only
        ])
        print(f"🎤 Audio: Voice only at {voice_volume}%")
    
    # Add subtitle mapping if SRT was added
    if subtitle_added:
        cmd.extend(['-map', '2:s'])   # Map subtitle stream
        cmd.extend(['-c:s', 'mov_text'])  # Subtitle codec
        print(f"📝 Added subtitle mapping")
    else:
        print(f"⚠️ No subtitles added")
    
    cmd.extend([
        '-c:v', 'libx264',
        '-c:a', 'aac',
        '-preset', 'medium',
        '-crf', '23',
        final_video_path, '-y'
    ])
    
    print(f"\n🔧 COMPLETE COMMAND:")
    print(f"Command length: {len(cmd)} parts")
    
    # Print command in chunks for readability
    print(f"Inputs: {cmd[:6]}")
    if len(cmd) > 6:
        print(f"Filters: {cmd[6:12]}")
        print(f"Maps: {cmd[12:18]}")
        print(f"Codecs: {cmd[18:]}")
    
    print(f"\n⚙️ Running exact app command...")
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode == 0:
            size = os.path.getsize(final_video_path)
            print(f"✅ EXACT APP COMMAND SUCCESS!")
            print(f"📁 File: {final_video_path}")
            print(f"📏 Size: {size:,} bytes")
            
            # Check streams
            probe_cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_streams', final_video_path]
            probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
            if probe_result.returncode == 0:
                import json
                data = json.loads(probe_result.stdout)
                print(f"📊 OUTPUT STREAMS:")
                for stream in data.get('streams', []):
                    codec_type = stream.get('codec_type')
                    codec_name = stream.get('codec_name')
                    if codec_type == 'video':
                        print(f"   📹 Video: {codec_name} {stream.get('width')}x{stream.get('height')}")
                    elif codec_type == 'audio':
                        print(f"   🔊 Audio: {codec_name} {stream.get('sample_rate')}Hz")
                    elif codec_type == 'subtitle':
                        print(f"   📝 Subtitles: {codec_name}")
                        
                print(f"\n🎉 APP COMMAND STRUCTURE IS WORKING PERFECTLY!")
            
        else:
            print(f"❌ EXACT APP COMMAND FAILED:")
            print(f"Return code: {result.returncode}")
            print(f"Error: {result.stderr}")
            
            # Show which part failed
            if "map" in result.stderr.lower():
                print(f"🔍 Issue seems to be with mapping")
            if "input" in result.stderr.lower():
                print(f"🔍 Issue seems to be with input files")
                
    except Exception as e:
        print(f"❌ ERROR: {e}")

if __name__ == "__main__":
    test_exact_app_command() 