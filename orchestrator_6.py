# 5_orchestrator.py
"""
Orchestrator that connects all services together
"""
import os
from pathlib import Path

class CourseQAOrchestrator:
    def __init__(self, azure_connection_string: str):
        # Import and initialize services
        from azure_downloader_1 import AzureDownloader
        from audio_extractor_2 import AudioExtractor
        from transcriber_3 import Transcriber
        from qa_generator_4 import QAGenerator
        
        self.downloader = AzureDownloader(azure_connection_string)
        self.extractor = AudioExtractor()
        self.transcriber = Transcriber("base")  # Using base model for speed
        self.qa_generator = QAGenerator()
    
    def process_course(self, container: str, filename: str, output_dir: str = "output") -> dict:
        """
        Full pipeline: Download → Extract → Transcribe → Generate Q&A
        """
        print(f"\n Starting processing: {filename}")
        print("=" * 50)
        
        # Step 1: Download
        print("\n1️ DOWNLOADING FROM AZURE")
        local_file = self.downloader.download_to_temp(container, filename)
        
        # Step 2: Extract audio
        print("\n2️ EXTRACTING AUDIO")
        audio_file = self.extractor.extract_audio(local_file)
        
        # Step 3: Transcribe
        print("\n3️ TRANSCRIBING AUDIO")
        transcript = self.transcriber.transcribe(audio_file)
        
        # Step 4: Generate Q&A
        print("\n4️ GENERATING Q&A")
        qa_results = self.qa_generator.generate_qa(transcript, num_questions=5)
        
        # Step 5: Save results
        print("\n5️ SAVING RESULTS")
        self._save_results(filename, transcript, qa_results, output_dir)
        
        # Cleanup temporary files
        self._cleanup_files([local_file, audio_file])
        
        print("\n PROCESSING COMPLETE!")
        return {
            "transcript": transcript,
            "qa": qa_results,
            "output_dir": output_dir
        }
    
    def _save_results(self, filename: str, transcript: str, qa: dict, output_dir: str):
        """Save transcript and Q&A to files"""
        # Create output directory
        Path(output_dir).mkdir(exist_ok=True)
        
        # Save transcript
        base_name = Path(filename).stem
        transcript_file = Path(output_dir) / f"{base_name}_transcript.txt"
        with open(transcript_file, "w", encoding="utf-8") as f:
            f.write(transcript)
        
        # Save Q&A
        qa_file = Path(output_dir) / f"{base_name}_qa.json"
        import json
        with open(qa_file, "w", encoding="utf-8") as f:
            json.dump(qa, f, indent=2)
        
        print(f" Transcript saved: {transcript_file}")
        print(f" Q&A saved: {qa_file}")
    
    def _cleanup_files(self, files: list):
        """Clean up temporary files"""
        for file in files:
            try:
                if os.path.exists(file):
                    os.remove(file)
                    print(f" Cleaned up: {file}")
            except:
                pass

# Simple test runner
if __name__ == "__main__":
    # Configuration
    AZURE_CONNECTION_STRING = "DefaultEndpointsProtocol=https;AccountName=lmsvideostore;AccountKey=s5Zuy6pPkxemGTv5Hp5xsZ/F6jFdLYfJ1LU5SCzNiypqYwxrzO1XOqAvpJw+yrppLd36GPYfVkPq+AStSF++ow==;EndpointSuffix=core.windows.net"
    CONTAINER = "course"
    TEST_FILE = "sample1.mp4"  # Replace with your test file
    
    print(" Testing the orchestrator...")
    
    # Create orchestrator
    orchestrator = CourseQAOrchestrator(AZURE_CONNECTION_STRING)
    
    # Run pipeline
    try:
        results = orchestrator.process_course(CONTAINER, TEST_FILE)
        print(f"\n Success! Check 'output' directory for results.")
        
        # Print a sample question
        if "qa" in results and "questions" in results["qa"]:
            first_q = results["qa"]["questions"][0]
            print(f"\n📋 Sample Question:")
            print(f"Q: {first_q.get('question', 'No question')}")
            print(f"A: {first_q.get('correct_answer', 'No answer')}")
            
    except Exception as e:
        print(f" Error: {e}")
        print("\nTroubleshooting:")
        print("1. Check Azure connection string")
        print("2. Make sure file exists in Azure")
        print("3. Ensure Ollama is running (ollama serve)")
        print("4. Check if you have FFmpeg installed for audio extraction")