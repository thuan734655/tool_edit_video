#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# Test script to verify SRT parsing fixes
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
    
    return text

def parse_srt_content_fixed(srt_content):
    """Fixed SRT parsing - less aggressive validation"""
    print(f"🔍 DEBUG: parse_srt_content called")
    print(f"📄 Content length: {len(srt_content)} chars")
    
    segments = []
    lines = srt_content.strip().split('\n\n')
    
    double_newline = '\n\n'
    print(f"📝 Split into {len(lines)} blocks using {double_newline!r}")
    
    for block_index, block in enumerate(lines):
        print(f"\n🔍 Block {block_index + 1}:")
        print(f"📄 Raw block: {repr(block)}")
        
        if not block.strip():
            print("⚠️ Empty block, skipping")
            continue
            
        lines_in_block = block.strip().split('\n')
        print(f"📝 Lines in block: {len(lines_in_block)}")
        
        if len(lines_in_block) >= 3:
            try:
                # Parse index
                index = int(lines_in_block[0])
                print(f"🔢 Parsed index: {index}")
                
                # Parse timestamps
                timestamp_line = lines_in_block[1]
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
                print(f"📝 Raw text: {repr(raw_text)}")
                
                cleaned_text = clean_text_for_tts(raw_text)
                print(f"🧹 Cleaned text: {repr(cleaned_text)}")
                
                # MUCH MORE LENIENT VALIDATION
                if cleaned_text:
                    # Only remove clear SRT index numbers at the beginning
                    cleaned_text = re.sub(r'^\d+\s*', '', cleaned_text)
                    cleaned_text = cleaned_text.strip()
                    print(f"🔧 Final cleaned text: {repr(cleaned_text)}")
                
                # Validate text before adding
                if not cleaned_text or len(cleaned_text.strip()) < 1:
                    print(f"⚠️ Skipping segment {index} - text too short or empty after cleaning")
                    continue
                
                # Less strict validation - allow most text content
                if re.match(r'^\s*\d*\s*$', cleaned_text):
                    print(f"⚠️ Skipping segment {index} - contains only numbers: '{cleaned_text}'")
                    continue
                
                segments.append({
                    'index': index,
                    'start': start_time,
                    'end': end_time,
                    'text': cleaned_text,
                    'original_text': raw_text.strip()
                })
                print(f"✅ Added segment {index}: '{cleaned_text[:50]}...' (cleaned for TTS)")
                
            except (ValueError, IndexError) as e:
                print(f"❌ Error parsing SRT block {block_index + 1}: {e}")
                print(f"   Block content: {repr(block)}")
                continue
        else:
            print(f"⚠️ Block {block_index + 1} insufficient lines: {len(lines_in_block)}")
    
    print(f"\n📊 parse_srt_content result: {len(segments)} segments")
    return segments

# Test with multiple SRT samples
test_cases = [
    # Test case 1: Standard Vietnamese SRT
    {
        'name': 'Vietnamese Drama SRT',
        'content': """1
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
    },
    
    # Test case 2: English SRT with different formatting
    {
        'name': 'English SRT',
        'content': """1
00:00:00,500 --> 00:00:02,000
Hello world!

2
00:00:02,500 --> 00:00:04,000
This is a test.

3
00:00:04,500 --> 00:00:06,000
Multiple lines
in one subtitle."""
    },
    
    # Test case 3: SRT with potential issues
    {
        'name': 'Problematic SRT',
        'content': """1
00:00:01,000 --> 00:00:03,000
Text with numbers: 123 and 456

2
00:00:04,000 --> 00:00:05,000
<i>Italic text</i> and [speaker] tags

3
00:00:06,000 --> 00:00:08,000
Multiple    spaces   between    words"""
    }
]

if __name__ == "__main__":
    print("🧪 TESTING SRT PARSING FIXES")
    print("=" * 60)
    
    for i, test_case in enumerate(test_cases):
        print(f"\n📋 TEST CASE {i+1}: {test_case['name']}")
        print("-" * 40)
        
        segments = parse_srt_content_fixed(test_case['content'])
        
        print(f"\n📊 RESULTS:")
        print(f"✅ Total segments parsed: {len(segments)}")
        
        for segment in segments:
            print(f"  🎬 #{segment['index']}: {segment['start']:.3f}s-{segment['end']:.3f}s")
            print(f"     📝 Original: '{segment['original_text'][:40]}...'")
            print(f"     🎤 For TTS:  '{segment['text'][:40]}...'")
        
        print(f"\n{'='*60}")
    
    print("\n🎉 SRT Parsing Test Complete!")
    print("If you see multiple segments parsed for each test case, the fix is working!") 