#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vietnamese TTS Generator from SRT
Tạo lồng tiếng Tiếng Việt từ file SRT

Usage:
    python vietnamese_tts_generator.py
"""

import os
import re
import subprocess
import asyncio
import tempfile
from datetime import timedelta
import edge_tts

class VietnameseTTSGenerator:
    def __init__(self):
        self.vietnamese_voices = {
            'female': 'vi-VN-HoaiMyNeural',
            'male': 'vi-VN-NamMinhNeural'
        }
        
    def parse_srt_time(self, time_str):
        """Parse SRT timestamp to seconds"""
        # Format: 00:00:01,000
        time_str = time_str.replace(',', '.')
        parts = time_str.split(':')
        hours = int(parts[0])
        minutes = int(parts[1])
        seconds = float(parts[2])
        return hours * 3600 + minutes * 60 + seconds
    
    def parse_srt_content(self, srt_content):
        """Parse SRT content into segments"""
        print(f"🔍 Parsing SRT content ({len(srt_content)} characters)")
        
        # Normalize line endings
        normalized_content = srt_content.replace('\r\n', '\n').replace('\r', '\n')
        
        # Split into blocks
        blocks = normalized_content.strip().split('\n\n')
        segments = []
        
        for block in blocks:
            if not block.strip():
                continue
                
            lines = block.strip().split('\n')
            if len(lines) >= 3:
                try:
                    # Parse index
                    index = int(lines[0])
                    
                    # Parse timestamp
                    timestamp_line = lines[1]
                    if ' --> ' in timestamp_line:
                        start_str, end_str = timestamp_line.split(' --> ')
                        start_time = self.parse_srt_time(start_str.strip())
                        end_time = self.parse_srt_time(end_str.strip())
                        
                        # Get text (can be multiple lines)
                        text_lines = lines[2:]
                        text = ' '.join(text_lines).strip()
                        
                        # Clean text for TTS
                        cleaned_text = self.clean_text_for_tts(text)
                        
                        if cleaned_text and len(cleaned_text.strip()) > 0:
                            segments.append({
                                'index': index,
                                'start': start_time,
                                'end': end_time,
                                'duration': end_time - start_time,
                                'original_text': text,
                                'cleaned_text': cleaned_text
                            })
                            print(f"✅ Segment {index}: {start_time:.3f}s-{end_time:.3f}s '{cleaned_text[:30]}...'")
                        else:
                            print(f"⚠️ Skipped segment {index}: empty text after cleaning")
                            
                except Exception as e:
                    print(f"❌ Error parsing block: {e}")
                    continue
        
        print(f"📊 Total segments parsed: {len(segments)}")
        return segments
    
    def clean_text_for_tts(self, text):
        """Clean text for TTS while preserving Vietnamese content"""
        # Remove HTML tags
        text = re.sub(r'<[^>]*>', '', text)
        
        # Remove SRT formatting
        text = re.sub(r'\[\d{2}:\d{2}[:\d,]*\]', '', text)
        text = re.sub(r'\(\d{2}:\d{2}[:\d,]*\)', '', text)
        text = re.sub(r'\b\d{2}:\d{2}:\d{2}[,.]\d{3}\b', '', text)
        text = re.sub(r'-->', '', text)
        
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        return text
    
    async def create_tts_audio(self, text, output_path, voice='vi-VN-HoaiMyNeural', rate='+0%'):
        """Create TTS audio using Edge TTS"""
        try:
            print(f"🗣️ Generating TTS: '{text[:50]}...' -> {os.path.basename(output_path)}")
            
            communicate = edge_tts.Communicate(text, voice, rate=rate)
            await communicate.save(output_path)
            
            if os.path.exists(output_path):
                size = os.path.getsize(output_path)
                print(f"✅ TTS created: {size} bytes")
                return True
            else:
                print(f"❌ TTS file not created")
                return False
                
        except Exception as e:
            print(f"❌ TTS generation failed: {e}")
            return False
    
    def adjust_audio_duration(self, input_path, output_path, target_duration):
        """Adjust audio duration to match segment timing"""
        try:
            # Get current duration
            probe_cmd = [
                'ffprobe', '-v', 'quiet', '-show_entries', 
                'format=duration', '-of', 'csv=p=0', input_path
            ]
            result = subprocess.run(probe_cmd, capture_output=True, text=True, timeout=10)
            current_duration = float(result.stdout.strip())
            
            print(f"🔧 Duration adjustment: {current_duration:.3f}s -> {target_duration:.3f}s")
            
            if abs(current_duration - target_duration) < 0.1:
                # Duration is close enough, just copy
                subprocess.run(['cp', input_path, output_path] if os.name != 'nt' 
                             else ['copy', input_path, output_path], shell=True)
                return True
            
            if current_duration > target_duration:
                # Trim audio
                cmd = [
                    'ffmpeg', '-i', input_path, '-t', str(target_duration),
                    '-ar', '22050', '-ac', '1', '-acodec', 'pcm_s16le',
                    output_path, '-y', '-loglevel', 'quiet'
                ]
            else:
                # Pad with silence
                silence_duration = target_duration - current_duration
                cmd = [
                    'ffmpeg', '-i', input_path,
                    '-f', 'lavfi', '-i', f'anullsrc=duration={silence_duration}:sample_rate=22050:channel_layout=mono',
                    '-filter_complex', '[0:a][1:a]concat=n=2:v=0:a=1[out]',
                    '-map', '[out]', '-ar', '22050', '-ac', '1', '-acodec', 'pcm_s16le',
                    output_path, '-y', '-loglevel', 'quiet'
                ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            return result.returncode == 0
            
        except Exception as e:
            print(f"❌ Duration adjustment failed: {e}")
            return False
    
    def create_timeline_audio(self, segment_files, output_path, total_duration):
        """Create final timeline audio with proper positioning"""
        try:
            print(f"🎵 Creating timeline audio with {len(segment_files)} segments")
            print(f"📏 Total duration: {total_duration:.2f}s")
            
            if len(segment_files) == 1:
                # Single segment - position it correctly
                segment = segment_files[0]
                cmd = [
                    'ffmpeg', '-i', segment['file'],
                    '-filter_complex', 
                    f'[0:a]adelay={int(segment["start"] * 1000)}|{int(segment["start"] * 1000)},'
                    f'apad=whole_dur={total_duration}[out]',
                    '-map', '[out]', '-ar', '22050', '-ac', '1', '-acodec', 'pcm_s16le',
                    output_path, '-y', '-loglevel', 'quiet'
                ]
            else:
                # Multiple segments - mix them
                inputs = []
                filters = []
                
                for i, segment in enumerate(segment_files):
                    inputs.extend(['-i', segment['file']])
                    delay_ms = int(segment['start'] * 1000)
                    filters.append(f'[{i}:a]adelay={delay_ms}|{delay_ms}[a{i}]')
                
                # Create mixing filter
                mix_inputs = ''.join([f'[a{i}]' for i in range(len(segment_files))])
                filters.append(f'{mix_inputs}amix=inputs={len(segment_files)}:duration=longest[mixed]')
                filters.append(f'[mixed]apad=whole_dur={total_duration}[out]')
                
                cmd = ['ffmpeg'] + inputs + [
                    '-filter_complex', ';'.join(filters),
                    '-map', '[out]', '-ar', '22050', '-ac', '1', '-acodec', 'pcm_s16le',
                    output_path, '-y', '-loglevel', 'quiet'
                ]
            
            print(f"🔧 FFmpeg command ready with {len(cmd)} parts")
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                size = os.path.getsize(output_path)
                print(f"✅ Timeline audio created: {size:,} bytes")
                return True
            else:
                print(f"❌ FFmpeg failed: {result.stderr}")
                return False
                
        except Exception as e:
            print(f"❌ Timeline creation failed: {e}")
            return False
    
    async def generate_vietnamese_tts(self, srt_content, output_dir="outputs", voice_type="female", speech_rate=0):
        """Main function to generate Vietnamese TTS from SRT"""
        print("🚀 Starting Vietnamese TTS Generation")
        print("=" * 50)
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        # Parse SRT content
        segments = self.parse_srt_content(srt_content)
        
        if not segments:
            print("❌ No valid segments found!")
            return None
        
        # Calculate total duration
        total_duration = max(segment['end'] for segment in segments)
        print(f"📊 Timeline duration: {total_duration:.2f}s")
        
        # Select voice
        voice = self.vietnamese_voices.get(voice_type, 'vi-VN-HoaiMyNeural')
        rate = f"{speech_rate:+d}%" if speech_rate != 0 else "+0%"
        print(f"🎤 Using voice: {voice} (rate: {rate})")
        
        # Generate TTS for each segment
        segment_files = []
        temp_dir = tempfile.mkdtemp()
        
        try:
            for i, segment in enumerate(segments):
                print(f"\n📝 Processing segment {segment['index']}/{len(segments)}")
                
                # Create TTS audio
                temp_tts_path = os.path.join(temp_dir, f"segment_{segment['index']}_raw.mp3")
                success = await self.create_tts_audio(
                    segment['cleaned_text'], temp_tts_path, voice, rate
                )
                
                if not success:
                    print(f"⚠️ Failed to create TTS for segment {segment['index']}")
                    continue
                
                # Adjust duration to match segment timing
                temp_adjusted_path = os.path.join(temp_dir, f"segment_{segment['index']}_adjusted.wav")
                if self.adjust_audio_duration(temp_tts_path, temp_adjusted_path, segment['duration']):
                    segment_files.append({
                        'file': temp_adjusted_path,
                        'start': segment['start'],
                        'end': segment['end'],
                        'index': segment['index']
                    })
                    print(f"✅ Segment {segment['index']} prepared")
                else:
                    print(f"⚠️ Failed to adjust duration for segment {segment['index']}")
            
            if not segment_files:
                print("❌ No segments could be processed!")
                return None
            
            # Create final timeline audio
            print(f"\n🎵 Creating final timeline with {len(segment_files)} segments...")
            final_output_path = os.path.join(output_dir, "vietnamese_voice_timeline.wav")
            
            if self.create_timeline_audio(segment_files, final_output_path, total_duration):
                final_size = os.path.getsize(final_output_path)
                print(f"\n🎉 SUCCESS! Vietnamese TTS generated:")
                print(f"📁 File: {final_output_path}")
                print(f"📏 Size: {final_size:,} bytes")
                print(f"⏱️ Duration: {total_duration:.2f}s")
                print(f"🎬 Segments: {len(segment_files)}")
                return final_output_path
            else:
                print("❌ Failed to create final timeline audio")
                return None
                
        finally:
            # Cleanup temporary files
            import shutil
            try:
                shutil.rmtree(temp_dir)
                print("🧹 Temporary files cleaned up")
            except:
                pass

# Main execution
async def main():
    # Load SRT from file
    srt_file_path = r"d:\videoMMO\subVn\demo - Copy.srt"
    
    try:
        print(f"📁 Reading SRT file: {srt_file_path}")
        with open(srt_file_path, 'r', encoding='utf-8') as f:
            srt_content = f.read()
        print(f"✅ SRT file loaded successfully ({len(srt_content)} characters)")
    except Exception as e:
        print(f"❌ Error reading SRT file: {e}")
        return
    
    # Create TTS generator
    generator = VietnameseTTSGenerator()
    
    # Generate Vietnamese TTS
    print("🇻🇳 Vietnamese TTS Generator - From File")
    print("=" * 50)
    
    result = await generator.generate_vietnamese_tts(
        srt_content=srt_content,
        output_dir="outputs",
        voice_type="female",  # or "male"
        speech_rate=0  # -50 to +100
    )
    
    if result:
        print(f"\n🎉 TTS generation completed successfully!")
        print(f"📁 Output file: {result}")
        
        # Show file info
        import os
        file_size = os.path.getsize(result)
        print(f"📏 File size: {file_size:,} bytes")
        print(f"📂 Full path: {os.path.abspath(result)}")
    else:
        print(f"\n❌ TTS generation failed!")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Generation cancelled by user")
    except Exception as e:
        print(f"\n❌ Error: {e}") 