# Fix: Timeline Không Nhận Diện Đủ Segments

## 🐛 Vấn đề
- Hệ thống chỉ đọc được 1 câu thoại duy nhất từ SRT
- Timeline không hiển thị đầy đủ segments
- TTS chỉ tạo cho 1 segment thay vì toàn bộ

## 🔍 Nguyên nhân có thể
1. **SRT parsing bị lỗi** - split blocks không đúng
2. **Text cleaning quá aggressive** - loại bỏ nhầm segments hợp lệ
3. **Frontend validation** - client side filtering segments
4. **File encoding** - BOM hoặc line ending issues

## ✅ Giải pháp

### 1. Cải thiện SRT Parsing (Backend)
```python
def parse_srt_content_improved(srt_content):
    """Improved SRT parsing with better handling"""
    print(f"🔍 Parsing SRT content: {len(srt_content)} characters")
    
    # Normalize content first
    srt_content = srt_content.replace('\r\n', '\n').replace('\r', '\n')
    srt_content = srt_content.strip()
    
    # Remove BOM if present
    if srt_content.startswith('\ufeff'):
        srt_content = srt_content[1:]
    
    segments = []
    
    # Split by double newlines OR more than 2 consecutive newlines
    blocks = re.split(r'\n\s*\n', srt_content)
    
    print(f"📝 Found {len(blocks)} potential blocks")
    
    for i, block in enumerate(blocks):
        block = block.strip()
        if not block:
            continue
            
        lines = [line.strip() for line in block.split('\n') if line.strip()]
        
        if len(lines) < 3:
            print(f"⚠️ Block {i+1} too short: {len(lines)} lines")
            continue
        
        try:
            # Parse subtitle number
            number = int(lines[0])
            
            # Parse timing
            timing_match = re.match(r'(\d{2}:\d{2}:\d{2}[,.]?\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]?\d{3})', lines[1])
            if not timing_match:
                print(f"⚠️ Invalid timing in block {i+1}: {lines[1]}")
                continue
            
            start_str, end_str = timing_match.groups()
            
            # Convert to seconds
            def time_to_seconds(time_str):
                time_str = time_str.replace(',', '.')
                h, m, s = time_str.split(':')
                return int(h) * 3600 + int(m) * 60 + float(s)
            
            start_time = time_to_seconds(start_str)
            end_time = time_to_seconds(end_str)
            
            # Join text lines
            text = ' '.join(lines[2:]).strip()
            
            # Less aggressive cleaning - only remove obvious formatting
            cleaned_text = re.sub(r'<[^>]*>', '', text)  # Remove HTML tags
            cleaned_text = re.sub(r'\s+', ' ', cleaned_text).strip()
            
            if cleaned_text and len(cleaned_text) > 1:  # Very minimal validation
                segments.append({
                    'index': number,
                    'start': start_time,
                    'end': end_time,
                    'text': cleaned_text,
                    'original_text': text
                })
                print(f"✅ Added segment {number}: '{cleaned_text[:40]}...'")
            else:
                print(f"❌ Empty text in segment {number}")
                
        except Exception as e:
            print(f"❌ Error parsing block {i+1}: {e}")
            continue
    
    print(f"📊 Total segments parsed: {len(segments)}")
    return segments
```

### 2. Frontend Debugging (JavaScript)
```javascript
// Add to loadSRTFile function
async loadSRTFile(file) {
    try {
        const text = await file.text();
        
        // Debug raw content
        console.log('🔍 Raw SRT file:', {
            size: text.length,
            lines: text.split('\n').length,
            preview: text.substring(0, 200)
        });
        
        const segments = this.parseSRTContent(text);
        console.log('📊 Parsed segments:', segments.length);
        
        if (segments.length === 0) {
            this.showNotification('⚠️ Không tìm thấy segments hợp lệ trong file SRT', 'warning');
            return;
        }
        
        // Rest of function...
    } catch (error) {
        console.error('❌ SRT parsing error:', error);
    }
}
```

### 3. Improved Text Cleaning
```python
def clean_text_for_tts_minimal(text):
    """Minimal text cleaning - preserve most content"""
    # Only remove obvious formatting, keep numbers in speech
    text = re.sub(r'<[^>]*>', '', text)  # HTML tags
    text = re.sub(r'\[[^\]]*\]', '', text)  # [speaker] tags
    text = re.sub(r'\{[^\}]*\}', '', text)  # {action} tags
    
    # Clean multiple spaces
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text
```

### 4. Upload SRT Validation
```python
@app.route('/api/upload_srt/<task_id>', methods=['POST'])
def upload_srt_improved(task_id):
    try:
        srt_content = file.read().decode('utf-8')
        
        # Multiple parsing attempts
        segments = parse_srt_content_improved(srt_content)
        
        if not segments:
            # Try alternative parsing
            segments = fallback_srt_parse(srt_content)
        
        if not segments:
            return jsonify({
                'error': 'Không thể parse SRT. Hãy kiểm tra format file.',
                'debug_info': {
                    'content_length': len(srt_content),
                    'blocks_found': len(srt_content.split('\n\n')),
                    'sample': srt_content[:200]
                }
            }), 400
        
        # Save with validation
        processing_status[task_id]['uploaded_srt'] = {
            'content': srt_content,
            'segments': segments,
            'filename': secure_filename(file.filename),
            'validation': {
                'total_segments': len(segments),
                'total_duration': max(s['end'] for s in segments),
                'first_segment': segments[0]['text'][:50] if segments else None
            }
        }
        
        return jsonify({
            'message': f'✅ SRT uploaded: {len(segments)} segments',
            'segments_count': len(segments),
            'segments': segments[:10]  # Return first 10 for preview
        })
        
    except Exception as e:
        return jsonify({'error': f'SRT upload error: {str(e)}'}), 400
```

## 🔧 Quick Fix Steps

1. **Thay thế `parse_srt_content` function** bằng version cải thiện
2. **Giảm aggressive text cleaning** - chỉ xóa format tags
3. **Thêm debug logging** để track parsing process
4. **Validate SRT format** trước khi processing

## 🧪 Test Cases

### Valid SRT Format:
```
1
00:00:01,000 --> 00:00:03,459
Phụ thân, con thà chết chứ không gả cho Thất tiểu đệ!

2
00:00:04,139 --> 00:00:05,099
Ninh nhi, đừng hồ đồ.
```

### Edge Cases:
- File có BOM header
- Mixed line endings (CRLF vs LF)
- Extra spaces trong timing
- Multi-line text content
- Missing double newlines between blocks

## 📊 Expected Results
- Parse đúng tất cả segments từ SRT
- Timeline hiển thị đầy đủ các đoạn
- TTS tạo voice cho tất cả segments
- Debug logs cho biết exactly what's happening

Hãy thử upload lại file SRT sau khi apply fix này! 