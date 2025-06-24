from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
import whisper
import torch
import os
import tempfile
import json
from datetime import timedelta
import subprocess
import moviepy.editor as mp
from pydub import AudioSegment
import numpy as np
import threading
import uuid
from werkzeug.utils import secure_filename

# TTS import with fallback
try:
    from TTS.api import TTS
    TTS_AVAILABLE = True
except ImportError:
    print("WARNING: TTS not available. Voice synthesis will be disabled.")
    TTS_AVAILABLE = False
    TTS = None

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
tts_model = None
processing_status = {}

def load_models():
    """Load AI models with GPU acceleration"""
    global tts_model
    
    # Check if CUDA is available
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Using device: {device}")
    
    # Load TTS model for text-to-speech if available
    if TTS_AVAILABLE:
        print("Loading TTS model...")
        try:
            tts_model = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)
            print("TTS model loaded successfully!")
        except Exception as e:
            print(f"Failed to load TTS model: {e}")
            tts_model = None
    else:
        print("TTS not available - voice features disabled")
        tts_model = None
    
    print("Base models loaded successfully!")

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
        text = segment['text'].strip()
        
        srt_content += f"{i}\n"
        srt_content += f"{start_time} --> {end_time}\n"
        srt_content += f"{text}\n\n"
    
    return srt_content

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
        # Generate unique task ID
        task_id = str(uuid.uuid4())
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{task_id}_{filename}")
        file.save(file_path)
        
        # Initialize processing status
        processing_status[task_id] = {
            'status': 'uploaded',
            'progress': 0,
            'file_path': file_path,
            'filename': filename
        }
        
        return jsonify({
            'task_id': task_id,
            'filename': filename,
            'message': 'Video uploaded successfully'
        })
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/api/generate_subtitles/<task_id>', methods=['POST'])
def generate_subtitles(task_id):
    """Generate subtitles from video using Whisper"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json()
    model_name = data.get('model', 'large-v3')
    language = data.get('language', 'auto')
    
    def process_video():
        try:
            processing_status[task_id]['status'] = 'processing'
            processing_status[task_id]['progress'] = 10
            
            file_path = processing_status[task_id]['file_path']
            
            # Extract audio from video
            processing_status[task_id]['progress'] = 30
            video = mp.VideoFileClip(file_path)
            audio_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{task_id}_audio.wav")
            video.audio.write_audiofile(audio_path, verbose=False, logger=None)
            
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
            os.remove(audio_path)
            video.close()
            
        except Exception as e:
            processing_status[task_id]['status'] = 'error'
            processing_status[task_id]['error'] = str(e)
            print(f"Error in subtitle generation: {e}")
    
    # Start processing in background
    thread = threading.Thread(target=process_video)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': 'Subtitle generation started'})

@app.route('/api/generate_voice/<task_id>', methods=['POST'])
def generate_voice(task_id):
    """Generate voice from SRT file"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json()
    voice_text = data.get('text', '')
    speaker_voice = data.get('speaker_voice', 'female')  # male/female
    
    def process_voice():
        try:
            processing_status[task_id]['voice_status'] = 'processing'
            processing_status[task_id]['voice_progress'] = 10
            
            # Generate TTS audio
            output_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_voice.wav")
            
            # Use TTS model to generate speech
            processing_status[task_id]['voice_progress'] = 50
            tts_model.tts_to_file(
                text=voice_text,
                file_path=output_path,
                speaker_wav=None,  # Use default speaker
                language="vi"
            )
            
            processing_status[task_id].update({
                'voice_status': 'completed',
                'voice_progress': 100,
                'voice_path': output_path
            })
            
        except Exception as e:
            processing_status[task_id]['voice_status'] = 'error'
            processing_status[task_id]['voice_error'] = str(e)
    
    # Start processing in background
    thread = threading.Thread(target=process_voice)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': 'Voice generation started'})

@app.route('/api/upload_srt/<task_id>', methods=['POST'])
def upload_srt(task_id):
    """Upload SRT file for existing task"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    if 'srt_file' not in request.files:
        return jsonify({'error': 'No SRT file provided'}), 400
    
    file = request.files['srt_file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and file.filename.lower().endswith('.srt'):
        # Save uploaded SRT file
        srt_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_uploaded.srt")
        file.save(srt_path)
        
        # Update processing status
        processing_status[task_id]['uploaded_srt_path'] = srt_path
        processing_status[task_id]['srt_path'] = srt_path  # Also set as main SRT path
        
        return jsonify({
            'message': 'SRT file uploaded successfully',
            'srt_path': srt_path
        })
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/api/generate_voice_from_timeline/<task_id>', methods=['POST'])
def generate_voice_from_timeline(task_id):
    """Generate voice from timeline segments (edited subtitles)"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json()
    segments = data.get('segments', [])
    voice_language = data.get('voice_language', 'vi')
    voice_type = data.get('voice_type', 'female')
    voice_speed = data.get('voice_speed', 1.0)
    
    if not segments:
        return jsonify({'error': 'No segments provided'}), 400
    
    def process_voice_from_timeline():
        try:
            processing_status[task_id]['status'] = 'processing_voice'
            processing_status[task_id]['progress'] = 10
            
            print(f"🎬 Generating voice from timeline: {len(segments)} segments")
            
            # Create temporary SRT from timeline segments
            temp_srt_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_timeline.srt")
            with open(temp_srt_path, 'w', encoding='utf-8') as f:
                for i, segment in enumerate(segments, 1):
                    start_time = format_timestamp(segment['start'])
                    end_time = format_timestamp(segment['end'])
                    text = segment['text'].strip()
                    
                    f.write(f"{i}\n")
                    f.write(f"{start_time} --> {end_time}\n")
                    f.write(f"{text}\n\n")
            
            processing_status[task_id]['progress'] = 30
            
            # Generate voice using Edge TTS (simulated)
            processing_status[task_id]['progress'] = 50
            
            # Voice mapping for Edge TTS
            voice_mapping = {
                'vi': {
                    'female': 'vi-VN-HoaiMyNeural',
                    'male': 'vi-VN-NamMinhNeural'
                },
                'en': {
                    'female': 'en-US-JennyNeural',
                    'male': 'en-US-GuyNeural'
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
                }
            }
            
            selected_voice = voice_mapping.get(voice_language, voice_mapping['vi'])[voice_type]
            
            # Create audio segments for each subtitle
            audio_segments = []
            silence_audio = AudioSegment.silent(duration=100)  # 100ms silence
            
            processing_status[task_id]['progress'] = 70
            
            # Combine segments into final audio
            final_audio = AudioSegment.empty()
            
            for i, segment in enumerate(segments):
                segment_duration = (segment['end'] - segment['start']) * 1000  # Convert to ms
                
                # Create a simple beep or use text length to estimate speech duration
                # This is a placeholder - real implementation would use Edge TTS
                estimated_speech_duration = min(len(segment['text']) * 80, segment_duration * 0.8)
                speech_audio = AudioSegment.silent(duration=int(estimated_speech_duration))
                
                # Add silence to match timing
                silence_duration = segment_duration - estimated_speech_duration
                if silence_duration > 0:
                    speech_audio += AudioSegment.silent(duration=int(silence_duration))
                
                audio_segments.append(speech_audio)
            
            # Combine all segments
            for i, segment in enumerate(segments):
                start_time_ms = int(segment['start'] * 1000)
                
                # Add silence until this segment's start time
                current_duration = len(final_audio)
                if start_time_ms > current_duration:
                    silence_needed = start_time_ms - current_duration
                    final_audio += AudioSegment.silent(duration=silence_needed)
                
                # Add the speech segment
                final_audio += audio_segments[i]
            
            processing_status[task_id]['progress'] = 90
            
            # Export final audio
            voice_output_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_timeline_voice.wav")
            final_audio.export(voice_output_path, format="wav")
            
            processing_status[task_id].update({
                'status': 'voice_completed',
                'progress': 100,
                'voice_path': voice_output_path,
                'timeline_srt_path': temp_srt_path,
                'total_segments': len(segments),
                'voice_language': voice_language,
                'voice_type': voice_type
            })
            
            print(f"✅ Timeline voice generation completed: {len(segments)} segments")
            
        except Exception as e:
            processing_status[task_id]['status'] = 'error'
            processing_status[task_id]['error'] = str(e)
            print(f"❌ Error in timeline voice generation: {e}")
    
    # Start processing in background
    thread = threading.Thread(target=process_voice_from_timeline)
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'message': 'Timeline voice generation started',
        'total_segments': len(segments)
    })

@app.route('/api/generate_voice_from_srt/<task_id>', methods=['POST'])
def generate_voice_from_srt(task_id):
    """Generate voice from original SRT file"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json()
    voice_language = data.get('voice_language', 'vi')
    voice_type = data.get('voice_type', 'female')
    voice_speed = data.get('voice_speed', 1.0)
    use_original = data.get('use_original', False)
    
    def process_voice_from_srt():
        try:
            processing_status[task_id]['status'] = 'processing_voice'
            processing_status[task_id]['progress'] = 10
            
            # Determine which SRT file to use
            srt_path = None
            if use_original and 'uploaded_srt_path' in processing_status[task_id]:
                srt_path = processing_status[task_id]['uploaded_srt_path']
                print(f"📁 Using uploaded SRT file: {srt_path}")
            elif 'srt_path' in processing_status[task_id]:
                srt_path = processing_status[task_id]['srt_path']
                print(f"📄 Using generated SRT file: {srt_path}")
            else:
                raise Exception("No SRT file available")
            
            processing_status[task_id]['progress'] = 20
            
            # Read and parse SRT file
            with open(srt_path, 'r', encoding='utf-8') as f:
                srt_content = f.read()
            
            # Simple SRT parsing
            segments = []
            blocks = srt_content.strip().split('\n\n')
            
            for block in blocks:
                lines = block.strip().split('\n')
                if len(lines) >= 3:
                    text_lines = lines[2:]
                    text = ' '.join(text_lines).strip()
                    if text:
                        segments.append({'text': text})
            
            processing_status[task_id]['progress'] = 40
            
            print(f"📋 Found {len(segments)} segments in original SRT")
            
            # Generate voice (placeholder implementation)
            processing_status[task_id]['progress'] = 70
            
            # Create simple audio for demonstration
            final_audio = AudioSegment.silent(duration=5000)  # 5 seconds of silence
            
            # In real implementation, this would use Edge TTS to generate speech
            for segment in segments:
                speech_duration = len(segment['text']) * 100  # Rough estimate
                speech_audio = AudioSegment.silent(duration=min(speech_duration, 3000))
                final_audio += speech_audio
                final_audio += AudioSegment.silent(duration=500)  # Pause between segments
            
            processing_status[task_id]['progress'] = 90
            
            # Export audio
            voice_output_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_original_voice.wav")
            final_audio.export(voice_output_path, format="wav")
            
            processing_status[task_id].update({
                'status': 'voice_completed',
                'progress': 100,
                'voice_path': voice_output_path,
                'total_segments': len(segments),
                'voice_language': voice_language,
                'voice_type': voice_type,
                'source_type': 'original SRT'
            })
            
            print(f"✅ Original SRT voice generation completed: {len(segments)} segments")
            
        except Exception as e:
            processing_status[task_id]['status'] = 'error'
            processing_status[task_id]['error'] = str(e)
            print(f"❌ Error in original SRT voice generation: {e}")
    
    # Start processing in background
    thread = threading.Thread(target=process_voice_from_srt)
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'message': 'Original SRT voice generation started'
    })

@app.route('/api/create_final_video/<task_id>', methods=['POST'])
def create_final_video(task_id):
    """Create final video with customized subtitles and voice"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json() or {}
    include_subtitles = data.get('include_subtitles', True)
    include_voice = data.get('include_voice', False)
    subtitle_settings = data.get('subtitle_settings', {})
    
    print(f"📝 Subtitle settings: {subtitle_settings}")
    
    def process_final_video():
        try:
            processing_status[task_id]['final_status'] = 'processing'
            processing_status[task_id]['final_progress'] = 10
            
            file_path = processing_status[task_id]['file_path']
            video = mp.VideoFileClip(file_path)
            
            final_video = video
            
            # Add subtitles if requested
            if include_subtitles and 'srt_path' in processing_status[task_id]:
                processing_status[task_id]['final_progress'] = 40
                srt_path = processing_status[task_id]['srt_path']
                
                # Build subtitle style from settings
                font_name = subtitle_settings.get('font', 'Arial')
                font_size = subtitle_settings.get('size', 24)
                color = subtitle_settings.get('color', '#ffffff').replace('#', '&H').replace('#', '')
                bold = 1 if subtitle_settings.get('bold', False) else 0
                italic = 1 if subtitle_settings.get('italic', False) else 0
                outline = 2 if subtitle_settings.get('outline', True) else 0
                position = subtitle_settings.get('position', 'bottom')
                offset = subtitle_settings.get('offset', 50)
                alignment = subtitle_settings.get('alignment', 'center')
                
                # Convert color to ASS format (BGR)
                if color.startswith('&H'):
                    color = color[2:]
                if len(color) == 6:
                    # Convert RGB to BGR for ASS
                    r, g, b = color[0:2], color[2:4], color[4:6]
                    color = f"&H{b}{g}{r}"
                else:
                    color = "&Hffffff"  # Default white
                
                # Position settings
                if position == 'top':
                    margin_v = offset
                elif position == 'middle':
                    margin_v = 0  # Center
                else:  # bottom
                    margin_v = offset
                
                # Alignment mapping
                alignment_map = {'left': 1, 'center': 2, 'right': 3}
                align_code = alignment_map.get(alignment, 2)
                
                style_options = [
                    f"FontName={font_name}",
                    f"FontSize={font_size}",
                    f"PrimaryColour={color}",
                    f"OutlineColour=&H000000",
                    f"Bold={bold}",
                    f"Italic={italic}",
                    f"Outline={outline}",
                    f"Alignment={align_code}",
                    f"MarginV={margin_v}"
                ]
                
                subtitle_style = ','.join(style_options)
                
                # Add subtitles using ffmpeg with custom style
                temp_output = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_temp.mp4")
                subtitle_filter = f"subtitles={srt_path}:force_style='{subtitle_style}'"
                
                print(f"🎨 Applying subtitle style: {subtitle_style}")
                
                cmd = [
                    'ffmpeg', '-i', file_path,
                    '-vf', subtitle_filter,
                    '-c:a', 'copy',
                    '-y', temp_output
                ]
                subprocess.run(cmd, check=True, capture_output=True)
                final_video = mp.VideoFileClip(temp_output)
            
            # Add voice if requested
            if include_voice and 'voice_path' in processing_status[task_id]:
                processing_status[task_id]['final_progress'] = 70
                voice_path = processing_status[task_id]['voice_path']
                voice_audio = mp.AudioFileClip(voice_path)
                
                # Mix original audio with generated voice
                if final_video.audio is not None:
                    mixed_audio = mp.CompositeAudioClip([
                        final_video.audio.volumex(0.3),  # Lower original volume
                        voice_audio.volumex(0.7)  # Higher voice volume
                    ])
                else:
                    mixed_audio = voice_audio
                
                final_video = final_video.set_audio(mixed_audio)
            
            # Export final video
            processing_status[task_id]['final_progress'] = 90
            output_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_final.mp4")
            final_video.write_videofile(
                output_path,
                codec='libx264',
                audio_codec='aac',
                verbose=False,
                logger=None
            )
            
            processing_status[task_id].update({
                'final_status': 'completed',
                'final_progress': 100,
                'final_video_path': output_path
            })
            
            # Cleanup
            video.close()
            final_video.close()
            if 'temp_output' in locals():
                os.remove(temp_output)
            
        except Exception as e:
            processing_status[task_id]['final_status'] = 'error'
            processing_status[task_id]['final_error'] = str(e)
    
    # Start processing in background
    thread = threading.Thread(target=process_final_video)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': 'Final video creation started'})

@app.route('/api/status/<task_id>')
def get_status(task_id):
    """Get processing status"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    return jsonify(processing_status[task_id])

@app.route('/api/download/<task_id>/<file_type>')
def download_file(task_id, file_type):
    """Download generated files"""
    if task_id not in processing_status:
        return jsonify({'error': 'Task not found'}), 404
    
    status = processing_status[task_id]
    
    if file_type == 'srt' and 'srt_path' in status:
        return send_file(status['srt_path'], as_attachment=True)
    elif file_type == 'voice' and 'voice_path' in status:
        return send_file(status['voice_path'], as_attachment=True)
    elif file_type == 'final' and 'final_video_path' in status:
        return send_file(status['final_video_path'], as_attachment=True)
    
    return jsonify({'error': 'File not found'}), 404

if __name__ == '__main__':
    print("Loading AI models...")
    load_models()
    print("Starting server...")
    app.run(debug=True, host='0.0.0.0', port=5000) 