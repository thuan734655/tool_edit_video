#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI Video Editor - Professional Video Subtitle & Voice Generation Tool
Tính năng: Whisper AI, Edge TTS, Timeline Editor, Multi-language Support
"""

from flask import Flask, request, jsonify, render_template, send_file, send_from_directory
from flask_cors import CORS
import whisper
import torch
import os
import tempfile
import json
import time
import threading
import uuid
import subprocess
import asyncio
import re
from datetime import timedelta
from werkzeug.utils import secure_filename
import logging
from pathlib import Path
import aiohttp
import openai
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

# Cấu hình logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Cấu hình ứng dụng
UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
TEMP_FOLDER = 'temp'
ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'webm', 'flv', 'm4v'}
ALLOWED_SUBTITLE_EXTENSIONS = {'srt', 'vtt', 'txt'}

# Tạo các thư mục cần thiết
for folder in [UPLOAD_FOLDER, OUTPUT_FOLDER, TEMP_FOLDER]:
    os.makedirs(folder, exist_ok=True)

app.config.update({
    'UPLOAD_FOLDER': UPLOAD_FOLDER,
    'OUTPUT_FOLDER': OUTPUT_FOLDER, 
    'TEMP_FOLDER': TEMP_FOLDER,
    'MAX_CONTENT_LENGTH': 10 * 1024 * 1024 * 1024,  # 10GB max file size
    'PERMANENT_SESSION_LIFETIME': timedelta(hours=24)
})

# Global variables
whisper_models = {}  # Cache for Whisper models
processing_tasks = {}  # Track processing status

# === MULTI-AI TTS SYSTEM ===

class TTSProvider(Enum):
    EDGE_TTS = "edge_tts"
    GOOGLE_TTS = "google_tts" 
    OPENAI_TTS = "openai_tts"
    ELEVENLABS = "elevenlabs"
    AZURE_TTS = "azure_tts"
    COQUI_TTS = "coqui_tts"

@dataclass
class Voice:
    id: str
    name: str
    language: str
    gender: str
    provider: TTSProvider
    sample_rate: int = 22050
    quality: str = "standard"  # standard, premium, ultra
    description: str = ""

class TTSManager:
    """Unified TTS Manager supporting multiple AI providers"""
    
    def __init__(self):
        self.voices: Dict[TTSProvider, List[Voice]] = {}
        self.api_keys = {
            TTSProvider.OPENAI_TTS: os.getenv('OPENAI_API_KEY'),
            TTSProvider.ELEVENLABS: os.getenv('ELEVENLABS_API_KEY'), 
            TTSProvider.AZURE_TTS: os.getenv('AZURE_TTS_KEY'),
            TTSProvider.GOOGLE_TTS: os.getenv('GOOGLE_TTS_KEY')
        }
        self._load_voices()
    
    def _load_voices(self):
        """Load available voices from all providers"""
        
        # Edge TTS Voices (Free)
        self.voices[TTSProvider.EDGE_TTS] = [
            # Vietnamese
            Voice("vi-VN-HoaiMyNeural", "Hoài My (Nữ)", "vi", "female", TTSProvider.EDGE_TTS, quality="standard", description="Giọng nữ Việt Nam tự nhiên"),
            Voice("vi-VN-NamMinhNeural", "Nam Minh (Nam)", "vi", "male", TTSProvider.EDGE_TTS, quality="standard", description="Giọng nam Việt Nam tự nhiên"),
            
            # English
            Voice("en-US-JennyNeural", "Jenny (Female)", "en", "female", TTSProvider.EDGE_TTS, quality="standard", description="Natural US English female"),
            Voice("en-US-GuyNeural", "Guy (Male)", "en", "male", TTSProvider.EDGE_TTS, quality="standard", description="Natural US English male"),
            Voice("en-GB-SoniaNeural", "Sonia (Female UK)", "en", "female", TTSProvider.EDGE_TTS, quality="standard", description="British English female"),
            
            # Chinese
            Voice("zh-CN-XiaoxiaoNeural", "小晓 (女)", "zh", "female", TTSProvider.EDGE_TTS, quality="standard", description="中文女声"),
            Voice("zh-CN-YunyangNeural", "云扬 (男)", "zh", "male", TTSProvider.EDGE_TTS, quality="standard", description="中文男声"),
            
            # Japanese  
            Voice("ja-JP-NanamiNeural", "ななみ (女)", "ja", "female", TTSProvider.EDGE_TTS, quality="standard", description="日本語女性"),
            Voice("ja-JP-KeitaNeural", "けいた (男)", "ja", "male", TTSProvider.EDGE_TTS, quality="standard", description="日本語男性"),
            
            # Korean
            Voice("ko-KR-SunHiNeural", "선희 (여)", "ko", "female", TTSProvider.EDGE_TTS, quality="standard", description="한국어 여성"),
            Voice("ko-KR-InJoonNeural", "인준 (남)", "ko", "male", TTSProvider.EDGE_TTS, quality="standard", description="한국어 남성"),
        ]
        
        # OpenAI TTS Voices (Premium - requires API key)
        self.voices[TTSProvider.OPENAI_TTS] = [
            Voice("alloy", "Alloy (Premium)", "en", "neutral", TTSProvider.OPENAI_TTS, quality="premium", description="OpenAI premium voice - versatile and balanced"),
            Voice("echo", "Echo (Premium)", "en", "male", TTSProvider.OPENAI_TTS, quality="premium", description="OpenAI premium voice - deep and resonant"),
            Voice("fable", "Fable (Premium)", "en", "neutral", TTSProvider.OPENAI_TTS, quality="premium", description="OpenAI premium voice - expressive storytelling"),
            Voice("onyx", "Onyx (Premium)", "en", "male", TTSProvider.OPENAI_TTS, quality="premium", description="OpenAI premium voice - authoritative and clear"),
            Voice("nova", "Nova (Premium)", "en", "female", TTSProvider.OPENAI_TTS, quality="premium", description="OpenAI premium voice - bright and engaging"),
            Voice("shimmer", "Shimmer (Premium)", "en", "female", TTSProvider.OPENAI_TTS, quality="premium", description="OpenAI premium voice - warm and friendly"),
        ]
        
        # ElevenLabs Voices (Ultra Premium - requires API key) 
        self.voices[TTSProvider.ELEVENLABS] = [
            Voice("21m00Tcm4TlvDq8ikWAM", "Rachel (Ultra)", "en", "female", TTSProvider.ELEVENLABS, quality="ultra", description="ElevenLabs ultra-realistic female voice"),
            Voice("AZnzlk1XvdvUeBnXmlld", "Domi (Ultra)", "en", "female", TTSProvider.ELEVENLABS, quality="ultra", description="ElevenLabs strong female voice"),
            Voice("EXAVITQu4vr4xnSDxMaL", "Bella (Ultra)", "en", "female", TTSProvider.ELEVENLABS, quality="ultra", description="ElevenLabs expressive female voice"),
            Voice("ErXwobaYiN019PkySvjV", "Antoni (Ultra)", "en", "male", TTSProvider.ELEVENLABS, quality="ultra", description="ElevenLabs professional male voice"),
            Voice("MF3mGyEYCl7XYWbV9V6O", "Elli (Ultra)", "en", "female", TTSProvider.ELEVENLABS, quality="ultra", description="ElevenLabs young female voice"),
            Voice("TxGEqnHWrfWFTfGW9XjX", "Josh (Ultra)", "en", "male", TTSProvider.ELEVENLABS, quality="ultra", description="ElevenLabs deep male voice"),
        ]
        
        # Google TTS Voices (Premium)
        self.voices[TTSProvider.GOOGLE_TTS] = [
            Voice("vi-VN-Standard-A", "Google Vietnamese (Female)", "vi", "female", TTSProvider.GOOGLE_TTS, quality="premium", description="Google Cloud TTS Vietnamese female"),
            Voice("vi-VN-Standard-B", "Google Vietnamese (Male)", "vi", "male", TTSProvider.GOOGLE_TTS, quality="premium", description="Google Cloud TTS Vietnamese male"),
            Voice("en-US-Neural2-C", "Google Neural (Female)", "en", "female", TTSProvider.GOOGLE_TTS, quality="premium", description="Google Neural2 English female"),
            Voice("en-US-Neural2-D", "Google Neural (Male)", "en", "male", TTSProvider.GOOGLE_TTS, quality="premium", description="Google Neural2 English male"),
        ]
        
        # Azure Cognitive Services (Premium)
        self.voices[TTSProvider.AZURE_TTS] = [
            Voice("vi-VN-HoaiMyNeural", "Azure Hoài My", "vi", "female", TTSProvider.AZURE_TTS, quality="premium", description="Azure Cognitive Services Vietnamese"),
            Voice("en-US-AriaNeural", "Azure Aria", "en", "female", TTSProvider.AZURE_TTS, quality="premium", description="Azure Cognitive Services English"),
        ]

    def get_available_voices(self, language: str = None, provider: TTSProvider = None) -> List[Voice]:
        """Get available voices with optional filtering"""
        all_voices = []
        
        providers_to_check = [provider] if provider else list(TTSProvider)
        
        for prov in providers_to_check:
            if prov in self.voices:
                voices = self.voices[prov]
                if language:
                    voices = [v for v in voices if v.language == language]
                all_voices.extend(voices)
        
        return all_voices
    
    def get_voice_by_id(self, voice_id: str) -> Optional[Voice]:
        """Get voice by ID across all providers"""
        for provider_voices in self.voices.values():
            for voice in provider_voices:
                if voice.id == voice_id:
                    return voice
        return None
    
    async def generate_speech(self, text: str, voice_id: str, output_path: str, 
                            speed: float = 1.0, **kwargs) -> bool:
        """Generate speech using the appropriate provider"""
        voice = self.get_voice_by_id(voice_id)
        if not voice:
            logger.error(f"Voice not found: {voice_id}")
            return False
        
        try:
            if voice.provider == TTSProvider.EDGE_TTS:
                return await self._generate_edge_tts(text, voice, output_path, speed)
            elif voice.provider == TTSProvider.OPENAI_TTS:
                return await self._generate_openai_tts(text, voice, output_path, speed)
            elif voice.provider == TTSProvider.ELEVENLABS:
                return await self._generate_elevenlabs_tts(text, voice, output_path, speed)
            elif voice.provider == TTSProvider.GOOGLE_TTS:
                return await self._generate_google_tts(text, voice, output_path, speed)
            elif voice.provider == TTSProvider.AZURE_TTS:
                return await self._generate_azure_tts(text, voice, output_path, speed)
            else:
                logger.error(f"Unsupported TTS provider: {voice.provider}")
                return False
                
        except Exception as e:
            logger.error(f"TTS generation failed: {e}")
            return False
    
    async def _generate_edge_tts(self, text: str, voice: Voice, output_path: str, speed: float) -> bool:
        """Generate speech using Edge TTS"""
        try:
            import edge_tts
            
            # Convert speed to Edge TTS format
            if speed >= 1.0:
                rate = f"+{int((speed - 1.0) * 100)}%"
            else:
                rate = f"-{int((1.0 - speed) * 100)}%"
            
            communicate = edge_tts.Communicate(text, voice.id, rate=rate)
            await communicate.save(output_path)
            return True
            
        except Exception as e:
            logger.error(f"Edge TTS error: {e}")
            return False
    
    async def _generate_openai_tts(self, text: str, voice: Voice, output_path: str, speed: float) -> bool:
        """Generate speech using OpenAI TTS"""
        if not self.api_keys[TTSProvider.OPENAI_TTS]:
            logger.error("OpenAI API key not configured")
            return False
            
        try:
            client = openai.OpenAI(api_key=self.api_keys[TTSProvider.OPENAI_TTS])
            
            response = client.audio.speech.create(
                model="tts-1-hd",  # Use HD model for better quality
                voice=voice.id,
                input=text,
                speed=speed
            )
            
            response.stream_to_file(output_path)
            return True
            
        except Exception as e:
            logger.error(f"OpenAI TTS error: {e}")
            return False
    
    async def _generate_elevenlabs_tts(self, text: str, voice: Voice, output_path: str, speed: float) -> bool:
        """Generate speech using ElevenLabs"""
        if not self.api_keys[TTSProvider.ELEVENLABS]:
            logger.error("ElevenLabs API key not configured")
            return False
            
        try:
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice.id}"
            
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": self.api_keys[TTSProvider.ELEVENLABS]
            }
            
            data = {
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.5,
                    "speed": speed
                }
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, headers=headers) as response:
                    if response.status == 200:
                        with open(output_path, 'wb') as f:
                            async for chunk in response.content.iter_chunked(8192):
                                f.write(chunk)
                        return True
                    else:
                        logger.error(f"ElevenLabs API error: {response.status}")
                        return False
                        
        except Exception as e:
            logger.error(f"ElevenLabs TTS error: {e}")
            return False
    
    async def _generate_google_tts(self, text: str, voice: Voice, output_path: str, speed: float) -> bool:
        """Generate speech using Google Cloud TTS"""
        if not self.api_keys[TTSProvider.GOOGLE_TTS]:
            logger.error("Google TTS API key not configured")
            return False
            
        try:
            from google.cloud import texttospeech
            
            client = texttospeech.TextToSpeechClient()
            
            synthesis_input = texttospeech.SynthesisInput(text=text)
            voice_params = texttospeech.VoiceSelectionParams(
                language_code=voice.language,
                name=voice.id
            )
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.MP3,
                speaking_rate=speed
            )
            
            response = client.synthesize_speech(
                input=synthesis_input,
                voice=voice_params,
                audio_config=audio_config
            )
            
            with open(output_path, "wb") as out:
                out.write(response.audio_content)
            return True
            
        except Exception as e:
            logger.error(f"Google TTS error: {e}")
            return False
    
    async def _generate_azure_tts(self, text: str, voice: Voice, output_path: str, speed: float) -> bool:
        """Generate speech using Azure Cognitive Services"""
        if not self.api_keys[TTSProvider.AZURE_TTS]:
            logger.error("Azure TTS API key not configured")
            return False
            
        try:
            # Azure TTS implementation would go here
            # Requires azure-cognitiveservices-speech SDK
            logger.error("Azure TTS not yet implemented")
            return False
            
        except Exception as e:
            logger.error(f"Azure TTS error: {e}")
            return False

# Initialize TTS Manager
tts_manager = TTSManager()

# Enhanced GPU detection and optimization
def get_optimal_device():
    """Get optimal device for processing with GPU optimization"""
    if torch.cuda.is_available():
        # Clear GPU cache for optimal performance
        torch.cuda.empty_cache()
        # Enable GPU optimizations
        torch.backends.cudnn.benchmark = True
        torch.backends.cudnn.deterministic = False
        return "cuda"
    return "cpu"

device = get_optimal_device()

# GPU Configuration - Load if exists
try:
    import json
    with open('gpu_config.json', 'r') as f:
        GPU_CONFIG = json.load(f)
        logger.info("GPU config loaded")
except FileNotFoundError:
    GPU_CONFIG = {
        "gpu_acceleration": torch.cuda.is_available(),
        "whisper_device": device,
        "ffmpeg_gpu_encoder": "h264_nvenc" if torch.cuda.is_available() else "libx264",
        "memory_optimization": True
    }

# Supported languages
LANGUAGES = {
    'auto': 'Tự động phát hiện',
    'vi': '🇻🇳 Tiếng Việt',
    'en': '🇺🇸 English', 
    'zh': '🇨🇳 中文',
    'ja': '🇯🇵 日本語',
    'ko': '🇰🇷 한국어',
    'th': '🇹🇭 ไทย',
    'fr': '🇫🇷 Français',
    'es': '🇪🇸 Español',
    'de': '🇩🇪 Deutsch'
}

# Whisper models
WHISPER_MODELS = {
    'tiny': 'Tiny (39MB) - Nhanh nhất',
    'base': 'Base (74MB) - Cân bằng',
    'small': 'Small (244MB) - Tốt',
    'medium': 'Medium (769MB) - Rất tốt', 
    'large': 'Large (1550MB) - Xuất sắc',
    'large-v3': 'Large-v3 (1550MB) - Tốt nhất'
}

# OLD TTS_VOICES REMOVED - Now using TTSManager with multiple AI providers

def allowed_file(filename, extensions):
    """Kiểm tra file extension có được phép không"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in extensions

def get_whisper_model(model_name):
    """Load hoặc get cached Whisper model with GPU optimization"""
    global whisper_models
    
    if model_name not in whisper_models:
        logger.info(f"Loading Whisper model: {model_name}")
        try:
            # GPU memory optimization
            if device == "cuda" and GPU_CONFIG.get("memory_optimization", True):
                torch.cuda.empty_cache()
                import gc
                gc.collect()
            
            # Load model on optimal device
            model = whisper.load_model(model_name, device=device)
            
            # GPU-specific optimizations
            if device == "cuda":
                # Use mixed precision for faster inference
                try:
                    model = model.half()  # Convert to FP16
                    logger.info(f"Model converted to FP16 for GPU acceleration")
                except:
                    logger.warning("FP16 conversion failed, using FP32")
            
            whisper_models[model_name] = model
            logger.info(f"Whisper model {model_name} loaded successfully on {device}")
            
            # Log GPU memory usage
            if device == "cuda":
                gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
                gpu_allocated = torch.cuda.memory_allocated(0) / 1024**3
                logger.info(f"GPU memory: {gpu_allocated:.1f}GB / {gpu_memory:.1f}GB")
                
        except Exception as e:
            logger.error(f"Failed to load Whisper model {model_name}: {e}")
            raise
    
    return whisper_models[model_name]

def format_timestamp(seconds):
    """Convert seconds to SRT timestamp format"""
    td = timedelta(seconds=seconds)
    hours, remainder = divmod(td.total_seconds(), 3600)
    minutes, seconds = divmod(remainder, 60)
    milliseconds = int((seconds - int(seconds)) * 1000)
    return f"{int(hours):02d}:{int(minutes):02d}:{int(seconds):02d},{milliseconds:03d}"

def create_srt_content(segments):
    """Tạo nội dung SRT từ Whisper segments"""
    srt_content = ""
    for i, segment in enumerate(segments, 1):
        start_time = format_timestamp(segment['start'])
        end_time = format_timestamp(segment['end'])
        text = segment['text'].strip()
        
        srt_content += f"{i}\n"
        srt_content += f"{start_time} --> {end_time}\n"
        srt_content += f"{text}\n\n"
    
    return srt_content

def parse_srt_content(srt_text):
    """Parse SRT content thành segments"""
    segments = []
    
    # Normalize line endings
    srt_text = srt_text.replace('\r\n', '\n').replace('\r', '\n')
    blocks = srt_text.strip().split('\n\n')
    
    for block in blocks:
        if not block.strip():
            continue
            
        lines = block.strip().split('\n')
        if len(lines) >= 3:
            try:
                # Parse index
                index = int(lines[0])
                
                # Parse timestamps
                timestamp_line = lines[1]
                start_str, end_str = timestamp_line.split(' --> ')
                
                def srt_time_to_seconds(time_str):
                    time_str = time_str.replace(',', '.')
                    parts = time_str.split(':')
                    hours = int(parts[0])
                    minutes = int(parts[1]) 
                    seconds = float(parts[2])
                    return hours * 3600 + minutes * 60 + seconds
                
                start_time = srt_time_to_seconds(start_str)
                end_time = srt_time_to_seconds(end_str)
                
                # Parse text
                text = '\n'.join(lines[2:]).strip()
                
                segments.append({
                    'index': index,
                    'start': start_time,
                    'end': end_time,
                    'text': text
                })
                
            except (ValueError, IndexError) as e:
                logger.warning(f"Error parsing SRT block: {e}")
                continue
    
    return segments

# OLD create_tts_audio REMOVED - Now using TTSManager.generate_speech()

def extract_audio_from_video(video_path, audio_path):
    """Extract audio từ video bằng FFmpeg"""
    try:
        cmd = [
            'ffmpeg', '-i', video_path,
            '-ab', '160k', '-ac', '2', '-ar', '44100',
            '-vn', audio_path, '-y'
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        return result.returncode == 0
    except Exception as e:
        logger.error(f"Audio extraction error: {e}")
        return False

def generate_voice_internal(task_id, segments, language, voice_type, speech_rate, voice_volume, voice_id=None):
    """Internal function to generate voice from segments using Multi-AI TTS"""
    try:
        logger.info(f"Generating voice for task {task_id}: {len(segments)} segments")
        
        # Get voice from TTSManager
        if voice_id:
            # Use specific voice ID if provided
            selected_voice = tts_manager.get_voice_by_id(voice_id)
            if not selected_voice:
                logger.warning(f"Voice ID {voice_id} not found, using default")
                selected_voice = tts_manager.get_available_voices(language, TTSProvider.EDGE_TTS)[0]
        else:
            # Get voices by language and gender
            available_voices = tts_manager.get_available_voices(language)
            if not available_voices:
                # Fallback to Vietnamese
                available_voices = tts_manager.get_available_voices('vi')
            
            # Filter by gender if specified
            if voice_type in ['male', 'female']:
                gender_voices = [v for v in available_voices if v.gender == voice_type]
                if gender_voices:
                    available_voices = gender_voices
            
            selected_voice = available_voices[0] if available_voices else None
        
        if not selected_voice:
            raise Exception("No suitable voice found")
        
        voice_id = selected_voice.id
        provider_name = selected_voice.provider.value
        
        # Create TTS for each segment
        audio_segments = []
        total_segments = len(segments)
        
        # Log overview of voice generation task
        logger.info("🎬" + "="*78)
        logger.info(f"🎬 BẮT ĐẦU TẠO LỒNG TIẾNG CHO {total_segments} PHÂN ĐOẠN")
        logger.info(f"🔊 Voice: {selected_voice.name} ({provider_name})")
        logger.info(f"🆔 Voice ID: {voice_id}")
        logger.info(f"🎵 Quality: {selected_voice.quality}")
        logger.info(f"⚡ Tốc độ: {speech_rate}x")
        logger.info("🎬" + "="*78)
        
        for i, segment in enumerate(segments):
            progress = 20 + (i * 60 / total_segments)
            
            text = segment['text'].strip()
            start_time = segment['start']
            end_time = segment['end']
            
            # Enhanced logging with dialogue content and timing
            logger.info("="*80)
            logger.info(f"🎤 TẠO LỒNG TIẾNG [{i+1}/{total_segments}] - Thời gian: {start_time:.1f}s → {end_time:.1f}s")
            logger.info(f"📝 Câu thoại: \"{text}\"")
            logger.info("="*80)
            
            processing_tasks[task_id].update({
                'progress': progress,
                'current_step': f'🎤 Đang tạo lồng tiếng [{i+1}/{total_segments}]',
                'current_dialogue': text[:50] + '...' if len(text) > 50 else text,
                'current_timing': f'{start_time:.1f}s - {end_time:.1f}s'
            })
            
            if not text:
                logger.info(f"⏭️ Bỏ qua segment {i+1} (không có text)")
                continue
            
            # Create temp audio file for this segment
            temp_audio = os.path.join(app.config['TEMP_FOLDER'], f"{task_id}_segment_{i}.wav")
            
            # Run TTS using TTSManager
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            success = loop.run_until_complete(
                tts_manager.generate_speech(text, voice_id, temp_audio, speech_rate)
            )
            loop.close()
            
            if success and os.path.exists(temp_audio):
                audio_size = os.path.getsize(temp_audio) / 1024  # KB
                logger.info(f"✅ THÀNH CÔNG! File audio: {audio_size:.1f}KB")
                audio_segments.append({
                    'file': temp_audio,
                    'start': segment['start'],
                    'end': segment['end'],
                    'duration': segment['end'] - segment['start']
                })
            else:
                logger.error(f"❌ THẤT BẠI! Không thể tạo TTS cho: \"{text[:50]}...\"")
                
            logger.info("")  # Add blank line for readability
        
        # FIXED: Combine all segments into one audio file với volume cố định
        voice_output = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_voice.wav")
        
        if audio_segments:
            logger.info(f"🎛️ Tạo timeline audio với volume cố định: {voice_volume}x")
            
            # Create timeline audio using FFmpeg với volume control
            total_duration = max(seg['end'] for seg in segments)
            
            # PHƯƠNG PHÁP MỚI: Tạo filter_complex cho tất cả segments cùng lúc
            # Này đảm bảo volume cố định và không bị tích lũy
            
            # Prepare all inputs
            inputs = ['-f', 'lavfi', '-i', f'anullsrc=duration={total_duration}:sample_rate=44100:channel_layout=stereo']
            
            for seg_audio in audio_segments:
                inputs.extend(['-i', seg_audio['file']])
            
            # Build filter complex with fixed volume for each segment
            filter_parts = []
            
            # Apply volume và delay cho từng segment
            for i, seg_audio in enumerate(audio_segments, 1):
                delay_ms = int(seg_audio["start"] * 1000)
                # Áp dụng volume cố định theo slider người dùng
                normalized_volume = voice_volume / 100.0  # Convert từ 0-100 về 0-1
                filter_parts.append(f'[{i}:a]volume={normalized_volume},adelay={delay_ms}|{delay_ms}[seg{i}]')
            
            # Mix tất cả segments với base silent audio
            if filter_parts:
                # Tạo danh sách inputs cho amix
                mix_inputs = '[0:a]'  # Base silent audio
                for i in range(len(audio_segments)):
                    mix_inputs += f'[seg{i+1}]'
                
                # Combine all filters
                filter_complex = ';'.join(filter_parts)
                filter_complex += f';{mix_inputs}amix=inputs={len(audio_segments)+1}:duration=first:normalize=0[out]'
                
                # Build final command
                mix_cmd = ['ffmpeg'] + inputs + [
                    '-filter_complex', filter_complex,
                    '-map', '[out]',
                    '-c:a', 'pcm_s16le',  # Uncompressed for better quality
                    voice_output, '-y'
                ]
                
                logger.info(f"🎵 Mixing {len(audio_segments)} segments với volume cố định...")
                result = subprocess.run(mix_cmd, capture_output=True, text=True)
                
                if result.returncode != 0:
                    logger.error(f"Timeline mixing failed: {result.stderr}")
                    # FALLBACK: Use simpler method
                    logger.info("🔄 Fallback: Using simple sequential mixing...")
                    
                    # Create silent base audio
                    silent_cmd = [
                        'ffmpeg', '-f', 'lavfi', '-i', 
                        f'anullsrc=duration={total_duration}:sample_rate=44100:channel_layout=stereo',
                        voice_output, '-y'
                    ]
                    subprocess.run(silent_cmd, capture_output=True)
                    
                    # Mix each segment với volume cố định
                    for seg_audio in audio_segments:
                        temp_output = voice_output.replace('.wav', '_temp.wav')
                        normalized_volume = voice_volume / 100.0
                        mix_cmd = [
                            'ffmpeg', '-i', voice_output, '-i', seg_audio['file'],
                            '-filter_complex', f'[1:a]volume={normalized_volume},adelay={int(seg_audio["start"]*1000)}|{int(seg_audio["start"]*1000)}[delayed];[0:a][delayed]amix=inputs=2:duration=first:normalize=0[out]',
                            '-map', '[out]',
                            temp_output, '-y'
                        ]
                        result = subprocess.run(mix_cmd, capture_output=True)
                        if result.returncode == 0:
                            os.replace(temp_output, voice_output)
                else:
                    logger.info("✅ Timeline audio created với volume cố định!")
            
            # Cleanup temp files
            for seg_audio in audio_segments:
                if os.path.exists(seg_audio['file']):
                    os.remove(seg_audio['file'])
        
        # Update task with voice path
        processing_tasks[task_id]['voice_path'] = voice_output
        logger.info(f"Voice generated for task {task_id}")
        
        # Log completion summary
        successful_segments = len(audio_segments)
        logger.info("🎉" + "="*78)
        logger.info(f"🎉 HOÀN THÀNH TẠO LỒNG TIẾNG!")
        logger.info(f"✅ Thành công: {successful_segments}/{total_segments} segments")
        if successful_segments < total_segments:
            failed_count = total_segments - successful_segments
            logger.warning(f"❌ Thất bại: {failed_count} segments")
        logger.info("🎉" + "="*78)
        
        return True
        
    except Exception as e:
        logger.error(f"Voice generation error: {e}")
        return False

def combine_video_audio_subtitles(video_path, audio_path, srt_path, output_path, subtitle_style=None, voice_volume=50.0):
    """
    FIXED: Ghép video, audio và subtitles với Windows path handling được cải thiện
    Uses multi-step approach to avoid complex filter parsing issues
    """
    try:
        logger.info(f"🚀 STARTING FIXED VIDEO COMBINATION")
        logger.info(f"Video: {video_path}")
        logger.info(f"Audio: {audio_path if audio_path else 'None'}")
        logger.info(f"SRT: {srt_path if srt_path else 'None'}")
        logger.info(f"Output: {output_path}")
        logger.info(f"Voice volume: {voice_volume}x")
        
        # Verify input files exist
        if not os.path.exists(video_path):
            raise Exception(f"Video file not found: {video_path}")
        
        if audio_path and not os.path.exists(audio_path):
            logger.warning(f"Audio file not found: {audio_path}")
            audio_path = None
        
        if srt_path and not os.path.exists(srt_path):
            logger.warning(f"SRT file not found: {srt_path}")
            srt_path = None
        
        # FIXED: Use multi-step approach to avoid Windows path parsing issues
        
        if srt_path and audio_path:
            # Case 1: Video + Audio + Subtitles
            logger.info("🎯 Strategy: Multi-step process to avoid complex filter chains")
            
            # Step 1: Check if original video has audio
            probe_cmd = ['ffprobe', '-v', 'quiet', '-select_streams', 'a:0', 
                        '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', video_path]
            probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
            has_original_audio = probe_result.returncode == 0 and 'audio' in probe_result.stdout
            
            # Step 2: Create video with voice audio
            temp_video_audio = output_path.replace('.mp4', '_temp_with_voice.mp4')
            
            if has_original_audio:
                # Mix original audio with voice (voice volume already applied in timeline)
                audio_cmd = [
                    'ffmpeg', '-i', video_path, '-i', audio_path,
                    '-filter_complex', f'[0:a]volume=0.0[orig];[1:a]volume=1.0[voice];[orig][voice]amix=inputs=2:duration=first[a]',
                    '-map', '0:v', '-map', '[a]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k',
                    temp_video_audio, '-y'
                ]
            else:
                # Just add voice audio to video (volume already applied)
                audio_cmd = [
                    'ffmpeg', '-i', video_path, '-i', audio_path,
                    '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k',
                    '-shortest',  # Important: match video duration
                    temp_video_audio, '-y'
                ]
            
            logger.info("Step 1: Adding voice audio to video...")
            result = subprocess.run(audio_cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode != 0:
                logger.error(f"Audio mixing failed: {result.stderr}")
                # Fallback: just copy video and add voice as separate track
                fallback_cmd = [
                    'ffmpeg', '-i', video_path, '-i', audio_path,
                    '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac',
                    '-shortest', temp_video_audio, '-y'
                ]
                result = subprocess.run(fallback_cmd, capture_output=True, text=True, timeout=300)
                if result.returncode != 0:
                    raise Exception(f"Audio processing failed: {result.stderr}")
            
            # Step 3: Add subtitles using FIXED method
            logger.info("Step 2: Adding subtitles using ASS conversion...")
            
            # FIXED: Use relative path for subtitles to avoid Windows path issues
            # Copy SRT to working directory với relative path
            working_srt = 'temp_subtitles.srt'
            working_ass = 'temp_subtitles.ass'
            
            # Copy SRT to working directory
            import shutil
            shutil.copy2(srt_path, working_srt)
            
            # Convert SRT to ASS trong working directory
            srt_to_ass_cmd = ['ffmpeg', '-i', working_srt, working_ass, '-y']
            ass_result = subprocess.run(srt_to_ass_cmd, capture_output=True, text=True)
            
            subtitle_success = False
            
            if ass_result.returncode == 0 and os.path.exists(working_ass):
                # Try ASS filter với relative path
                subtitle_cmd = [
                    'ffmpeg', '-i', temp_video_audio,
                    '-vf', f'ass={working_ass}',
                    '-c:a', 'copy',
                    output_path, '-y'
                ]
                result = subprocess.run(subtitle_cmd, capture_output=True, text=True, timeout=300)
                subtitle_success = result.returncode == 0
                
                if subtitle_success:
                    logger.info("✅ Subtitles added using ASS format (relative path)")
                else:
                    logger.warning(f"ASS filter failed: {result.stderr}")
            
            # FALLBACK: Try direct SRT với relative path
            if not subtitle_success and os.path.exists(working_srt):
                logger.info("🔄 Fallback: Trying direct SRT filter...")
                subtitle_cmd = [
                    'ffmpeg', '-i', temp_video_audio,
                    '-vf', f'subtitles={working_srt}',
                    '-c:a', 'copy',
                    output_path, '-y'
                ]
                result = subprocess.run(subtitle_cmd, capture_output=True, text=True, timeout=300)
                subtitle_success = result.returncode == 0
                
                if subtitle_success:
                    logger.info("✅ Subtitles added using SRT format (relative path)")
                else:
                    logger.warning(f"SRT filter failed: {result.stderr}")
            
            # Final fallback: Video without subtitles
            if not subtitle_success:
                logger.warning("All subtitle methods failed, creating video without subtitles")
                subprocess.run(['ffmpeg', '-i', temp_video_audio, '-c', 'copy', output_path, '-y'], 
                             capture_output=True)
                success = True
            else:
                success = True
            
            # Cleanup working files
            for temp_file in [working_srt, working_ass]:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
            
            # Cleanup temp file
            if os.path.exists(temp_video_audio):
                os.remove(temp_video_audio)
                
        elif audio_path:
            # Case 2: Video + Audio only (no subtitles)
            logger.info("🎯 Strategy: Simple audio mixing")
            
            # Check if video has audio
            probe_cmd = ['ffprobe', '-v', 'quiet', '-select_streams', 'a:0', 
                        '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', video_path]
            probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
            has_audio = probe_result.returncode == 0 and 'audio' in probe_result.stdout
            
            if has_audio:
                # Mix audio (voice volume already applied in timeline)
                cmd = [
                    'ffmpeg', '-i', video_path, '-i', audio_path,
                    '-filter_complex', f'[0:a]volume=0.0[orig];[1:a]volume=1.0[voice];[orig][voice]amix=inputs=2:duration=first[a]',
                    '-map', '0:v', '-map', '[a]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k',
                    output_path, '-y'
                ]
            else:
                # Just add audio (volume already applied)
                cmd = [
                    'ffmpeg', '-i', video_path, '-i', audio_path,
                    '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k',
                    '-shortest',
                    output_path, '-y'
                ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            success = result.returncode == 0
            
        elif srt_path:
            # Case 3: Video + Subtitles only (no audio)
            logger.info("🎯 Strategy: Subtitles only using relative path")
            
            # Copy SRT to working directory với relative path
            working_srt = 'temp_subtitles.srt'
            working_ass = 'temp_subtitles.ass'
            
            import shutil
            shutil.copy2(srt_path, working_srt)
            
            # Try ASS first
            ass_result = subprocess.run(['ffmpeg', '-i', working_srt, working_ass, '-y'], capture_output=True)
            subtitle_success = False
            
            if ass_result.returncode == 0 and os.path.exists(working_ass):
                cmd = [
                    'ffmpeg', '-i', video_path,
                    '-vf', f'ass={working_ass}',
                    '-c:a', 'copy',
                    output_path, '-y'
                ]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                subtitle_success = result.returncode == 0
                
                if subtitle_success:
                    logger.info("✅ Subtitles added using ASS format")
            
            # Fallback: Try direct SRT
            if not subtitle_success:
                logger.info("🔄 Fallback: Trying direct SRT...")
                cmd = [
                    'ffmpeg', '-i', video_path,
                    '-vf', f'subtitles={working_srt}',
                    '-c:a', 'copy',
                    output_path, '-y'
                ]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                subtitle_success = result.returncode == 0
                
                if subtitle_success:
                    logger.info("✅ Subtitles added using SRT format")
            
            # Final fallback: just copy video
            if not subtitle_success:
                logger.warning("Subtitle processing failed, copying video without subtitles")
                cmd = ['ffmpeg', '-i', video_path, '-c', 'copy', output_path, '-y']
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
                success = True
            else:
                success = True
            
            # Cleanup working files
            for temp_file in [working_srt, working_ass]:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
                
        else:
            # Case 4: Video only
            logger.info("🎯 Strategy: Simple video copy")
            cmd = ['ffmpeg', '-i', video_path, '-c', 'copy', output_path, '-y']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            success = result.returncode == 0
        
        # Final verification
        if success and os.path.exists(output_path):
            file_size = os.path.getsize(output_path)
            if file_size > 1000:  # At least 1KB
                logger.info(f"✅ SUCCESS: Video combination completed - {file_size} bytes")
                return True
            else:
                logger.error(f"Output file too small: {file_size} bytes")
                return False
        else:
            logger.error("Failed to create output file")
            if 'result' in locals():
                logger.error(f"Last command stderr: {result.stderr}")
            return False
        
    except subprocess.TimeoutExpired:
        logger.error("FFmpeg timed out after 5 minutes")
        return False
    except Exception as e:
        logger.error(f"Video combination error: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return False

# API Routes

@app.route('/')
def index():
    """Trang chủ"""
    return render_template('index.html', 
                         languages=LANGUAGES,
                         whisper_models=WHISPER_MODELS)

@app.route('/api/upload_video', methods=['POST'])
def upload_video():
    """Upload video file"""
    if 'video' not in request.files:
        return jsonify({'error': 'No video file provided'}), 400
    
    file = request.files['video']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename, ALLOWED_VIDEO_EXTENSIONS):
        return jsonify({'error': 'Invalid video format'}), 400
    
    # Generate unique task ID
    task_id = str(uuid.uuid4())
    filename = secure_filename(file.filename)
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{task_id}_{filename}")
    
    try:
        file.save(file_path)
        
        # Initialize task status
        processing_tasks[task_id] = {
            'status': 'uploaded',
            'progress': 0,
            'file_path': file_path,
            'filename': filename,
            'created_at': time.time()
        }
        
        logger.info(f"Video uploaded: {filename} (Task: {task_id})")
        
        return jsonify({
            'task_id': task_id,
            'filename': filename,
            'message': 'Video uploaded successfully'
        })
        
    except Exception as e:
        logger.error(f"Upload error: {e}")
        return jsonify({'error': 'Upload failed'}), 500

@app.route('/api/generate_subtitles/<task_id>', methods=['POST'])
def generate_subtitles(task_id):
    """Tạo phụ đề từ video bằng Whisper AI"""
    if task_id not in processing_tasks:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json()
    model_name = data.get('model', 'large-v3')
    language = data.get('language', 'auto')
    
    def process_video():
        try:
            processing_tasks[task_id].update({
                'status': 'processing_subtitles',
                'progress': 10,
                'current_step': 'Extracting audio...'
            })
            
            file_path = processing_tasks[task_id]['file_path']
            
            # Extract audio
            audio_path = os.path.join(app.config['TEMP_FOLDER'], f"{task_id}_audio.wav")
            if not extract_audio_from_video(file_path, audio_path):
                raise Exception("Failed to extract audio")
            
            processing_tasks[task_id].update({
                'progress': 30,
                'current_step': f'Loading Whisper {model_name}...'
            })
            
            # Load Whisper model
            model = get_whisper_model(model_name)
            
            processing_tasks[task_id].update({
                'progress': 50,
                'current_step': 'Transcribing audio...'
            })
            
            # GPU-optimized transcription
            transcribe_options = {
                'word_timestamps': True,
                'verbose': False
            }
            
            if language != 'auto':
                transcribe_options['language'] = language
            
            # GPU-specific optimizations
            if device == "cuda":
                transcribe_options['fp16'] = True  # Use FP16 for faster GPU inference
                logger.info("Using FP16 precision for GPU acceleration")
            
            # Memory management before transcription
            if GPU_CONFIG.get("memory_optimization", True):
                import gc
                gc.collect()
                if device == "cuda":
                    torch.cuda.empty_cache()
            
            # Transcribe with optimizations
            logger.info(f"Starting transcription on {device} with model {model_name}")
            start_time = time.time()
            
            result = model.transcribe(audio_path, **transcribe_options)
            
            transcription_time = time.time() - start_time
            logger.info(f"Transcription completed in {transcription_time:.2f}s")
            
            # Memory cleanup after transcription
            if GPU_CONFIG.get("memory_optimization", True):
                import gc
                gc.collect()
                if device == "cuda":
                    torch.cuda.empty_cache()
            
            processing_tasks[task_id].update({
                'progress': 80,
                'current_step': 'Creating SRT file...'
            })
            
            # Create SRT content
            srt_content = create_srt_content(result['segments'])
            
            # Save SRT file
            srt_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_subtitles.srt")
            with open(srt_path, 'w', encoding='utf-8') as f:
                f.write(srt_content)
            
            processing_tasks[task_id].update({
                'status': 'subtitles_completed',
                'progress': 100,
                'current_step': 'Completed',
                'srt_path': srt_path,
                'transcription': result['text'],
                'detected_language': result.get('language', 'unknown'),
                'model_used': model_name,
                'segments': result['segments']
            })
            
            # Cleanup temp audio
            if os.path.exists(audio_path):
                os.remove(audio_path)
                
            logger.info(f"Subtitles generated for task {task_id}")
            
        except Exception as e:
            logger.error(f"Subtitle generation error: {e}")
            processing_tasks[task_id].update({
                'status': 'error',
                'error': str(e)
            })
    
    # Start processing in background
    thread = threading.Thread(target=process_video)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': 'Subtitle generation started'})

@app.route('/api/upload_srt/<task_id>', methods=['POST'])
def upload_srt(task_id):
    """Upload SRT file"""
    if task_id not in processing_tasks:
        return jsonify({'error': 'Task not found'}), 404
    
    # Check multiple possible field names
    file = None
    for field_name in ['srt', 'srt_file', 'file', 'subtitle']:
        if field_name in request.files:
            file = request.files[field_name]
            break
    
    if not file:
        return jsonify({'error': 'No SRT file provided'}), 400
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename, ALLOWED_SUBTITLE_EXTENSIONS):
        return jsonify({'error': 'Invalid subtitle format'}), 400
    
    try:
        # Save SRT file
        srt_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_uploaded.srt")
        file.save(srt_path)
        
        # Parse SRT content
        with open(srt_path, 'r', encoding='utf-8') as f:
            srt_content = f.read()
        
        segments = parse_srt_content(srt_content)
        
        processing_tasks[task_id].update({
            'uploaded_srt_path': srt_path,
            'srt_path': srt_path,
            'segments': segments,
            'status': 'srt_uploaded'
        })
        
        return jsonify({
            'message': 'SRT file uploaded successfully',
            'segments_count': len(segments)
        })
        
    except Exception as e:
        logger.error(f"SRT upload error: {e}")
        return jsonify({'error': 'SRT upload failed'}), 500

@app.route('/api/generate_voice/<task_id>', methods=['POST'])
def generate_voice(task_id):
    """Tạo lồng tiếng từ phụ đề"""
    if task_id not in processing_tasks:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json()
    language = data.get('language', 'vi')
    voice_type = data.get('voice_type', 'female')
    voice_id = data.get('voice_id')  # NEW: Specific voice ID from frontend
    speech_rate = data.get('speech_rate', 1.0)
    voice_volume = data.get('voice_volume', 50.0)  # EXTREME volume by default
    segments = data.get('segments', [])
    
    if not segments and 'segments' not in processing_tasks[task_id]:
        return jsonify({'error': 'No subtitle segments found'}), 400
    
    # Use provided segments or stored segments
    if not segments:
        segments = processing_tasks[task_id]['segments']
    
    def process_tts():
        try:
            processing_tasks[task_id].update({
                'status': 'processing_voice',
                'progress': 10,
                'current_step': 'Preparing TTS...'
            })
            
            # Get voice from TTSManager using new Multi-AI system
            if voice_id:
                # Use specific voice ID if provided
                selected_voice = tts_manager.get_voice_by_id(voice_id)
                if not selected_voice:
                    logger.warning(f"Voice ID {voice_id} not found, using default")
                    selected_voice = tts_manager.get_available_voices(language, TTSProvider.EDGE_TTS)[0]
            else:
                # Get voices by language and gender
                available_voices = tts_manager.get_available_voices(language)
                if not available_voices:
                    # Fallback to Vietnamese
                    available_voices = tts_manager.get_available_voices('vi')
                
                # Filter by gender if specified
                if voice_type in ['male', 'female']:
                    gender_voices = [v for v in available_voices if v.gender == voice_type]
                    if gender_voices:
                        available_voices = gender_voices
                
                selected_voice = available_voices[0] if available_voices else None
            
            if not selected_voice:
                raise Exception("No suitable voice found")
            
            final_voice_id = selected_voice.id
            provider_name = selected_voice.provider.value
            
            # Create TTS for each segment
            audio_segments = []
            total_segments = len(segments)
            
            # Log overview of voice generation task
            logger.info("🎬" + "="*78)
            logger.info(f"🎬 BẮT ĐẦU TẠO LỒNG TIẾNG CHO {total_segments} PHÂN ĐOẠN")
            logger.info(f"🔊 Voice: {selected_voice.name} ({provider_name})")
            logger.info(f"🆔 Voice ID: {final_voice_id}")
            logger.info(f"🎵 Quality: {selected_voice.quality}")
            logger.info(f"⚡ Tốc độ: {speech_rate}x")
            logger.info("🎬" + "="*78)
            
            for i, segment in enumerate(segments):
                progress = 20 + (i * 60 / total_segments)
                
                text = segment['text'].strip()
                start_time = segment['start']
                end_time = segment['end']
                
                # Enhanced logging with dialogue content and timing
                logger.info("="*80)
                logger.info(f"🎤 TẠO LỒNG TIẾNG [{i+1}/{total_segments}] - Thời gian: {start_time:.1f}s → {end_time:.1f}s")
                logger.info(f"📝 Câu thoại: \"{text}\"")
                logger.info("="*80)
                
                processing_tasks[task_id].update({
                    'progress': progress,
                    'current_step': f'🎤 Đang tạo lồng tiếng [{i+1}/{total_segments}]',
                    'current_dialogue': text[:50] + '...' if len(text) > 50 else text,
                    'current_timing': f'{start_time:.1f}s - {end_time:.1f}s'
                })
                
                if not text:
                    logger.info(f"⏭️ Bỏ qua segment {i+1} (không có text)")
                    continue
                
                # Create temp audio file for this segment
                temp_audio = os.path.join(app.config['TEMP_FOLDER'], f"{task_id}_segment_{i}.wav")
                
                # Run TTS using new Multi-AI TTS Manager
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                success = loop.run_until_complete(
                    tts_manager.generate_speech(text, final_voice_id, temp_audio, speech_rate)
                )
                loop.close()
                
                if success and os.path.exists(temp_audio):
                    audio_size = os.path.getsize(temp_audio) / 1024  # KB
                    logger.info(f"✅ THÀNH CÔNG! File audio: {audio_size:.1f}KB")
                    audio_segments.append({
                        'file': temp_audio,
                        'start': segment['start'],
                        'end': segment['end'],
                        'duration': segment['end'] - segment['start']
                    })
                else:
                    logger.error(f"❌ THẤT BẠI! Không thể tạo TTS cho: \"{text[:50]}...\"")
                    
                logger.info("")  # Add blank line for readability
            
            processing_tasks[task_id].update({
                'progress': 85,
                'current_step': 'Combining audio segments...'
            })
            
            # FIXED: Combine all segments into one audio file với volume cố định
            voice_output = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_voice.wav")
            
            if audio_segments:
                logger.info(f"🎛️ Tạo timeline audio với volume cố định: {voice_volume}x")
                
                # Create timeline audio using FFmpeg với volume control
                total_duration = max(seg['end'] for seg in segments)
                
                # PHƯƠNG PHÁP MỚI: Tạo filter_complex cho tất cả segments cùng lúc
                # Này đảm bảo volume cố định và không bị tích lũy
                
                # Prepare all inputs
                inputs = ['-f', 'lavfi', '-i', f'anullsrc=duration={total_duration}:sample_rate=44100:channel_layout=stereo']
                
                for seg_audio in audio_segments:
                    inputs.extend(['-i', seg_audio['file']])
                
                # Build filter complex with fixed volume for each segment
                filter_parts = []
                
                # Apply volume và delay cho từng segment
                for i, seg_audio in enumerate(audio_segments, 1):
                    delay_ms = int(seg_audio["start"] * 1000)
                    # Áp dụng volume cố định theo slider người dùng
                    normalized_volume = voice_volume / 100.0  # Convert từ 0-100 về 0-1
                    filter_parts.append(f'[{i}:a]volume={normalized_volume},adelay={delay_ms}|{delay_ms}[seg{i}]')
                
                # Mix tất cả segments với base silent audio
                if filter_parts:
                    # Tạo danh sách inputs cho amix
                    mix_inputs = '[0:a]'  # Base silent audio
                    for i in range(len(audio_segments)):
                        mix_inputs += f'[seg{i+1}]'
                    
                    # Combine all filters
                    filter_complex = ';'.join(filter_parts)
                    filter_complex += f';{mix_inputs}amix=inputs={len(audio_segments)+1}:duration=first:normalize=0[out]'
                    
                    # Build final command
                    mix_cmd = ['ffmpeg'] + inputs + [
                        '-filter_complex', filter_complex,
                        '-map', '[out]',
                        '-c:a', 'pcm_s16le',  # Uncompressed for better quality
                        voice_output, '-y'
                    ]
                    
                    logger.info(f"🎵 Mixing {len(audio_segments)} segments với volume cố định...")
                    result = subprocess.run(mix_cmd, capture_output=True, text=True)
                    
                    if result.returncode != 0:
                        logger.error(f"Timeline mixing failed: {result.stderr}")
                        # FALLBACK: Use simpler method
                        logger.info("🔄 Fallback: Using simple sequential mixing...")
                        
                        # Create silent base audio
                        silent_cmd = [
                            'ffmpeg', '-f', 'lavfi', '-i', 
                            f'anullsrc=duration={total_duration}:sample_rate=44100:channel_layout=stereo',
                            voice_output, '-y'
                        ]
                        subprocess.run(silent_cmd, capture_output=True)
                        
                        # Mix each segment với volume cố định
                        for seg_audio in audio_segments:
                            temp_output = voice_output.replace('.wav', '_temp.wav')
                            normalized_volume = voice_volume / 100.0
                            mix_cmd = [
                                'ffmpeg', '-i', voice_output, '-i', seg_audio['file'],
                                '-filter_complex', f'[1:a]volume={normalized_volume},adelay={int(seg_audio["start"]*1000)}|{int(seg_audio["start"]*1000)}[delayed];[0:a][delayed]amix=inputs=2:duration=first:normalize=0[out]',
                                '-map', '[out]',
                                temp_output, '-y'
                            ]
                            result = subprocess.run(mix_cmd, capture_output=True)
                            if result.returncode == 0:
                                os.replace(temp_output, voice_output)
                    else:
                        logger.info("✅ Timeline audio created với volume cố định!")
                
                # Cleanup temp files
                for seg_audio in audio_segments:
                    if os.path.exists(seg_audio['file']):
                        os.remove(seg_audio['file'])
            
            processing_tasks[task_id].update({
                'status': 'voice_completed',
                'progress': 100,
                'current_step': 'Voice generation completed',
                'voice_path': voice_output,
                'voice_language': language,
                'voice_type': voice_type,
                'speech_rate': speech_rate,
                'voice_volume': voice_volume
            })
            
            # Log completion summary
            successful_segments = len(audio_segments)
            logger.info("🎉" + "="*78)
            logger.info(f"🎉 HOÀN THÀNH TẠO LỒNG TIẾNG!")
            logger.info(f"✅ Thành công: {successful_segments}/{total_segments} segments")
            if successful_segments < total_segments:
                failed_count = total_segments - successful_segments
                logger.warning(f"❌ Thất bại: {failed_count} segments")
            logger.info("🎉" + "="*78)
            
            logger.info(f"Voice generated for task {task_id}")
            
        except Exception as e:
            logger.error(f"Voice generation error: {e}")
            processing_tasks[task_id].update({
                'status': 'error',
                'error': str(e)
            })
    
    # Start processing in background
    thread = threading.Thread(target=process_tts)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': 'Voice generation started'})

@app.route('/api/create_video_with_voice/<task_id>', methods=['POST'])
def create_video_with_voice(task_id):
    """Tạo video hoàn chỉnh: Generate voice + Create final video"""
    if task_id not in processing_tasks:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json() or {}
    
    # Voice generation settings
    language = data.get('language', 'vi')
    voice_type = data.get('voice_type', 'female')
    voice_id = data.get('voice_id')  # NEW: Specific voice ID from frontend
    speech_rate = data.get('speech_rate', 1.0)
    voice_volume = data.get('voice_volume', 50.0)  # EXTREME volume by default
    
    # Video creation settings
    include_subtitles = data.get('include_subtitles', True)
    include_voice = data.get('include_voice', True)
    subtitle_style = data.get('subtitle_style', {})
    
    # Check if we have subtitle segments
    if 'segments' not in processing_tasks[task_id] and 'srt_path' not in processing_tasks[task_id]:
        return jsonify({'error': 'No subtitle data found. Please generate subtitles or upload SRT first.'}), 400
    
    def process_combined():
        try:
            processing_tasks[task_id].update({
                'status': 'processing_combined',
                'progress': 5,
                'current_step': 'Starting combined process...'
            })
            
            task = processing_tasks[task_id]
            
            # Memory optimization before processing
            import gc
            gc.collect()
            logger.info("Starting combined video processing...")
            
            # Step 1: Generate voice if needed and include_voice is True
            if include_voice and 'voice_path' not in task:
                processing_tasks[task_id].update({
                    'progress': 10,
                    'current_step': 'Generating voice...'
                })
                
                # Get segments from existing data
                segments = task.get('segments', [])
                if not segments and 'srt_path' in task:
                    # Parse SRT file to get segments
                    with open(task['srt_path'], 'r', encoding='utf-8') as f:
                        srt_content = f.read()
                    segments = parse_srt_content(srt_content)
                
                if not segments:
                    raise Exception("No subtitle segments found for voice generation")
                
                logger.info(f"Generating voice with {len(segments)} segments")
                
                # Generate voice with progress updates
                processing_tasks[task_id].update({
                    'progress': 20,
                    'current_step': f'Generating voice for {len(segments)} segments...'
                })
                
                voice_success = generate_voice_internal(task_id, segments, language, voice_type, speech_rate, voice_volume, voice_id)
                
                if not voice_success:
                    raise Exception("Voice generation failed")
                
                # Memory cleanup after voice generation
                import gc
                gc.collect()
                
                processing_tasks[task_id].update({
                    'progress': 60,
                    'current_step': 'Voice generation completed successfully'
                })
            
            # Step 2: Create final video
            processing_tasks[task_id].update({
                'progress': 70,
                'current_step': 'Creating final video...'
            })
            
            task = processing_tasks[task_id]  # Refresh task data
            video_path = task['file_path']
            
            # Prepare paths with proper validation
            srt_path = None
            if include_subtitles:
                srt_path = task.get('srt_path')
                # Check alternative SRT paths if main one doesn't exist
                if not srt_path or not os.path.exists(srt_path):
                    alt_srt_paths = [
                        os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_subtitles.srt"),
                        os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_uploaded.srt"),
                        os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}.srt")
                    ]
                    for alt_path in alt_srt_paths:
                        if os.path.exists(alt_path):
                            srt_path = alt_path
                            logger.info(f"Found SRT at: {srt_path}")
                            break
            
            audio_path = None
            if include_voice:
                audio_path = task.get('voice_path')
                # Check alternative voice paths if main one doesn't exist
                if not audio_path or not os.path.exists(audio_path):
                    alt_audio_paths = [
                        os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_voice.wav"),
                        os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_voice.mp3")
                    ]
                    for alt_path in alt_audio_paths:
                        if os.path.exists(alt_path):
                            audio_path = alt_path
                            logger.info(f"Found voice at: {audio_path}")
                            break
            
            output_path = os.path.join(app.config['OUTPUT_FOLDER'], f"{task_id}_final.mp4")
            
            # Log all paths before processing
            logger.info(f"Final video creation paths for task {task_id}:")
            logger.info(f"  Video: {video_path} (exists: {os.path.exists(video_path)})")
            logger.info(f"  Audio: {audio_path} (exists: {os.path.exists(audio_path) if audio_path else False})")
            logger.info(f"  SRT: {srt_path} (exists: {os.path.exists(srt_path) if srt_path else False})")
            logger.info(f"  Output: {output_path}")
            
            processing_tasks[task_id].update({
                'progress': 80,
                'current_step': 'Combining video, audio and subtitles...'
            })
            
            # Verify video exists
            if not os.path.exists(video_path):
                raise Exception(f"Source video not found: {video_path}")
            
            # Combine everything
            success = combine_video_audio_subtitles(
                video_path, audio_path, srt_path, output_path, subtitle_style, voice_volume
            )
            
            if success:
                processing_tasks[task_id].update({
                    'status': 'completed',
                    'progress': 100,
                    'current_step': 'Video with voice created successfully!',
                    'final_video_path': output_path
                })
                logger.info(f"Combined video created for task {task_id}: {output_path}")
            else:
                raise Exception("Failed to create final video")
                
        except Exception as e:
            logger.error(f"Combined video creation error: {e}")
            processing_tasks[task_id].update({
                'status': 'error',
                'error': str(e)
            })
    
    # Start processing in background
    thread = threading.Thread(target=process_combined)
    thread.daemon = True
    thread.start()
    
    return jsonify({'message': 'Combined video creation started', 'steps': ['Generate Voice', 'Create Video']})

@app.route('/api/create_final_video/<task_id>', methods=['POST'])
def create_final_video(task_id):
    """Alias for create_video_with_voice for compatibility"""
    return create_video_with_voice(task_id)

@app.route('/api/status/<task_id>')
def get_status(task_id):
    """Lấy trạng thái xử lý"""
    if task_id not in processing_tasks:
        return jsonify({'error': 'Task not found'}), 404
    
    return jsonify(processing_tasks[task_id])

@app.route('/api/download/<task_id>/<file_type>')
def download_file(task_id, file_type):
    """Download file results"""
    if task_id not in processing_tasks:
        return jsonify({'error': 'Task not found'}), 404
    
    task = processing_tasks[task_id]
    
    if file_type == 'srt' and 'srt_path' in task:
        return send_file(task['srt_path'], as_attachment=True)
    elif file_type == 'voice' and 'voice_path' in task:
        return send_file(task['voice_path'], as_attachment=True)
    elif file_type == 'final' and 'final_video_path' in task:
        return send_file(task['final_video_path'], as_attachment=True)
    else:
        return jsonify({'error': 'File not found'}), 404

@app.route('/api/gpu_status')
def gpu_status():
    """Lấy thông tin GPU"""
    gpu_available = torch.cuda.is_available()
    gpu_count = torch.cuda.device_count() if gpu_available else 0
    gpu_name = torch.cuda.get_device_name(0) if gpu_available else "Not available"
    
    return jsonify({
        'gpu_available': gpu_available,
        'gpu_count': gpu_count,
        'gpu_name': gpu_name,
        'device': device
    })

@app.route('/api/cleanup', methods=['POST'])
def cleanup():
    """Dọn dẹp files cũ"""
    try:
        current_time = time.time()
        cleaned_count = 0
        
        # Cleanup old tasks (older than 24 hours)
        old_tasks = []
        for task_id, task in processing_tasks.items():
            if current_time - task.get('created_at', 0) > 86400:  # 24 hours
                old_tasks.append(task_id)
        
        for task_id in old_tasks:
            task = processing_tasks[task_id]
            
            # Remove files
            for file_key in ['file_path', 'srt_path', 'voice_path', 'final_video_path']:
                if file_key in task and os.path.exists(task[file_key]):
                    os.remove(task[file_key])
                    cleaned_count += 1
            
            del processing_tasks[task_id]
        
        # Cleanup temp files
        for temp_file in os.listdir(app.config['TEMP_FOLDER']):
            temp_path = os.path.join(app.config['TEMP_FOLDER'], temp_file)
            if os.path.isfile(temp_path):
                file_age = current_time - os.path.getctime(temp_path)
                if file_age > 3600:  # 1 hour
                    os.remove(temp_path)
                    cleaned_count += 1
        
        return jsonify({
            'message': f'Cleaned up {cleaned_count} files',
            'cleaned_tasks': len(old_tasks)
        })
        
    except Exception as e:
        logger.error(f"Cleanup error: {e}")
        return jsonify({'error': 'Cleanup failed'}), 500

@app.route('/api/voices')
def get_available_voices():
    """Get available voices from all TTS providers"""
    try:
        language = request.args.get('language')
        provider = request.args.get('provider')
        
        # Convert provider string to enum if provided
        provider_enum = None
        if provider:
            try:
                provider_enum = TTSProvider(provider)
            except ValueError:
                return jsonify({'error': f'Invalid provider: {provider}'}), 400
        
        voices = tts_manager.get_available_voices(language, provider_enum)
        
        # Convert voices to JSON-serializable format
        voices_data = []
        for voice in voices:
            voices_data.append({
                'id': voice.id,
                'name': voice.name,
                'language': voice.language,
                'gender': voice.gender,
                'provider': voice.provider.value,
                'quality': voice.quality,
                'description': voice.description,
                'sample_rate': voice.sample_rate
            })
        
        # Group by provider for better organization
        providers_data = {}
        for voice in voices_data:
            provider_key = voice['provider']
            if provider_key not in providers_data:
                providers_data[provider_key] = {
                    'name': provider_key.replace('_', ' ').title(),
                    'voices': []
                }
            providers_data[provider_key]['voices'].append(voice)
        
        return jsonify({
            'providers': providers_data,
            'total_voices': len(voices_data),
            'available_providers': list(providers_data.keys())
        })
        
    except Exception as e:
        logger.error(f"Error getting voices: {e}")
        return jsonify({'error': 'Failed to get voices'}), 500

@app.route('/api/providers')
def get_tts_providers():
    """Get available TTS providers with their status"""
    try:
        providers_info = []
        
        for provider in TTSProvider:
            provider_voices = tts_manager.get_available_voices(provider=provider)
            is_available = len(provider_voices) > 0
            
            # Check API key status for premium providers
            requires_api_key = provider in [TTSProvider.OPENAI_TTS, TTSProvider.ELEVENLABS, TTSProvider.GOOGLE_TTS, TTSProvider.AZURE_TTS]
            api_key_configured = bool(tts_manager.api_keys.get(provider)) if requires_api_key else True
            
            providers_info.append({
                'id': provider.value,
                'name': provider.value.replace('_', ' ').title(),
                'available': is_available,
                'voice_count': len(provider_voices),
                'requires_api_key': requires_api_key,
                'api_key_configured': api_key_configured,
                'status': 'ready' if (is_available and api_key_configured) else 'requires_setup'
            })
        
        return jsonify({
            'providers': providers_info,
            'total_providers': len(providers_info)
        })
        
    except Exception as e:
        logger.error(f"Error getting providers: {e}")
        return jsonify({'error': 'Failed to get providers'}), 500

if __name__ == '__main__':
    logger.info(f"Starting AI Video Editor on device: {device}")
    logger.info(f"GPU Available: {torch.cuda.is_available()}")
    
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True) 