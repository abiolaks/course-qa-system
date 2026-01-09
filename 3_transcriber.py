# 3_transcriber.py
"""
Transcribe audio to text using Whisper
"""
import whisper
import torch

class Transcriber:
    def __init__(self, model_size: str = "base"):
        """
        model_size: "tiny", "base", "small", "medium", "large"
        Smaller = faster, less accurate
        Larger = slower, more accurate
        """
        print(f"⏳ Loading Whisper {model_size} model...")
        self.model = whisper.load_model(model_size)
        print(f"✅ Model loaded!")
    
    def transcribe(self, audio_path: str) -> str:
        """Transcribe audio file to text"""
        print(f"🎤 Transcribing {audio_path}...")
        
        # Whisper does the hard work
        result = self.model.transcribe(audio_path)
        transcript = result["text"]
        
        print(f"✅ Transcription complete!")
        print(f"📝 Transcript length: {len(transcript)} characters")
        return transcript

# Test with a sample audio
if __name__ == "__main__":
    # Quick test with whisper
    transcriber = Transcriber("base")
    
    # You can test with a short audio file
    # transcript = transcriber.transcribe("sample_audio.mp3")
    # print(f"Sample: {transcript[:200]}...")
    
    print("Transcriber ready for use!")