# 4_qa_generator.py
"""
Generate Q&A from text using Ollama
"""
import requests
import json

class QAGenerator:
    def __init__(self, ollama_url: str = "http://localhost:11434"):
        self.ollama_url = ollama_url
    
    def check_ollama_running(self) -> bool:
        """Check if Ollama is running"""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def generate_qa(self, transcript: str, num_questions: int = 5) -> dict:
        """Generate questions from transcript"""
        
        # Check Ollama
        if not self.check_ollama_running():
            raise Exception(" Ollama not running! Start it with: ollama serve")
        
        # Simple prompt - clear instructions work best
        prompt = f"""
        Take the role of a professional instructor with 10yrs of experience and Create {num_questions} multiple-choice questions from this educational content:
        
        {transcript[:3000]}  # Limit to avoid overwhelming
        
        For each question:
        1. Write a clear question
        2. Provide 4 options (A, B, C, D) , which will be one correct answers and 3 distrators
        3. Give the correct answer
        4. Give a brief explanation
        5. All incorrect options must be clearly wrong
        6. No vague or generic wording
        7. Very important - No duplicate options - 
        
        Format as JSON:
        {{
            "questions": [
                {{
                    "question": "What is...?",
                    "options": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
                    "correct_answer": "A",
                    "explanation": "..."
                }}
            ]
        }}
        """
        
        
        # Call Ollama
        print("🤖 Generating Q&A with Ollama...")
        response = requests.post(
            f"{self.ollama_url}/api/generate",
            json={
                "model": "qwen3:0.6b",  # or mistral, llama2, etc.
                "prompt": prompt,
                "stream": False
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            response_text = result.get("response", "")
            
            # Try to parse JSON (models sometimes add extra text)
            try:
                # Find JSON in response
                start = response_text.find('{')
                end = response_text.rfind('}') + 1
                json_str = response_text[start:end]
                qa_data = json.loads(json_str)
                
                print(f" Generated {len(qa_data.get('questions', []))} questions")
                return qa_data
                
            except json.JSONDecodeError:
                print(" Could not parse JSON, returning raw response")
                return {"raw_response": response_text}
        else:
            raise Exception(f"Ollama error: {response.status_code}")

# Test
if __name__ == "__main__":
    generator = QAGenerator()
    
    # Check Ollama
    if generator.check_ollama_running():
        print(" Ollama is running!")
        
        # Test with a small transcript
        test_transcript = """
        Machine learning is a subset of artificial intelligence that enables 
        computers to learn from data without being explicitly programmed. 
        There are three main types: supervised, unsupervised, and reinforcement learning.
        """
        
        qa = generator.generate_qa(test_transcript, 2)
        print(f"Sample question: {qa}")
    else:
        print(" Ollama not detected. Install from: https://ollama.ai")
        print("Then run: ollama pull llama3")