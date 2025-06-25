#!/usr/bin/env python3
"""
Test Video + Voice Combination
Kiểm tra chức năng gắn lồng tiếng vào video
"""

import os
import subprocess
import tempfile
import shutil

def test_ffmpeg_installation():
    """Test if FFmpeg is properly installed"""
    try:
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print("✅ FFmpeg is installed and working")
            # Extract version info
            lines = result.stdout.split('\n')
            if lines:
                print(f"📦 {lines[0]}")
            return True
        else:
            print("❌ FFmpeg is not working properly")
            return False
    except Exception as e:
        print(f"❌ FFmpeg not found: {e}")
        return False

def test_probe_audio_video(video_path, audio_path):
    """Test probing video and audio files"""
    print(f"\n🔍 PROBING FILES:")
    
    # Test video
    try:
        cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_streams', video_path]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print(f"✅ Video file is valid: {video_path}")
            import json
            data = json.loads(result.stdout)
            for stream in data.get('streams', []):
                if stream.get('codec_type') == 'video':
                    print(f"   📹 Video: {stream.get('codec_name')} {stream.get('width')}x{stream.get('height')}")
                elif stream.get('codec_type') == 'audio':
                    print(f"   🔊 Audio: {stream.get('codec_name')} {stream.get('sample_rate')}Hz")
        else:
            print(f"❌ Invalid video file: {video_path}")
            return False
    except Exception as e:
        print(f"❌ Error probing video: {e}")
        return False
    
    # Test audio
    try:
        cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_streams', audio_path]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print(f"✅ Audio file is valid: {audio_path}")
            import json
            data = json.loads(result.stdout)
            for stream in data.get('streams', []):
                if stream.get('codec_type') == 'audio':
                    print(f"   🎵 TTS Audio: {stream.get('codec_name')} {stream.get('sample_rate')}Hz {stream.get('channels')}ch")
        else:
            print(f"❌ Invalid audio file: {audio_path}")
            return False
    except Exception as e:
        print(f"❌ Error probing audio: {e}")
        return False
    
    return True

def create_test_video_voice_combination(video_path, audio_path, srt_path=None, output_path="test_combined_video.mp4"):
    """Test combining video with voice and optional subtitles"""
    print(f"\n🎬 TESTING VIDEO + VOICE COMBINATION")
    print(f"📹 Video: {video_path}")
    print(f"🎵 Audio: {audio_path}")
    print(f"📝 SRT: {srt_path if srt_path else 'None'}")
    print(f"📁 Output: {output_path}")
    
    # Method 1: Simple replacement (replace original audio with TTS)
    print(f"\n🔧 Method 1: Replace audio only")
    cmd1 = [
        'ffmpeg',
        '-i', video_path,
        '-i', audio_path,
        '-map', '0:v',  # Video from input 0
        '-map', '1:a',  # Audio from input 1 (TTS)
        '-c:v', 'copy',   # Copy video codec (faster)
        '-c:a', 'aac',    # Re-encode audio to AAC
        '-shortest',      # End when shortest stream ends
        'test_method1.mp4', '-y'
    ]
    
    try:
        print(f"⚙️ Running: {' '.join(cmd1[:8])}...")
        result1 = subprocess.run(cmd1, capture_output=True, text=True, timeout=60)
        if result1.returncode == 0:
            size = os.path.getsize('test_method1.mp4')
            print(f"✅ Method 1 SUCCESS: {size:,} bytes")
        else:
            print(f"❌ Method 1 FAILED: {result1.stderr}")
    except Exception as e:
        print(f"❌ Method 1 ERROR: {e}")
    
    # Method 2: Audio mixing (original + TTS)
    print(f"\n🔧 Method 2: Mix original audio with TTS")
    cmd2 = [
        'ffmpeg',
        '-i', video_path,
        '-i', audio_path,
        '-filter_complex', '[0:a]volume=0.3[orig];[1:a]volume=1.0[voice];[orig][voice]amix=inputs=2:duration=longest[mixed]',
        '-map', '0:v',
        '-map', '[mixed]',
        '-c:v', 'copy',
        '-c:a', 'aac',
        'test_method2.mp4', '-y'
    ]
    
    try:
        print(f"⚙️ Running: {' '.join(cmd2[:8])}...")
        result2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=60)
        if result2.returncode == 0:
            size = os.path.getsize('test_method2.mp4')
            print(f"✅ Method 2 SUCCESS: {size:,} bytes")
        else:
            print(f"❌ Method 2 FAILED: {result2.stderr}")
    except Exception as e:
        print(f"❌ Method 2 ERROR: {e}")
    
    # Method 3: With subtitles (if provided)
    if srt_path and os.path.exists(srt_path):
        print(f"\n🔧 Method 3: With subtitles")
        
        # Fix path for Windows FFmpeg
        fixed_srt_path = srt_path.replace('\\', '/').replace(':', '\\:')
        
        cmd3 = [
            'ffmpeg',
            '-i', video_path,
            '-i', audio_path,
            '-map', '0:v',
            '-map', '1:a',
            '-vf', f'subtitles={fixed_srt_path}:force_style=\'FontSize=20,PrimaryColour=&Hffffff,OutlineColour=&H000000,Outline=1\'',
            '-c:v', 'libx264',
            '-c:a', 'aac',
            '-preset', 'fast',
            'test_method3.mp4', '-y'
        ]
        
        try:
            print(f"⚙️ Running with subtitles...")
            print(f"📝 SRT path (fixed): {fixed_srt_path}")
            result3 = subprocess.run(cmd3, capture_output=True, text=True, timeout=120)
            if result3.returncode == 0:
                size = os.path.getsize('test_method3.mp4')
                print(f"✅ Method 3 SUCCESS: {size:,} bytes")
            else:
                print(f"❌ Method 3 FAILED: {result3.stderr}")
                
                # Try alternative subtitle approach
                print(f"🔄 Trying alternative subtitle method...")
                cmd3_alt = [
                    'ffmpeg',
                    '-i', video_path,
                    '-i', audio_path,
                    '-i', srt_path,  # Add SRT as input
                    '-map', '0:v',
                    '-map', '1:a',
                    '-map', '2:s',   # Map subtitle stream
                    '-c:v', 'libx264',
                    '-c:a', 'aac',
                    '-c:s', 'mov_text',  # Subtitle codec
                    'test_method3_alt.mp4', '-y'
                ]
                
                result3_alt = subprocess.run(cmd3_alt, capture_output=True, text=True, timeout=120)
                if result3_alt.returncode == 0:
                    size = os.path.getsize('test_method3_alt.mp4')
                    print(f"✅ Alternative subtitle method SUCCESS: {size:,} bytes")
                else:
                    print(f"❌ Alternative method also failed: {result3_alt.stderr}")
                    
        except Exception as e:
            print(f"❌ Method 3 ERROR: {e}")
    
    print(f"\n📊 TEST RESULTS:")
    for i, filename in enumerate(['test_method1.mp4', 'test_method2.mp4', 'test_method3.mp4', 'test_method3_alt.mp4'], 1):
        if os.path.exists(filename):
            size = os.path.getsize(filename)
            print(f"✅ Method {i}: {filename} ({size:,} bytes)")
        else:
            print(f"❌ Method {i}: Failed")

def main():
    print("🧪 TESTING VIDEO + VOICE COMBINATION")
    print("=" * 50)
    
    # Test FFmpeg
    if not test_ffmpeg_installation():
        print("❌ Please install FFmpeg first!")
        return
    
    # Check for test files
    video_path = None
    audio_path = "outputs/vietnamese_voice_timeline.wav"
    srt_path = r"d:\videoMMO\subVn\demo - Copy.srt"
    
    # Look for video files in uploads
    if os.path.exists("uploads"):
        for file in os.listdir("uploads"):
            if file.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                video_path = os.path.join("uploads", file)
                break
    
    if not video_path:
        print("❌ No video file found in uploads/ folder")
        print("📁 Please upload a video file first using the web interface")
        return
    
    if not os.path.exists(audio_path):
        print("❌ No TTS audio file found")
        print("📁 Please generate Vietnamese TTS first")
        return
    
    print(f"📹 Found video: {video_path}")
    print(f"🎵 Found audio: {audio_path}")
    
    # Test probing
    if not test_probe_audio_video(video_path, audio_path):
        return
    
    # Test combinations
    create_test_video_voice_combination(video_path, audio_path, srt_path)
    
    print(f"\n🎉 TESTING COMPLETE!")
    print(f"📁 Check the generated test files to see which method works best")

if __name__ == "__main__":
    main() 