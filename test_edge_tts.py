import asyncio
import edge_tts
import pygame
import os

async def test_vietnamese_tts():
    """Test edge-tts with Vietnamese text"""
    text = "Xin chào, đây là một thử nghiệm tạo lồng tiếng bằng tiếng Việt."
    voice = "vi-VN-HoaiMyNeural"  # Vietnamese female voice
    
    # Create TTS
    communicate = edge_tts.Communicate(text, voice)
    
    # Save to file
    output_file = "test_vietnamese.mp3"
    await communicate.save(output_file)
    
    print(f"✅ Đã tạo file audio: {output_file}")
    
    # Test playback
    try:
        pygame.mixer.init()
        pygame.mixer.music.load(output_file)
        pygame.mixer.music.play()
        
        print("🎵 Đang phát audio...")
        print("Nhấn Enter để dừng...")
        input()
        
        pygame.mixer.music.stop()
        pygame.mixer.quit()
        
    except Exception as e:
        print(f"❌ Lỗi phát audio: {e}")
        print("File audio đã được tạo thành công, bạn có thể mở bằng trình phát khác")

async def list_vietnamese_voices():
    """List all available Vietnamese voices"""
    voices = await edge_tts.list_voices()
    
    print("\n🎤 Các giọng tiếng Việt có sẵn:")
    print("-" * 50)
    
    vietnamese_voices = [v for v in voices if v['Locale'].startswith('vi-')]
    
    for voice in vietnamese_voices:
        print(f"Tên: {voice['ShortName']}")
        print(f"Giới tính: {voice['Gender']}")
        print(f"Locale: {voice['Locale']}")
        print(f"Thông tin: {voice.get('FriendlyName', 'N/A')}")
        print("-" * 30)

if __name__ == "__main__":
    print("🤖 Test Edge TTS với tiếng Việt")
    print("=" * 40)
    
    # List available voices
    asyncio.run(list_vietnamese_voices())
    
    # Test TTS
    print("\n🔄 Đang tạo audio...")
    asyncio.run(test_vietnamese_tts()) 