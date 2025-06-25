#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test với file SRT thực tế của user
"""

import re

def clean_text_for_tts(text):
    """Clean text for TTS - LESS AGGRESSIVE to preserve more content"""
    original_text = text
    
    # Remove SRT formatting tags like <i>, <b>, etc.
    text = re.sub(r'<[^>]*>', '', text)
    
    # Remove HTML entities
    text = text.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    
    # Remove timestamp patterns like [00:12] or (12:34) - but keep other brackets
    text = re.sub(r'\[\d{2}:\d{2}[:\d,]*\]', '', text)
    text = re.sub(r'\(\d{2}:\d{2}[:\d,]*\)', '', text)
    
    # Remove SRT timeline format patterns specifically (e.g., "00:01:30,000")
    text = re.sub(r'\b\d{2}:\d{2}:\d{2}[,.]\d{3}\b', '', text)
    
    # Remove "-->", arrows and timeline separators
    text = re.sub(r'-->', '', text)
    text = re.sub(r'→', '', text)
    
    # MUCH LESS AGGRESSIVE: Only remove SRT index numbers at the very beginning of lines
    # Remove only standalone numbers that are clearly SRT indices (single digit/number on its own line)
    lines = text.split('\n')
    cleaned_lines = []
    for line in lines:
        line = line.strip()
        # Only skip if the line is EXACTLY a number (likely SRT index)
        if line and not re.match(r'^\d+$', line):
            cleaned_lines.append(line)
    text = ' '.join(cleaned_lines)
    
    # Remove multiple spaces and clean up
    text = re.sub(r'\s+', ' ', text)
    
    # Remove extra newlines
    text = text.replace('\n', ' ').replace('\r', '')
    
    # Only remove isolated numbers at the very start if they look like SRT indices
    text = re.sub(r'^[1-9]\d*\s+', '', text)  # Remove only clear index numbers at start
    
    # Final cleanup
    text = text.strip()
    
    # Much more lenient debug logging
    if original_text != text and len(original_text) - len(text) > 5:
        print(f"🧹 Text cleaned (significant change): '{original_text[:30]}...' → '{text[:30]}...'")
    
    return text

def parse_srt_content_fixed(srt_content):
    """Parse SRT content into segments - FIXED for different line endings"""
    print(f"🔍 DEBUG: parse_srt_content called")
    print(f"📄 Content length: {len(srt_content)} chars")
    print(f"📄 Content preview: {repr(srt_content[:200])}")
    
    # NORMALIZE line endings first - handle Windows (\r\n), Unix (\n), and Mac (\r)
    normalized_content = srt_content.replace('\r\n', '\n').replace('\r', '\n')
    print(f"🔧 Normalized line endings: {len(normalized_content)} chars")
    
    segments = []
    
    # Split by double newlines with multiple approaches for robustness
    blocks = []
    
    # Try multiple splitting patterns
    if '\n\n' in normalized_content:
        blocks = normalized_content.strip().split('\n\n')
        separator_used = '\\n\\n'
    elif '\n \n' in normalized_content:  # Sometimes there's a space
        blocks = normalized_content.strip().split('\n \n')
        separator_used = '\\n \\n'
    else:
        # Fallback: split by single newline and group manually
        lines = normalized_content.strip().split('\n')
        current_block = []
        blocks = []
        
        for line in lines:
            if line.strip() == '':
                if current_block:
                    blocks.append('\n'.join(current_block))
                    current_block = []
            else:
                current_block.append(line)
        
        if current_block:
            blocks.append('\n'.join(current_block))
        separator_used = 'manual grouping'
    
    print(f"📝 Split into {len(blocks)} blocks using {separator_used}")
    
    for block_index, block in enumerate(blocks):
        print(f"\n🔍 Block {block_index + 1}:")
        print(f"📄 Raw block: {repr(block[:100])}...")  # Show first 100 chars only
        
        if not block.strip():
            print("⚠️ Empty block, skipping")
            continue
            
        lines_in_block = block.strip().split('\n')
        print(f"📝 Lines in block: {len(lines_in_block)}")
        
        if len(lines_in_block) >= 3:
            try:
                # Parse index
                index = int(lines_in_block[0].strip())
                print(f"🔢 Parsed index: {index}")
                
                # Parse timestamps
                timestamp_line = lines_in_block[1].strip()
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
                print(f"⏰ Parsed timing: {start_time:.3f}s - {end_time:.3f}s")
                
                # Parse text and clean it for TTS
                raw_text = '\n'.join(lines_in_block[2:])
                print(f"📝 Raw text: {repr(raw_text[:50])}...")
                
                cleaned_text = clean_text_for_tts(raw_text)
                print(f"🧹 Cleaned text: {repr(cleaned_text[:50])}...")
                
                # EXTRA VALIDATION: Ensure cleaned text is meaningful
                if cleaned_text:
                    # Only remove clear SRT index numbers at the beginning
                    cleaned_text = re.sub(r'^\d+\s*', '', cleaned_text)
                    cleaned_text = cleaned_text.strip()
                    print(f"🔧 Final cleaned text: {repr(cleaned_text[:50])}...")
                
                # Validate text before TTS
                if not cleaned_text or len(cleaned_text.strip()) < 1:  # More lenient - just need 1 char
                    print(f"⚠️ Skipping segment {index} - text too short or empty after cleaning")
                    continue
                
                # Less strict validation - allow most text content
                if re.match(r'^\s*\d*\s*$', cleaned_text):  # Only skip if purely numbers/whitespace
                    print(f"⚠️ Skipping segment {index} - contains only numbers: '{cleaned_text}'")
                    continue
                
                segments.append({
                    'index': index,
                    'start': start_time,
                    'end': end_time,
                    'text': cleaned_text,
                    'original_text': raw_text.strip()  # Keep original for subtitle display
                })
                print(f"✅ Added segment {index}: '{cleaned_text[:50]}...' (cleaned for TTS)")
            except (ValueError, IndexError) as e:
                print(f"❌ Error parsing SRT block {block_index + 1}: {e}")
                print(f"   Block content: {repr(block[:100])}")
                continue
        else:
            print(f"⚠️ Block {block_index + 1} insufficient lines: {len(lines_in_block)}")
    
    print(f"\n📊 parse_srt_content result: {len(segments)} segments")
    return segments

# User's actual SRT content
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

if __name__ == "__main__":
    print("🧪 TESTING USER'S ACTUAL SRT CONTENT")
    print("=" * 60)
    
    segments = parse_srt_content_fixed(user_srt_content)
    
    print("\n📊 FINAL SUMMARY:")
    print(f"✅ Total segments: {len(segments)}")
    
    if len(segments) == 17:
        print("🎉 SUCCESS! All 17 segments parsed correctly!")
    else:
        print(f"⚠️ Expected 17 segments, got {len(segments)}")
    
    for segment in segments:
        print(f"  🎬 #{segment['index']}: {segment['start']:.3f}s-{segment['end']:.3f}s - '{segment['text'][:30]}...'")
    
    print("\n" + "=" * 60)
    print("🧪 USER SRT TEST COMPLETE") 