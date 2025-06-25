from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
import whisper
import torch
import os
import tempfile
import json
import time
from datetime import timedelta
import subprocess
import threading
import uuid
from werkzeug.utils import secure_filename
import shutil
import asyncio
import re

app = Flask(__name__)
CORS(app)

# Configure upload settings
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'webm', 'srt'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024 * 1024  # 5GB max file size

# Global variables for models (loaded once)
whisper_models = {}  # Cache for different Whisper models
processing_status = {}

def get_whisper_model(model_name):
    """Load or get cached Whisper model"""
    global whisper_models
    
    if model_name not in whisper_models:
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Loading Whisper model: {model_name}")
        whisper_models[model_name] = whisper.load_model(model_name, device=device)
        print(f"Whisper model {model_name} loaded successfully!")
    
    return whisper_models[model_name]

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def format_timestamp(seconds):
    """Convert seconds to SRT timestamp format"""
    td = timedelta(seconds=seconds)
    hours, remainder = divmod(td.total_seconds(), 3600)
    minutes, seconds = divmod(remainder, 60)
    milliseconds = int((seconds - int(seconds)) * 1000)
    return f"{int(hours):02d}:{int(minutes):02d}:{int(seconds):02d},{milliseconds:03d}"

def create_srt_content(segments):
    """Create SRT file content from Whisper segments"""
    srt_content = ""
    for i, segment in enumerate(segments, 1):
        start_time = format_timestamp(segment['start'])
        end_time = format_timestamp(segment['end'])
        
        # Use original_text if available (for subtitles), otherwise use cleaned text
        text = segment.get('original_text', segment['text']).strip()
        
        srt_content += f"{i}\n"
        srt_content += f"{start_time} --> {end_time}\n"
        srt_content += f"{text}\n\n"
    
    return srt_content

def extract_audio_simple(video_path, audio_path):
    """Extract audio using ffmpeg directly"""
    try:
        cmd = [
            'ffmpeg', '-i', video_path, 
            '-ab', '160k', '-ac', '2', '-ar', '16000', 
            '-vn', audio_path, '-y'
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"FFmpeg error: {e}")
        return False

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

def parse_srt_content(srt_content):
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
        print(f"📄 Raw block: {repr(block)}")
        
        if not block.strip():
            print("⚠️ Empty block, skipping")
            continue
            
        lines_in_block = block.strip().split('\n')
        print(f"📝 Lines in block: {len(lines_in_block)} - {[repr(line) for line in lines_in_block]}")
        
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
                
                # EXTRA VALIDATION: Ensure cleaned text is meaningful
                if cleaned_text:
                    # Only remove clear SRT index numbers at the beginning
                    cleaned_text = re.sub(r'^\d+\s*', '', cleaned_text)
                    cleaned_text = cleaned_text.strip()
                    print(f"🔧 Final cleaned text: {repr(cleaned_text)}")
                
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
                print(f"   Block content: {repr(block)}")
                continue
        else:
            print(f"⚠️ Block {block_index + 1} insufficient lines: {len(lines_in_block)}")
    
    print(f"\n📊 parse_srt_content result: {len(segments)} segments")
    return segments

def create_tts_audio_simple(text, output_path, language='vi', voice_type='female', speech_rate=1.0):
    """Create TTS audio using Edge TTS - optimized for speed with precise duration control"""
    try:
        import edge_tts
        import asyncio
        
        # Choose voice based on language and type
        voice_map = {
            'vi': {
                'female': 'vi-VN-HoaiMyNeural',
                'male': 'vi-VN-NamMinhNeural'
            },
            'en': {
                'female': 'en-US-AriaNeural',
                'male': 'en-US-DavisNeural'
            },
            'zh': {
                'female': 'zh-CN-XiaoxiaoNeural',
                'male': 'zh-CN-YunxiNeural'
            },
            'ja': {
                'female': 'ja-JP-NanamiNeural',
                'male': 'ja-JP-KeitaNeural'
            },
            'ko': {
                'female': 'ko-KR-SunHiNeural',
                'male': 'ko-KR-InJoonNeural'
            },
            'th': {
                'female': 'th-TH-PremwadeeNeural',
                'male': 'th-TH-NiwatNeural'
            },
            'fr': {
                'female': 'fr-FR-DeniseNeural',
                'male': 'fr-FR-HenriNeural'
            },
            'es': {
                'female': 'es-ES-ElviraNeural',
                'male': 'es-ES-AlvaroNeural'
            },
            'de': {
                'female': 'de-DE-KatjaNeural',
                'male': 'de-DE-ConradNeural'
            }
        }
        
        voice = voice_map.get(language, {}).get(voice_type, 'vi-VN-HoaiMyNeural')
        
        # Convert speech rate to Edge TTS format
        if speech_rate >= 1.0:
            rate_string = f"+{int((speech_rate - 1.0) * 100)}%"
        else:
            rate_string = f"-{int((1.0 - speech_rate) * 100)}%"
        
        print(f"🎤 TTS Settings: Voice={voice}, Rate={rate_string} (speed={speech_rate}x)")
        
        async def generate_speech_fast():
            # Use dynamic speech rate
            communicate = edge_tts.Communicate(text, voice, rate=rate_string)
            await communicate.save(output_path)
        
        # COMPLETELY avoid asyncio to prevent event loop conflicts in Flask
        import concurrent.futures
        import threading
        
        def run_edge_tts_sync():
            """Run Edge TTS in completely separate thread with own event loop"""
            try:
                # Create completely new event loop for this thread
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                # Run TTS
                result = loop.run_until_complete(generate_speech_fast())
                loop.close()
                return True, None
                
            except Exception as ex:
                error_msg = f"TTS thread error: {ex}"
                print(f"❌ {error_msg}")
                return False, error_msg
        
        # Always run in separate thread to avoid any event loop conflicts
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(run_edge_tts_sync)
            success, error_msg = future.result(timeout=30)  # 30 second timeout
            
            if not success:
                raise Exception(f"TTS generation failed: {error_msg or 'Unknown error'}")
        
        # Verify file was created and normalize audio
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            # Normalize the generated audio to standard format
            try:
                normalized_path = output_path.replace('.wav', '_normalized.wav')
                normalize_cmd = [
                    'ffmpeg', '-i', output_path,
                    '-ar', '22050',  # Standard sample rate
                    '-ac', '1',      # Mono
                    '-acodec', 'pcm_s16le',  # Standard codec
                    '-af', 'volume=0.8',  # Slightly lower volume to prevent clipping
                    normalized_path, '-y', '-loglevel', 'quiet'
                ]
                
                result = subprocess.run(normalize_cmd, check=True, capture_output=True, timeout=10)
                
                # Replace original with normalized version
                if os.path.exists(normalized_path):
                    os.replace(normalized_path, output_path)
                    print(f"🔧 Audio normalized: 22050Hz, mono, 16-bit")
                
            except Exception as norm_error:
                print(f"⚠️ Audio normalization failed: {norm_error} (continuing with original)")
            
            return True
        else:
            raise Exception("TTS file not created or empty")
        
    except Exception as e:
        error_msg = f"TTS creation error: {e}"
        print(f"❌ {error_msg}")
        
        # Fallback to silent audio (very fast) with precise duration
        try:
            duration = max(0.5, len(text) * 0.08)  # Minimum 0.5s, faster calculation
            cmd = [
                'ffmpeg', '-f', 'lavfi', '-i', f'anullsrc=duration={duration}:sample_rate=22050:channel_layout=mono',
                '-ar', '22050', '-ac', '1', '-acodec', 'pcm_s16le',
                output_path, '-y', '-loglevel', 'quiet'
            ]
            result = subprocess.run(cmd, check=True, capture_output=True, timeout=10)
            print(f"⚠️ Using silent audio fallback: {duration:.2f}s for '{text[:30]}...'")
            return True
        except Exception as fallback_error:
            print(f"❌ Fallback audio creation failed: {fallback_error}")
            return False

def create_tts_from_srt_timeline(task_id, segments, language, voice_type, processing_status, speech_rate=1.0):
    """Create complete TTS audio following SRT timeline - SIMPLIFIED for stability with precise timing"""
    try:
        print(f"🚀 Creating TTS timeline with {len(segments)} segments (sequential mode for stability)")
        
        # Calculate total duration from last segment
        total_duration = max(segment['end'] for segment in segments) if segments else 60
        print(f"📊 Timeline total duration: {total_duration:.2f}s")
        
        # Create segments sequentially (stable approach)
        segment_files = []
        
        for i, segment in enumerate(segments):
            try:
                progress = 20 + (i * 60 / len(segments))
                processing_status[task_id]['voice_progress'] = progress
                
                # Calculate segment timing
                segment_start = segment['start']
                segment_end = segment['end']
                segment_duration = segment_end - segment_start
                
                temp_audio_path = os.path.join(
                    app.config['OUTPUT_FOLDER'], 
                    f"{task_id}_temp_segment_{segment['index']}.wav"
                )
                
                # Use cleaned text for TTS
                tts_text = segment['text']  # This is already cleaned by parse_srt_content
                
                # MINIMAL CLEANING: Only remove clear SRT index artifacts (not dialogue numbers)
                import re
                # Only remove numbers that are clearly SRT indices (standalone at start of text)
                tts_text = re.sub(r'^\s*\d+\s+', '', tts_text)  # Remove only leading index numbers
                tts_text = re.sub(r'\s+', ' ', tts_text).strip()  # Clean spaces
                
                print(f"🗣️ Processing segment {segment['index']}: '{tts_text[:50]}...' [{segment_start:.3f}s-{segment_end:.3f}s, duration={segment_duration:.3f}s]")
                
                # Validate text before TTS
                if not tts_text or len(tts_text.strip()) < 1:  # More lenient - just need 1 char
                    print(f"⚠️ Skipping segment {segment['index']} - text too short or empty after cleaning")
                    continue
                
                # Less strict validation - allow most text content
                if re.match(r'^\s*\d*\s*$', tts_text):  # Only skip if purely numbers/whitespace
                    print(f"⚠️ Skipping segment {segment['index']} - contains only numbers: '{tts_text}'")
                    continue
                
                # Create TTS audio
                success = create_tts_audio_simple(
                    tts_text, 
                    temp_audio_path, 
                    language, 
                    voice_type,
                    speech_rate
                )
                
                if success and os.path.exists(temp_audio_path):
                    # IMPROVED: Ensure TTS audio matches segment duration exactly
                    try:
                        # Get actual TTS duration
                        probe_cmd = ['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'csv=p=0', temp_audio_path]
                        probe_result = subprocess.run(probe_cmd, capture_output=True, text=True, timeout=5)
                        actual_tts_duration = float(probe_result.stdout.strip())
                        
                        print(f"🔍 TTS duration check: Expected={segment_duration:.3f}s, Generated={actual_tts_duration:.3f}s")
                        
                        # If TTS is significantly different from segment duration, adjust it
                        if abs(actual_tts_duration - segment_duration) > 0.1:  # 100ms tolerance
                            adjusted_path = temp_audio_path.replace('.wav', '_adjusted.wav')
                            
                            if actual_tts_duration > segment_duration:
                                # TTS is too long - trim it
                                adjust_cmd = [
                                    'ffmpeg', '-i', temp_audio_path,
                                    '-t', str(segment_duration),  # Trim to segment duration
                                    '-ar', '22050', '-ac', '1', '-acodec', 'pcm_s16le',
                                    adjusted_path, '-y', '-loglevel', 'quiet'
                                ]
                                print(f"✂️ Trimming TTS from {actual_tts_duration:.3f}s to {segment_duration:.3f}s")
                            else:
                                # TTS is too short - pad it with silence
                                silence_duration = segment_duration - actual_tts_duration
                                adjust_cmd = [
                                    'ffmpeg', 
                                    '-i', temp_audio_path,
                                    '-f', 'lavfi', '-i', f'anullsrc=duration={silence_duration}:sample_rate=22050:channel_layout=mono',
                                    '-filter_complex', '[0:a][1:a]concat=n=2:v=0:a=1[out]',
                                    '-map', '[out]',
                                    '-ar', '22050', '-ac', '1', '-acodec', 'pcm_s16le',
                                    adjusted_path, '-y', '-loglevel', 'quiet'
                                ]
                                print(f"📏 Padding TTS from {actual_tts_duration:.3f}s to {segment_duration:.3f}s (adding {silence_duration:.3f}s silence)")
                            
                            adjust_result = subprocess.run(adjust_cmd, capture_output=True, text=True, timeout=10)
                            
                            if adjust_result.returncode == 0 and os.path.exists(adjusted_path):
                                # Replace original with adjusted version
                                os.replace(adjusted_path, temp_audio_path)
                                print(f"✅ TTS duration adjusted successfully")
                            else:
                                print(f"⚠️ TTS adjustment failed, using original: {adjust_result.stderr}")
                    
                    except Exception as duration_error:
                        print(f"⚠️ Duration adjustment failed: {duration_error} (using original TTS)")
                    
                    segment_files.append({
                        'file': temp_audio_path,
                        'start': segment_start,
                        'end': segment_end,
                        'duration': segment_duration,
                        'index': segment['index']
                    })
                    print(f"✅ Generated segment {segment['index']} ({segment_start:.3f}s - {segment_end:.3f}s)")
                else:
                    print(f"❌ Failed to create TTS for segment {segment['index']}")
                    
            except Exception as e:
                print(f"❌ Error in segment {segment['index']}: {e}")
                continue
        
        processing_status[task_id]['voice_progress'] = 85
        
        if not segment_files:
            print("❌ No valid segments generated")
            return None
        
        print(f"🎵 Combining {len(segment_files)} segments into timeline...")
        
        # Create timeline audio using FFmpeg
        final_audio_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_voice_timeline.wav")
        
        if create_timeline_audio_with_ffmpeg(segment_files, final_audio_path, total_duration):
            print(f"🎉 TTS timeline created successfully: {final_audio_path}")
            print(f"📊 Total duration: {total_duration:.2f}s, Segments: {len(segment_files)}")
            
            # Cleanup temporary files
            for segment_file in segment_files:
                try:
                    if os.path.exists(segment_file['file']):
                        os.remove(segment_file['file'])
                except:
                    pass
            
            processing_status[task_id]['voice_progress'] = 95
            return final_audio_path
        else:
            print("❌ Failed to create timeline audio")
            return None
        
    except Exception as e:
        print(f"❌ Error creating TTS timeline: {e}")
        import traceback
        traceback.print_exc()
        return None

def create_timeline_audio_with_ffmpeg(segment_files, output_path, total_duration):
    """Create timeline audio by mixing segments at correct positions using FFmpeg"""
    try:
        if not segment_files:
            return False
        
        print(f"🎵 Creating timeline with {len(segment_files)} segments, total duration: {total_duration:.2f}s")
        
        # Special case: single segment - IMPROVED approach
        if len(segment_files) == 1:
            segment = segment_files[0]
            start_seconds = segment['start']
            end_seconds = segment['end']
            segment_duration = end_seconds - start_seconds
            
            print(f"📍 Single segment timing: {start_seconds:.3f}s - {end_seconds:.3f}s (duration: {segment_duration:.3f}s)")
            
            # Create timeline with precise timing using atrim + adelay + apad
            cmd = [
                'ffmpeg',
                '-i', segment['file'],
                '-filter_complex', 
                f'[0:a]atrim=0:{segment_duration},'  # Trim to exact duration first
                f'adelay={int(start_seconds * 1000)}|{int(start_seconds * 1000)},'  # Delay to start position
                f'apad=whole_dur={total_duration}[out]',  # Pad to total duration
                '-map', '[out]',
                '-ar', '22050',  # Force consistent sample rate
                '-ac', '1',      # Force mono
                '-acodec', 'pcm_s16le',  # Use uncompressed audio for accuracy
                output_path, '-y'
            ]
            
            print(f"🔧 Single-segment command: atrim=0:{segment_duration} → adelay={int(start_seconds * 1000)}ms → pad={total_duration}s")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"✅ Single-segment timeline audio created successfully")
                
                # Verify output duration
                verify_cmd = ['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'csv=p=0', output_path]
                try:
                    duration_result = subprocess.run(verify_cmd, capture_output=True, text=True, timeout=10)
                    actual_duration = float(duration_result.stdout.strip())
                    print(f"📏 Timeline verification: Expected={total_duration:.2f}s, Actual={actual_duration:.2f}s")
                except:
                    print("⚠️ Could not verify timeline duration")
                
                return True
            else:
                print(f"❌ Single-segment FFmpeg error: {result.stderr}")
                return False
        
        # Multi-segment case: IMPROVED mixing approach
        print(f"🎛️ Multi-segment processing with {len(segment_files)} segments")
        
        # Create base silence with exact specifications
        base_audio = os.path.join(os.path.dirname(output_path), 'temp_silence.wav')
        cmd_silence = [
            'ffmpeg', 
            '-f', 'lavfi', 
            '-i', f'anullsrc=duration={total_duration}:sample_rate=22050:channel_layout=mono',
            '-ar', '22050', '-ac', '1', '-acodec', 'pcm_s16le',
            base_audio, '-y'
        ]
        
        result = subprocess.run(cmd_silence, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"❌ Failed to create silence: {result.stderr}")
            return False
        
        # Build complex filter with improved timing
        inputs = ['-i', base_audio]
        filter_parts = []
        
        for i, segment in enumerate(segment_files):
            inputs.extend(['-i', segment['file']])
            
            start_ms = int(segment['start'] * 1000)
            segment_duration = segment['end'] - segment['start']
            
            print(f"📍 Segment {i+1}: {segment['start']:.3f}s-{segment['end']:.3f}s (delay={start_ms}ms, duration={segment_duration:.3f}s)")
            
            # Apply trim first, then delay - more accurate timing
            filter_parts.append(
                f'[{i+1}:a]aresample=22050,aformat=sample_rates=22050:channel_layouts=mono,'
                f'atrim=0:{segment_duration},'  # Trim to exact segment duration
                f'adelay={start_ms}|{start_ms}[delayed{i}]'  # Then apply delay
            )
        
        # Combine all delayed segments with the base silence
        mix_inputs = '[0:a]'
        for i in range(len(segment_files)):
            mix_inputs += f'[delayed{i}]'
        
        # Build complete filter complex with improved mixing
        filter_complex = ';'.join(filter_parts) + f';{mix_inputs}amix=inputs={len(segment_files)+1}:duration=longest:dropout_transition=0[out]'
        
        # Final FFmpeg command with better audio handling
        cmd = [
            'ffmpeg'
        ] + inputs + [
            '-filter_complex', filter_complex,
            '-map', '[out]',
            '-ar', '22050',
            '-ac', '1',
            '-acodec', 'pcm_s16le',  # Uncompressed for accuracy
            output_path, '-y'
        ]
        
        print(f"🔧 Running multi-segment FFmpeg command with {len(segment_files)} inputs...")
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        # Cleanup base audio
        if os.path.exists(base_audio):
            os.remove(base_audio)
        
        if result.returncode == 0:
            print(f"✅ Multi-segment timeline audio created successfully")
            
            # Verify output duration
            verify_cmd = ['ffprobe', '-v', 'quiet', '-show_entries', 'format=duration', '-of', 'csv=p=0', output_path]
            try:
                duration_result = subprocess.run(verify_cmd, capture_output=True, text=True, timeout=10)
                actual_duration = float(duration_result.stdout.strip())
                print(f"📏 Timeline verification: Expected={total_duration:.2f}s, Actual={actual_duration:.2f}s")
            except:
                print("⚠️ Could not verify timeline duration")
            
            return True
        else:
            print(f"❌ Multi-segment FFmpeg error: {result.stderr}")
            print(f"📝 Command that failed: {' '.join(cmd[:10])}... (truncated)")
            return False
            
    except Exception as e:
        print(f"❌ Error in timeline audio creation: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_disk_space(file_size_bytes, upload_folder):
    """Check if there's enough disk space for the upload"""
    try:
        total, used, free = shutil.disk_usage(upload_folder)
        # Add 20% buffer to required space
        required_space = file_size_bytes * 1.2
        
        if free < required_space:
            return False, f"Insufficient disk space. Available: {free//1024//1024}MB, Required: {int(required_space//1024//1024)}MB"
        
        return True, None
    except Exception as e:
        return False, f"Error checking disk space: {e}"

def cleanup_old_files(max_age_hours=24):
    """Clean up old temporary files to free disk space"""
    try:
        import time
        
        current_time = time.time()
        max_age_seconds = max_age_hours * 3600
        
        folders_to_clean = [app.config['UPLOAD_FOLDER'], app.config['OUTPUT_FOLDER']]
        cleaned_count = 0
        freed_space = 0
        
        for folder in folders_to_clean:
            if not os.path.exists(folder):
                continue
                
            for filename in os.listdir(folder):
                file_path = os.path.join(folder, filename)
                try:
                    if os.path.isfile(file_path):
                        file_age = current_time - os.path.getctime(file_path)
                        if file_age > max_age_seconds:
                            file_size = os.path.getsize(file_path)
                            os.remove(file_path)
                            cleaned_count += 1
                            freed_space += file_size
                            print(f"🧹 Cleaned old file: {filename}")
                except Exception as e:
                    print(f"⚠️ Could not clean {filename}: {e}")
        
        if cleaned_count > 0:
            print(f"✅ Cleanup completed: {cleaned_count} files removed, {freed_space//1024//1024}MB freed")
        
        return cleaned_count, freed_space
        
    except Exception as e:
        print(f"❌ Cleanup error: {e}")
        return 0, 0

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/upload_video', methods=['POST'])
def upload_video():
    """Upload video file and start processing"""
    if 'video' not in request.files:
        return jsonify({'error': 'No video file provided'}), 400
    
    file = request.files['video']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        # Check file size in memory
        file.seek(0, 2)  # Seek to end
        file_size = file.tell()
        file.seek(0)  # Reset to beginning
        
        # Check disk space before saving
        has_space, error_msg = check_disk_space(file_size, app.config['UPLOAD_FOLDER'])
        if not has_space:
            return jsonify({'error': error_msg}), 507  # HTTP 507 Insufficient Storage
        
        # Generate unique task ID
        task_id = str(uuid.uuid4())
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{task_id}_{filename}")
        
        try:
            file.save(file_path)
        except OSError as e:
            if e.errno == 28:  # No space left on device
                return jsonify({'error': 'No space left on device. Please free up disk space and try again.'}), 507
            else:
                return jsonify({'error': f'File save error: {str(e)}'}), 500
        
        # Initialize processing status
        processing_status[task_id] = {
            'status': 'uploaded',
            'progress': 0,
            'file_path': file_path,
            'filename': filename,
            'file_size': file_size
        }
        
        return jsonify({
            'task_id': task_id,
            'filename': filename,
            'message': 'Video uploaded successfully',
            'file_size': file_size
        })
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/api/generate_subtitles/<task_id>', methods=['POST'])
def generate_subtitles(task_id):
    """Generate subtitles from video using Whisper"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json()
    model_name = data.get('model', 'base')
    language = data.get('language', 'auto')
    
    def process_video():
        try:
            processing_status[task_id]['status'] = 'processing'
            processing_status[task_id]['progress'] = 10
            
            file_path = processing_status[task_id]['file_path']
            
            # Extract audio from video using ffmpeg
            processing_status[task_id]['progress'] = 30
            audio_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{task_id}_audio.wav")
            
            if not extract_audio_simple(file_path, audio_path):
                raise Exception("Failed to extract audio from video")
            
            # Get Whisper model
            processing_status[task_id]['progress'] = 40
            current_whisper_model = get_whisper_model(model_name)
            
            # Transcribe audio with Whisper
            processing_status[task_id]['progress'] = 50
            transcribe_options = {
                'word_timestamps': True,
                'verbose': False
            }
            
            # Set language if not auto-detect
            if language != 'auto':
                transcribe_options['language'] = language
            
            result = current_whisper_model.transcribe(audio_path, **transcribe_options)
            
            # Create SRT content
            processing_status[task_id]['progress'] = 80
            srt_content = create_srt_content(result['segments'])
            
            # Save SRT file
            srt_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_subtitles.srt")
            with open(srt_path, 'w', encoding='utf-8') as f:
                f.write(srt_content)
            
            # Detected language info
            detected_language = result.get('language', 'unknown')
            
            processing_status[task_id].update({
                'status': 'completed',
                'progress': 100,
                'srt_path': srt_path,
                'transcription': result['text'],
                'detected_language': detected_language,
                'model_used': model_name
            })
            
            # Cleanup
            if os.path.exists(audio_path):
                os.remove(audio_path)
            
        except Exception as e:
            processing_status[task_id]['status'] = 'error'
            processing_status[task_id]['error'] = str(e)
            print(f"Error in subtitle generation: {e}")
    
    # Start processing in background
    thread = threading.Thread(target=process_video)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': 'Subtitle generation started'})

@app.route('/api/upload_srt/<task_id>', methods=['POST'])
def upload_srt(task_id):
    """Upload SRT file for a task"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    if 'srt_file' not in request.files:
        return jsonify({'error': 'No SRT file provided'}), 400
    
    file = request.files['srt_file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    try:
        # Read and parse SRT content
        srt_content = file.read().decode('utf-8')
        
        # DEBUG: Log the uploaded SRT content
        print(f"🔍 DEBUG: SRT Upload for task {task_id}")
        print(f"📄 Filename: {file.filename}")
        print(f"📄 Content length: {len(srt_content)} characters")
        print(f"📄 First 300 characters: {repr(srt_content[:300])}")
        
        # Fix f-string backslash issue
        double_newline = '\n\n'
        print(f"📄 Number of {double_newline!r} blocks: {len(srt_content.strip().split(double_newline))}")
        
        segments = parse_srt_content(srt_content)
        
        print(f"📊 DEBUG: Parsed {len(segments)} segments from uploaded SRT")
        for i, segment in enumerate(segments):
            print(f"  🎬 Segment {segment['index']}: {segment['start']:.3f}s-{segment['end']:.3f}s - '{segment['text'][:40]}...'")
        
        if not segments:
            return jsonify({'error': 'Invalid SRT format or no valid segments found'}), 400
        
        # Save parsed segments
        processing_status[task_id]['uploaded_srt'] = {
            'content': srt_content,
            'segments': segments,
            'filename': secure_filename(file.filename)
        }
        
        print(f"✅ SRT upload successful: {len(segments)} segments saved for task {task_id}")
        
        return jsonify({
            'message': 'SRT uploaded successfully',
            'segments_count': len(segments),
            'segments': segments
        })
        
    except Exception as e:
        print(f"❌ Error processing SRT upload: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Error processing SRT: {str(e)}'}), 400

@app.route('/api/generate_voice_from_srt/<task_id>', methods=['POST'])
def generate_voice_from_srt(task_id):
    """Generate voice from SRT timeline (prioritizing edited timeline)"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json() or {}
    voice_speed = data.get('voice_speed', 1.0)
    voice_language = data.get('voice_language', 'vi')
    voice_type = data.get('voice_type', 'female')
    use_original = data.get('use_original', False)
    use_timeline = data.get('use_timeline', False)
    timeline_segments = data.get('segments', [])

    # Check for available subtitle sources (priority order)
    segments = None
    source_type = None
    
    # 1. First priority: Use timeline segments from frontend
    if use_timeline and timeline_segments:
        segments = timeline_segments
        source_type = "frontend timeline"
        print(f"🎯 Using FRONTEND TIMELINE for TTS generation ({len(segments)} segments)")
    
    # 2. Second priority: Use edited timeline from timeline editor
    elif 'edited_timeline' in processing_status[task_id]:
        segments = processing_status[task_id]['edited_timeline']['segments']
        source_type = "edited timeline"
        print(f"🎯 Using EDITED TIMELINE for TTS generation ({len(segments)} segments)")
    
    # 3. Third priority: Use uploaded SRT
    elif 'uploaded_srt' in processing_status[task_id]:
        segments = processing_status[task_id]['uploaded_srt']['segments']
        source_type = "uploaded SRT"
        print(f"📁 Using uploaded SRT for TTS generation ({len(segments)} segments)")
    
    # 4. Fourth priority: Use generated SRT
    elif 'srt_path' in processing_status[task_id]:
        try:
            with open(processing_status[task_id]['srt_path'], 'r', encoding='utf-8') as f:
                srt_content = f.read()
            segments = parse_srt_content(srt_content)
            source_type = "generated SRT"
            print(f"🤖 Using generated SRT for TTS generation ({len(segments)} segments)")
        except Exception as e:
            print(f"❌ Error reading generated SRT: {e}")
    
    if not segments:
        return jsonify({'error': 'No subtitle data available. Please upload SRT or generate subtitles first.'}), 400
    
    def process_tts():
        try:
            processing_status[task_id]['voice_status'] = 'processing'
            processing_status[task_id]['voice_progress'] = 10
            processing_status[task_id]['status'] = 'processing_voice'
            processing_status[task_id]['progress'] = 10
            
            print(f"🎤 Generating TTS from {source_type} - {len(segments)} segments")
            print(f"🗣️ Language: {voice_language}, Voice: {voice_type}")
            
            # Create complete audio timeline from segments
            final_audio_path = create_tts_from_srt_timeline(
                task_id, segments, voice_language, voice_type, processing_status, voice_speed
            )
            
            if final_audio_path:
                # Save voice info
                processing_status[task_id].update({
                    'voice_status': 'completed',
                    'voice_progress': 100,
                    'status': 'voice_completed',
                    'progress': 100,
                    'voice_path': final_audio_path,
                    'voice_language': voice_language,
                    'voice_type': voice_type,
                    'voice_source': source_type,
                    'total_segments': len(segments)
                })
                print(f"🎉 TTS timeline generated from {source_type}: {final_audio_path}")
            else:
                processing_status[task_id]['voice_status'] = 'error'
                processing_status[task_id]['voice_error'] = f'Failed to generate TTS from {source_type}'
                processing_status[task_id]['status'] = 'error'
                processing_status[task_id]['error'] = f'Failed to generate TTS from {source_type}'
                print(f"❌ Failed to generate TTS from {source_type}")
            
        except Exception as e:
            processing_status[task_id]['voice_status'] = 'error'
            processing_status[task_id]['voice_error'] = str(e)
            processing_status[task_id]['status'] = 'error'
            processing_status[task_id]['error'] = f'TTS generation error: {str(e)}'
            print(f"❌ Error in voice generation: {e}")
    
    # Start processing in background
    thread = threading.Thread(target=process_tts)
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'message': f'Voice generation started from {source_type}',
        'source_type': source_type,
        'voice_language': voice_language,
        'voice_type': voice_type,
        'total_segments': len(segments)
    })

@app.route('/api/update_subtitle_timing/<task_id>', methods=['POST'])
def update_subtitle_timing(task_id):
    """Update subtitle timing from timeline editor"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json()
    if not data or 'segments' not in data:
        return jsonify({'error': 'No segments data provided'}), 400
    
    try:
        # Update segments with new timing
        updated_segments = data['segments']
        
        # Validate and update
        for segment in updated_segments:
            if not all(key in segment for key in ['index', 'start', 'end', 'text']):
                return jsonify({'error': 'Invalid segment format'}), 400
        
        # Sort segments by start time for proper timeline
        updated_segments.sort(key=lambda x: x['start'])
        
        # Re-index segments after sorting
        for i, segment in enumerate(updated_segments):
            segment['index'] = i
        
        # Create new SRT content from edited timeline
        srt_content = create_srt_content(updated_segments)
        
        # Save updated SRT
        srt_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_edited_timeline.srt")
        with open(srt_path, 'w', encoding='utf-8') as f:
            f.write(srt_content)
        
        # Store edited timeline segments (this is the key change!)
        processing_status[task_id]['edited_timeline'] = {
            'segments': updated_segments,
            'content': srt_content,
            'last_updated': time.time()
        }
        
        # Update other related data
        if 'uploaded_srt' in processing_status[task_id]:
            processing_status[task_id]['uploaded_srt']['segments'] = updated_segments
            processing_status[task_id]['uploaded_srt']['content'] = srt_content
        
        processing_status[task_id]['edited_srt_path'] = srt_path
        
        print(f"💾 Saved edited timeline with {len(updated_segments)} segments for task {task_id}")
        
        return jsonify({
            'message': 'Timeline updated successfully',
            'segments': updated_segments,
            'total_segments': len(updated_segments)
        })
        
    except Exception as e:
        print(f"❌ Error updating timeline: {e}")
        return jsonify({'error': f'Error updating timeline: {str(e)}'}), 400

@app.route('/api/status/<task_id>')
def get_status(task_id):
    """Get processing status"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    return jsonify(processing_status[task_id])

@app.route('/api/create_video_with_voice/<task_id>', methods=['POST'])
def create_video_with_voice(task_id):
    """Combined function: Generate voice and create final video in one step"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json() or {}
    
    # Voice settings
    voice_speed = data.get('voice_speed', 1.0)
    voice_language = data.get('voice_language', 'vi')
    voice_type = data.get('voice_type', 'female')
    use_timeline = data.get('use_timeline', False)
    use_original = data.get('use_original', False)
    timeline_segments = data.get('segments', [])
    
    # Audio mixing settings
    audio_settings = data.get('audio_settings', {})
    keep_original_audio = audio_settings.get('keep_original_audio', True)
    original_volume = audio_settings.get('original_volume', 30)
    voice_volume = audio_settings.get('voice_volume', 100)
    
    # Video settings
    subtitle_settings = data.get('subtitle_settings', {})
    
    # Determine subtitle source
    segments = None
    source_type = None
    
    if use_timeline and timeline_segments:
        segments = timeline_segments
        source_type = "frontend timeline"
        print(f"🎯 Using FRONTEND TIMELINE for combined processing ({len(segments)} segments)")
    elif 'edited_timeline' in processing_status[task_id]:
        segments = processing_status[task_id]['edited_timeline']['segments']
        source_type = "edited timeline"
        print(f"🎯 Using EDITED TIMELINE for combined processing ({len(segments)} segments)")
    elif 'uploaded_srt' in processing_status[task_id]:
        segments = processing_status[task_id]['uploaded_srt']['segments']
        source_type = "uploaded SRT"
        print(f"📁 Using uploaded SRT for combined processing ({len(segments)} segments)")
    elif 'srt_path' in processing_status[task_id]:
        try:
            with open(processing_status[task_id]['srt_path'], 'r', encoding='utf-8') as f:
                srt_content = f.read()
            segments = parse_srt_content(srt_content)
            source_type = "generated SRT"
            print(f"🤖 Using generated SRT for combined processing ({len(segments)} segments)")
        except Exception as e:
            print(f"❌ Error reading generated SRT: {e}")
    
    if not segments:
        return jsonify({'error': 'No subtitle data available. Please upload SRT or generate subtitles first.'}), 400
    
    def process_combined():
        try:
            print(f"🚀 Starting combined voice + video creation from {source_type}")
            
            # Phase 1: Generate TTS
            processing_status[task_id].update({
                'status': 'processing_voice',
                'progress': 10,
                'voice_status': 'processing',
                'voice_progress': 10,
                'message': f'Tạo lồng tiếng từ {source_type}...'
            })
            
            print(f"🎤 Phase 1: Generating TTS from {source_type} - {len(segments)} segments")
            print(f"🎵 Speech settings: Speed={voice_speed}x, Language={voice_language}, Voice={voice_type}")
            
            final_audio_path = create_tts_from_srt_timeline(
                task_id, segments, voice_language, voice_type, processing_status, voice_speed
            )
            
            if not final_audio_path:
                raise Exception(f"Failed to generate TTS from {source_type}")
            
            print(f"✅ Phase 1 complete: TTS generated at {final_audio_path}")
            
            # Phase 2: Create final video
            processing_status[task_id].update({
                'status': 'creating_final_video',
                'progress': 60,
                'voice_status': 'completed',
                'voice_progress': 100,
                'voice_path': final_audio_path,
                'voice_language': voice_language,
                'voice_type': voice_type,
                'voice_source': source_type,
                'total_segments': len(segments),
                'message': 'Tạo video cuối cùng với lồng tiếng...'
            })
            
            print(f"🎬 Phase 2: Creating final video with TTS")
            
            video_path = processing_status[task_id]['file_path']
            final_video_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_final_video.mp4")
            
            # Determine SRT path for subtitles
            srt_path = None
            subtitle_source = None
            
            if 'uploaded_srt' in processing_status[task_id]:
                # Save uploaded SRT content to a file
                temp_srt_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_final_uploaded_subtitles.srt")
                with open(temp_srt_path, 'w', encoding='utf-8') as f:
                    f.write(processing_status[task_id]['uploaded_srt']['content'])
                srt_path = temp_srt_path
                subtitle_source = "uploaded SRT"
                print(f"📁 Using uploaded SRT for final video subtitles")
            elif 'srt_path' in processing_status[task_id]:
                srt_path = processing_status[task_id]['srt_path']
                subtitle_source = "generated SRT"
                print(f"🤖 Using generated SRT for final video subtitles")
            
            processing_status[task_id]['progress'] = 80
            
            # Build FFmpeg command with audio mixing
            print(f"🎵 Audio settings: keep_original={keep_original_audio}, original_vol={original_volume}%, voice_vol={voice_volume}%")
            
            # FIXED: Build complete command with proper input order
            cmd = [
                'ffmpeg',
                '-i', video_path,      # Input 0: Original video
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
                print(f"⚠️ No subtitles added - SRT path: {srt_path}, exists: {os.path.exists(srt_path) if srt_path else 'N/A'}")
            
            cmd.extend([
                '-c:v', 'libx264',
                '-c:a', 'aac',
                '-preset', 'medium',
                '-crf', '23',
                final_video_path, '-y'
            ])
            
            processing_status[task_id]['progress'] = 90
            
            print(f"🎬 Creating final video with command: {' '.join(cmd[:10])}...")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                processing_status[task_id].update({
                    'status': 'final_video_completed',
                    'progress': 100,
                    'final_status': 'completed',
                    'final_progress': 100,
                    'final_video_path': final_video_path,
                    'subtitle_source_used': subtitle_source,
                    'message': f'Video hoàn chỉnh với lồng tiếng {voice_language} đã sẵn sàng!'
                })
                print(f"🎉 Combined process complete: {final_video_path}")
            else:
                print(f"❌ FFmpeg failed with subtitles, trying without subtitles...")
                print(f"Error: {result.stderr}")
                
                # Fallback: Create video with proper input order
                cmd_no_subs = [
                    'ffmpeg',
                    '-i', video_path,      # Input 0: Original video
                    '-i', final_audio_path # Input 1: TTS audio timeline
                ]
                
                # Add SRT as input FIRST in fallback too
                fallback_subtitle_added = False
                if srt_path and os.path.exists(srt_path):
                    cmd_no_subs.extend(['-i', srt_path])  # Input 2: SRT
                    fallback_subtitle_added = True
                    print(f"📝 Added subtitles to fallback as input 2")
                
                # Apply same audio mixing for fallback
                if keep_original_audio and original_volume > 0:
                    original_vol_filter = original_volume / 100.0
                    voice_vol_filter = voice_volume / 100.0
                    audio_filter = f'[0:a]volume={original_vol_filter}[orig];[1:a]volume={voice_vol_filter}[voice];[orig][voice]amix=inputs=2:duration=longest[audio]'
                    
                    cmd_no_subs.extend([
                        '-filter_complex', audio_filter,
                        '-map', '0:v',
                        '-map', '[audio]'
                    ])
                else:
                    voice_vol_filter = voice_volume / 100.0
                    cmd_no_subs.extend([
                        '-filter_complex', f'[1:a]volume={voice_vol_filter}[audio]',
                        '-map', '0:v',
                        '-map', '[audio]'
                    ])
                
                # Add subtitle mapping if available
                if fallback_subtitle_added:
                    cmd_no_subs.extend(['-map', '2:s'])   # Map subtitle stream
                    cmd_no_subs.extend(['-c:s', 'mov_text'])  # Subtitle codec
                    print(f"📝 Added subtitle mapping to fallback")
                
                cmd_no_subs.extend([
                    '-c:v', 'libx264',
                    '-c:a', 'aac',
                    '-preset', 'medium',
                    '-crf', '23',
                    final_video_path, '-y'
                ])
                
                print(f"🔄 Retrying without subtitles...")
                result_no_subs = subprocess.run(cmd_no_subs, capture_output=True, text=True)
                
                if result_no_subs.returncode == 0:
                    processing_status[task_id].update({
                        'status': 'final_video_completed',
                        'progress': 100,
                        'final_status': 'completed',
                        'final_progress': 100,
                        'final_video_path': final_video_path,
                        'subtitle_source_used': None,
                        'warning': 'Video created without subtitles due to path issue',
                        'message': f'Video hoàn chỉnh với lồng tiếng {voice_language} (không có phụ đề)'
                    })
                    print(f"🎉 Video created without subtitles: {final_video_path}")
                else:
                    raise Exception(f"FFmpeg error (no subtitles): {result_no_subs.stderr}")
                
        except Exception as e:
            error_msg = str(e)
            processing_status[task_id].update({
                'status': 'error',
                'error': error_msg,
                'voice_status': 'error',
                'voice_error': error_msg,
                'final_status': 'error',
                'final_error': error_msg,
                'message': f'Lỗi: {error_msg}'
            })
            print(f"❌ Error in combined processing: {e}")
    
    # Start processing in background
    thread = threading.Thread(target=process_combined)
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'message': f'Combined voice + video creation started from {source_type}',
        'source_type': source_type,
        'voice_language': voice_language,
        'voice_type': voice_type,
        'total_segments': len(segments)
    })

@app.route('/api/create_final_video/<task_id>', methods=['POST'])
def create_final_video(task_id):
    """Create final video (for advanced users - requires voice to be generated first)"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    # Check for TTS audio
    voice_path = processing_status[task_id].get('voice_path')
    if not voice_path or not os.path.exists(voice_path):
        return jsonify({'error': 'No TTS audio found. Please generate voice first or use "Create Video with Voice" button.'}), 400
    
    data = request.get_json() or {}
    subtitle_settings = data.get('subtitle_settings', {})
    
    def process_final_video():
        try:
            processing_status[task_id]['final_status'] = 'processing'
            processing_status[task_id]['final_progress'] = 10
            processing_status[task_id]['status'] = 'creating_final_video'
            processing_status[task_id]['progress'] = 10
            
            video_path = processing_status[task_id]['file_path']
            final_video_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_final_video.mp4")
            
            # Determine SRT path
            srt_path = None
            if 'uploaded_srt' in processing_status[task_id]:
                temp_srt_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_final_uploaded_subtitles.srt")
                with open(temp_srt_path, 'w', encoding='utf-8') as f:
                    f.write(processing_status[task_id]['uploaded_srt']['content'])
                srt_path = temp_srt_path
            elif 'srt_path' in processing_status[task_id]:
                srt_path = processing_status[task_id]['srt_path']
            
            processing_status[task_id]['final_progress'] = 50
            
            # FFmpeg command
            cmd = [
                'ffmpeg', '-i', video_path, '-i', voice_path,
                '-map', '0:v', '-map', '1:a',
                '-c:v', 'libx264', '-c:a', 'aac',
                '-preset', 'medium', '-crf', '23'
            ]
            
            if srt_path and os.path.exists(srt_path):
                print(f"🔍 Advanced mode - SRT path: {srt_path}")
                # Use input method for subtitles (more reliable)
                cmd.extend(['-i', srt_path])      # Input 2: SRT
                cmd.extend(['-map', '2:s'])       # Map subtitle stream  
                cmd.extend(['-c:s', 'mov_text'])  # Subtitle codec
                print(f"📝 Advanced mode: Added SRT as input stream")
            
            cmd.extend([final_video_path, '-y'])
            
            processing_status[task_id]['final_progress'] = 80
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                processing_status[task_id].update({
                    'final_status': 'completed',
                    'final_progress': 100,
                    'status': 'final_video_completed',
                    'progress': 100,
                    'final_video_path': final_video_path
                })
            else:
                raise Exception(f"FFmpeg error: {result.stderr}")
                
        except Exception as e:
            processing_status[task_id]['final_status'] = 'error'
            processing_status[task_id]['final_error'] = str(e)
            processing_status[task_id]['status'] = 'error'
            processing_status[task_id]['error'] = str(e)
    
    thread = threading.Thread(target=process_final_video)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': 'Final video creation started'})

@app.route('/api/download/<task_id>/<file_type>')
def download_file(task_id, file_type):
    """Download generated files"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    status = processing_status[task_id]
    
    # Check if request wants text content instead of file download
    as_text = request.args.get('as_text', 'false').lower() == 'true'
    
    if file_type == 'srt':
        if 'srt_path' in status and os.path.exists(status['srt_path']):
            if as_text:
                # Return SRT content as text for parsing
                try:
                    with open(status['srt_path'], 'r', encoding='utf-8') as f:
                        content = f.read()
                    return content, 200, {'Content-Type': 'text/plain; charset=utf-8'}
                except Exception as e:
                    return jsonify({'error': f'Error reading SRT file: {str(e)}'}), 500
            else:
                return send_file(status['srt_path'], as_attachment=True, 
                               download_name=f"subtitles_{task_id}.srt")
    elif file_type == 'final':
        if 'final_video_path' in status and os.path.exists(status['final_video_path']):
            return send_file(status['final_video_path'], as_attachment=True,
                           download_name=f"final_video_{task_id}.mp4")
    elif file_type == 'voice':
        if 'voice_path' in status and os.path.exists(status['voice_path']):
            return send_file(status['voice_path'], as_attachment=True,
                           download_name=f"voice_timeline_{task_id}.wav")
    
    return jsonify({'error': 'File not available'}), 404

@app.route('/api/gpu_status')
def gpu_status():
    """Get GPU status information"""
    cuda_available = torch.cuda.is_available()
    gpu_info = {
        'cuda_available': cuda_available,
        'gpu_count': torch.cuda.device_count() if cuda_available else 0
    }
    
    if cuda_available:
        gpu_info['gpu_name'] = torch.cuda.get_device_name(0)
        gpu_info['gpu_memory'] = f"{torch.cuda.get_device_properties(0).total_memory // 1024**3}GB"
    
    return jsonify(gpu_info)

@app.route('/api/cleanup', methods=['POST'])
def manual_cleanup():
    """Manual cleanup endpoint"""
    try:
        cleaned_count, freed_space = cleanup_old_files(max_age_hours=1)  # Clean files older than 1 hour
        
        return jsonify({
            'success': True,
            'cleaned_files': cleaned_count,
            'freed_space_mb': freed_space // 1024 // 1024,
            'message': f'Cleaned {cleaned_count} files, freed {freed_space//1024//1024}MB'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    print("Starting AI Video Editor with Real TTS...")
    
    # Automatic cleanup on startup
    print("🧹 Cleaning up old files on startup...")
    cleaned_count, freed_space = cleanup_old_files(max_age_hours=6)  # Clean files older than 6 hours
    if cleaned_count > 0:
        print(f"✅ Startup cleanup: {cleaned_count} files removed, {freed_space//1024//1024}MB freed")
    
    # Check available disk space
    try:
        total, used, free = shutil.disk_usage(app.config['UPLOAD_FOLDER'])
        free_gb = free // 1024 // 1024 // 1024
        print(f"💾 Available disk space: {free_gb}GB")
        
        if free_gb < 1:  # Less than 1GB
            print("⚠️ WARNING: Low disk space! Consider cleaning up files.")
    except Exception as e:
        print(f"⚠️ Could not check disk space: {e}")
    
    # Check TTS availability
    try:
        import edge_tts
        print("✅ TTS: Edge TTS Available (Supports 50+ languages)")
    except ImportError:
        print("❌ TTS: Edge TTS not available - install with: pip install edge-tts")
    
    # Check GPU
    if torch.cuda.is_available():
        print(f"🚀 Device: cuda")
    else:
        print("🚀 Device: cpu")
    
    app.run(host='0.0.0.0', port=5000, debug=True) 