#!/usr/bin/env python3
"""
Test Fixed Video + Voice Combination
Kiểm tra chức năng gắn lồng tiếng đã được sửa
"""

import os
import subprocess

def test_fixed_method():
    """Test the fixed subtitle integration method"""
    
    # Files
    video_path = "uploads"
    audio_path = "outputs/vietnamese_voice_timeline.wav"
    srt_path = r"d:\videoMMO\subVn\demo - Copy.srt"
    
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
    
    if not os.path.exists(audio_path):
        print("❌ No TTS audio file found")
        return
    
    print(f"🎬 TESTING FIXED METHOD")
    print(f"📹 Video: {video_file}")
    print(f"🎵 Audio: {audio_path}")
    print(f"📝 SRT: {srt_path}")
    
    # Fixed method: Add SRT as input stream
    cmd = [
        'ffmpeg',
        '-i', video_file,      # Input 0: Video
        '-i', audio_path,      # Input 1: TTS Audio
        '-i', srt_path,        # Input 2: SRT subtitles
        '-map', '0:v',         # Map video from input 0
        '-map', '1:a',         # Map audio from input 1
        '-map', '2:s',         # Map subtitles from input 2
        '-c:v', 'libx264',     # Video codec
        '-c:a', 'aac',         # Audio codec
        '-c:s', 'mov_text',    # Subtitle codec
        '-preset', 'fast',     # Fast encoding
        'fixed_video_with_voice_and_subs.mp4', '-y'
    ]
    
    print(f"🔧 Running fixed method...")
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode == 0:
            size = os.path.getsize('fixed_video_with_voice_and_subs.mp4')
            print(f"✅ FIXED METHOD SUCCESS!")
            print(f"📁 File: fixed_video_with_voice_and_subs.mp4")
            print(f"📏 Size: {size:,} bytes")
            
            # Test playback info
            probe_cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_streams', 'fixed_video_with_voice_and_subs.mp4']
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
            
        else:
            print(f"❌ FIXED METHOD FAILED:")
            print(f"Error: {result.stderr}")
    except Exception as e:
        print(f"❌ ERROR: {e}")

if __name__ == "__main__":
    test_fixed_method() 