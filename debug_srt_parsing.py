#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re

def clean_text_for_tts(text):
    """Clean text for TTS - remove timestamps, numbers, and formatting"""
    original_text = text
    
    # Remove SRT formatting tags like <i>, <b>, etc.
    text = re.sub(r'<[^>]*>', '', text)
    
    # Remove HTML entities
    text = text.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    
    # Remove timestamp patterns like [00:12] or (12:34)
    text = re.sub(r'\[[0-9:,.\s]*\]', '', text)
    text = re.sub(r'\([0-9:,.\s]*\)', '', text)
    
    # Remove timeline format patterns (e.g., "00:01:30,000")
    text = re.sub(r'\d{2}:\d{2}:\d{2}[,.]\d{3}', '', text)
    
    # Remove "-->", arrows and timeline separators
    text = re.sub(r'-->', '', text)
    text = re.sub(r'→', '', text)
    
    # AGGRESSIVE: Remove ANY standalone numbers (1, 2, 3, etc.) - especially SRT index
    text = re.sub(r'\b\d+\b', '', text)  # Remove isolated numbers
    
    # Remove standalone numbers at the beginning and end
    text = re.sub(r'^\s*\d+\s*', '', text)
    text = re.sub(r'\s*\d+\s*$', '', text)
    
    # Remove any remaining number-only lines
    lines = text.split('\n')
    cleaned_lines = []
    for line in lines:
        line = line.strip()
        # Skip lines that are only numbers or empty
        if line and not re.match(r'^\s*\d+\s*$', line):
            cleaned_lines.append(line)
    text = ' '.join(cleaned_lines)
    
    # Remove multiple spaces and clean up
    text = re.sub(r'\s+', ' ', text)
    
    # Remove extra newlines
    text = text.replace('\n', ' ').replace('\r', '')
    
    # Final cleanup - remove any remaining isolated numbers
    text = re.sub(r'^\d+\s+', '', text)  # Number at start
    text = re.sub(r'\s+\d+$', '', text)  # Number at end
    text = re.sub(r'\s+\d+\s+', ' ', text)  # Number in middle
    
    # Debug log for cleaning
    if original_text != text.strip():
        print(f"🧹 Text cleaned: '{original_text[:30]}...' → '{text.strip()[:30]}...'")
    
    return text.strip()

def parse_srt_content(srt_content):
    """Parse SRT content into segments - DEBUG VERSION"""
    print(f"🔍 DEBUG: Starting SRT parsing...")
    print(f"📄 Raw SRT content length: {len(srt_content)} characters")
    print(f"📄 First 200 chars: {repr(srt_content[:200])}")
    
    segments = []
    lines = srt_content.strip().split('\n\n')
    
    double_newline = '\n\n'
    print(f"📝 Found {len(lines)} blocks after splitting by {double_newline!r}")
    
    for block_index, block in enumerate(lines):
        print(f"\n🔍 Processing block {block_index + 1}:")
        print(f"📄 Block content: {repr(block)}")
        
        if not block.strip():
            print("⚠️ Empty block, skipping")
            continue
            
        lines_in_block = block.strip().split('\n')
        print(f"📝 Lines in block: {len(lines_in_block)}")
        
        if len(lines_in_block) >= 3:
            try:
                # Parse index
                index_line = lines_in_block[0].strip()
                print(f"🔢 Index line: '{index_line}'")
                index = int(index_line)
                
                # Parse timestamps
                timestamp_line = lines_in_block[1].strip()
                print(f"⏰ Timestamp line: '{timestamp_line}'")
                start_str, end_str = timestamp_line.split(' --> ')
                
                # Convert SRT timestamp to seconds
                def srt_time_to_seconds(time_str):
                    time_str = time_str.replace(',', '.')
                    parts = time_str.split(':')
                    hours = int(parts[0])
                    minutes = int(parts[1])
                    seconds = float(parts[2])
                    return hours * 3600 + minutes * 60 + seconds
                
                start_time = srt_time_to_seconds(start_str)
                end_time = srt_time_to_seconds(end_str)
                print(f"⏰ Parsed times: {start_time:.3f}s - {end_time:.3f}s")
                
                # Parse text and clean it for TTS
                raw_text = '\n'.join(lines_in_block[2:])
                print(f"📝 Raw text: '{raw_text}'")
                
                cleaned_text = clean_text_for_tts(raw_text)
                print(f"🧹 Cleaned text: '{cleaned_text}'")
                
                # EXTRA VALIDATION: Ensure cleaned text is meaningful
                if cleaned_text:
                    # Remove any remaining standalone numbers
                    cleaned_text = re.sub(r'^\s*\d+\s*', '', cleaned_text)
                    cleaned_text = re.sub(r'\s*\d+\s*$', '', cleaned_text)
                    cleaned_text = cleaned_text.strip()
                
                # Only add segment if there's actual meaningful text content
                if cleaned_text and len(cleaned_text.strip()) >= 3 and not re.match(r'^\s*\d+\s*$', cleaned_text):
                    segment = {
                        'index': index,
                        'start': start_time,
                        'end': end_time,
                        'text': cleaned_text,
                        'original_text': raw_text.strip()  # Keep original for subtitle display
                    }
                    segments.append(segment)
                    print(f"✅ Added segment {index}: '{cleaned_text[:50]}...' (cleaned for TTS)")
                else:
                    print(f"❌ Skipping segment {index} - empty or invalid text: '{cleaned_text}'")
                
            except (ValueError, IndexError) as e:
                print(f"❌ Error parsing block {block_index + 1}: {e}")
                continue
        else:
            print(f"⚠️ Block {block_index + 1} has insufficient lines: {len(lines_in_block)}")
    
    print(f"\n📊 Final result: {len(segments)} segments parsed")
    return segments

# Test with a sample SRT
test_srt = """1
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

if __name__ == "__main__":
    print("🧪 TESTING SRT PARSING")
    print("=" * 50)
    
    segments = parse_srt_content(test_srt)
    
    print("\n📊 FINAL SUMMARY:")
    print(f"Total segments: {len(segments)}")
    for segment in segments:
        print(f"  - Segment {segment['index']}: {segment['start']:.3f}s-{segment['end']:.3f}s - '{segment['text'][:30]}...'") 