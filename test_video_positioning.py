#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Test Video Subtitle Positioning Feature
Demo for real-time subtitle positioning on video
"""

import asyncio
import time
import webbrowser
import threading
from pathlib import Path

def start_demo_server():
    """Start the demo server"""
    import subprocess
    import os
    
    # Change to project directory
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    
    print("🚀 Starting Vietnamese AI Video Editor Demo...")
    print("=" * 60)
    
    try:
        # Start the Flask server
        process = subprocess.Popen(
            ['python', 'app.py'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Wait a bit for server to start
        time.sleep(3)
        
        # Open browser
        print("🌐 Opening browser at http://localhost:5000")
        webbrowser.open('http://localhost:5000')
        
        print("\n📺 VIDEO SUBTITLE POSITIONING DEMO")
        print("=" * 60)
        print("🎯 Features to Test:")
        print("   1. Upload video file")
        print("   2. Generate or upload SRT subtitles")
        print("   3. Click 'Chỉnh vị trí trên video' button")
        print("   4. Drag subtitle directly on video!")
        print("   5. See real-time positioning guides")
        print("   6. Auto-sync position controls")
        print("")
        print("💡 Demo SRT Content:")
        print("   1")
        print("   00:00:01,000 --> 00:00:03,459")
        print("   Phụ thân, con thà chết chứ không gả cho Thất tiểu đệ!")
        print("")
        print("   2")
        print("   00:00:04,139 --> 00:00:05,099")
        print("   Ninh nhi, đừng hồ đồ.")
        print("")
        print("🎨 Styling Options:")
        print("   • Font: Arial, Times New Roman, Helvetica, etc.")
        print("   • Size: 12px-72px with realtime preview")
        print("   • Color: Color picker + presets")
        print("   • Bold, Italic, Outline styling")
        print("   • Position: Drag anywhere on video")
        print("")
        print("⚡ Real-time Features:")
        print("   ✅ Drag & drop positioning")
        print("   ✅ Visual guides and grid")
        print("   ✅ Position coordinates display")
        print("   ✅ Auto-sync with form controls")
        print("   ✅ Live subtitle preview during video playback")
        print("   ✅ Responsive design for all screen sizes")
        print("")
        print("🎬 Usage Steps:")
        print("   1. Upload video → Generate subtitles")
        print("   2. Customize font in 'Tùy chỉnh phụ đề' section")
        print("   3. Click 'Chỉnh vị trí trên video' (blue button)")
        print("   4. Drag the glowing subtitle to desired position")
        print("   5. See guides and coordinates in real-time")
        print("   6. Click 'Thoát chỉnh vị trí' when done")
        print("   7. Create final video with custom positioning!")
        print("")
        print("🔥 Advanced Features:")
        print("   • Guide lines show optimal positions")
        print("   • Position info displays exact coordinates")
        print("   • Form controls update automatically")
        print("   • Video playback shows live subtitles")
        print("   • Mobile-friendly touch support")
        print("")
        print("Press Ctrl+C to stop the demo server")
        print("=" * 60)
        
        # Keep server running
        try:
            process.wait()
        except KeyboardInterrupt:
            print("\n⏹️ Stopping demo server...")
            process.terminate()
            process.wait()
            
    except FileNotFoundError:
        print("❌ Error: Make sure you're in the project directory with app.py")
    except Exception as e:
        print(f"❌ Error starting server: {e}")

def create_sample_video_info():
    """Create sample video and SRT info for testing"""
    
    sample_srt = """1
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

    # Save sample SRT for easy testing
    with open('sample_test.srt', 'w', encoding='utf-8') as f:
        f.write(sample_srt)
    
    print("📄 Created sample_test.srt for testing")
    
    positioning_tests = [
        {
            "name": "Top Left Corner",
            "position": {"x": 15, "y": 15},
            "description": "Perfect for dialogue names or speaker identification"
        },
        {
            "name": "Center Screen",
            "position": {"x": 50, "y": 50},
            "description": "Dramatic emphasis, movie-style subtitles"
        },
        {
            "name": "Bottom Right",
            "position": {"x": 85, "y": 85},
            "description": "Alternative positioning for multiple language tracks"
        },
        {
            "name": "Top Center",
            "position": {"x": 50, "y": 15},
            "description": "News-style or announcement subtitles"
        }
    ]
    
    print("\n🎯 Suggested Test Positions:")
    for i, test in enumerate(positioning_tests, 1):
        print(f"   {i}. {test['name']}")
        print(f"      Position: X={test['position']['x']}%, Y={test['position']['y']}%")
        print(f"      Use case: {test['description']}")
        print()

if __name__ == "__main__":
    print("🎬 Vietnamese AI Video Editor - Positioning Demo")
    print("Real-time subtitle positioning on video preview")
    print()
    
    # Create sample files
    create_sample_video_info()
    
    print("Starting demo in 3 seconds...")
    time.sleep(3)
    
    # Start demo server
    start_demo_server() 