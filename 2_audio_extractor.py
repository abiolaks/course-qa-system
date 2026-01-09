# 2_audio_extractor.py
"""
Extract audio from video files
"""
import os
from moviepy.editor import VideoFileClip

class AudioExtractor:
    def extract_audio(self, video_path: str) -> str:
        """Extract audio from video file"""
        
        # Check if it's already audio
        if video_path.lower().endswith(('.mp3', '.wav', '.m4a')):
            print(f"✅ File is already audio: {video_path}")
            return video_path
        
        # Create output filename
        audio_path = video_path.rsplit('.', 1)[0] + '.mp3'
        
        # Extract audio
        print(f"📼 Extracting audio from {video_path}...")
        video = VideoFileClip(video_path)
        video.audio.write_audiofile(audio_path, verbose=False, logger=None)
        video.close()
        
        print(f"✅ Audio saved to: {audio_path}")
        return audio_path

# Test with a sample video
if __name__ == "__main__":
    extractor = AudioExtractor()
    
    # Test with a small sample video (you need a test video)
    # For now, just verify the code works
    print("AudioExtractor ready!")
    print("To test: audio = extractor.extract_audio('videoplayback (1).mp4')")