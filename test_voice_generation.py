#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import asyncio
import edge_tts
import pygame
import os
import re
from pathlib import Path

async def create_voice_from_srt():
    """Test voice generation from SRT content"""
    
    # SRT content provided by user
    srt_content = """1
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

    print("🎬 Đang phân tích file SRT...")
    
    # Parse SRT content
    segments = []
    blocks = srt_content.strip().split('\n\n')
    
    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) >= 3:
            try:
                # Parse subtitle number
                subtitle_num = int(lines[0].strip())
                
                # Parse timing
                timing_line = lines[1].strip()
                start_time, end_time = timing_line.split(' --> ')
                
                # Parse text (can be multiple lines)
                text = ' '.join(lines[2:]).strip()
                
                segments.append({
                    'number': subtitle_num,
                    'start': start_time,
                    'end': end_time,
                    'text': text
                })
                
                print(f"📝 Đoạn {subtitle_num}: {text}")
                
            except Exception as e:
                print(f"❌ Lỗi parse block: {e}")
                continue
    
    print(f"\n✅ Đã parse {len(segments)} đoạn phụ đề")
    
    # Extract all text for voice generation
    all_text = ' '.join([seg['text'] for seg in segments])
    print(f"\n🎤 Nội dung tạo lồng tiếng:")
    print(f"Text: {all_text}")
    print(f"Độ dài: {len(all_text)} ký tự")
    
    # Available Vietnamese voices
    voices = {
        'female': 'vi-VN-HoaiMyNeural',
        'male': 'vi-VN-NamMinhNeural'
    }
    
    # Generate voice for each voice type
    for voice_type, voice_name in voices.items():
        output_file = f"voice_test_{voice_type}.mp3"
        
        print(f"\n🔄 Đang tạo lồng tiếng {voice_type} ({voice_name})...")
        
        try:
            # Create TTS
            communicate = edge_tts.Communicate(all_text, voice_name)
            
            # Save to file
            await communicate.save(output_file)
            
            print(f"✅ Đã tạo file: {output_file}")
            
            # Check file size
            if os.path.exists(output_file):
                file_size = os.path.getsize(output_file)
                print(f"📦 Kích thước file: {file_size:,} bytes")
                
                # Play audio
                try:
                    pygame.mixer.init()
                    pygame.mixer.music.load(output_file)
                    pygame.mixer.music.play()
                    print(f"🎵 Đang phát audio {voice_type}...")
                    
                    # Wait for playback to finish
                    while pygame.mixer.music.get_busy():
                        await asyncio.sleep(0.1)
                    
                    print(f"⏹️ Hoàn thành phát {voice_type}")
                    
                except Exception as e:
                    print(f"❌ Lỗi phát audio: {e}")
                
            else:
                print(f"❌ Không tìm thấy file: {output_file}")
                
        except Exception as e:
            print(f"❌ Lỗi tạo TTS: {e}")
    
    print("\n🎉 Hoàn thành test tạo lồng tiếng!")
    
    # Timing analysis
    print(f"\n📊 Phân tích thời gian:")
    total_duration = 0
    for seg in segments:
        start_seconds = time_to_seconds(seg['start'])
        end_seconds = time_to_seconds(seg['end'])
        duration = end_seconds - start_seconds
        total_duration += duration
        print(f"  Đoạn {seg['number']}: {duration:.2f}s ({seg['start']} - {seg['end']})")
    
    print(f"⏱️ Tổng thời lượng phụ đề: {total_duration:.2f} giây")
    
    return segments

def time_to_seconds(time_str):
    """Convert SRT time format to seconds"""
    # Format: 00:00:01,000
    try:
        time_part, ms_part = time_str.split(',')
        hours, minutes, seconds = map(int, time_part.split(':'))
        milliseconds = int(ms_part)
        
        total_seconds = hours * 3600 + minutes * 60 + seconds + milliseconds / 1000
        return total_seconds
    except:
        return 0

if __name__ == "__main__":
    print("🎬 Bắt đầu test tạo lồng tiếng từ file SRT")
    print("=" * 50)
    
    try:
        asyncio.run(create_voice_from_srt())
    except KeyboardInterrupt:
        print("\n⏹️ Đã dừng test")
    except Exception as e:
        print(f"\n❌ Lỗi: {e}") 