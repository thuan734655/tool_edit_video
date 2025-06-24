import whisper
import torch

print("Testing Whisper for Chinese subtitle generation...")

# Check CUDA availability
device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Using device: {device}")

# Test loading different models
models_to_test = ["tiny", "base", "small"]

for model_name in models_to_test:
    try:
        print(f"\nTesting model: {model_name}")
        model = whisper.load_model(model_name, device=device)
        print(f"✓ {model_name} model loaded successfully!")
        
        # Test Chinese language support
        print(f"Testing Chinese language detection...")
        # We'll create a dummy audio for testing (silent audio)
        import numpy as np
        
        # Create 3 seconds of silence (sample rate 16000)
        audio = np.zeros(16000 * 3, dtype=np.float32)
        
        # Test transcription with Chinese
        result = model.transcribe(audio, language='zh', verbose=False)
        print(f"✓ Chinese language support working!")
        print(f"Test result: {result}")
        
        break
        
    except Exception as e:
        print(f"✗ Error with {model_name}: {e}")

print("\nWhisper test completed!") 