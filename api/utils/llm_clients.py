import os
import google.generativeai as genai
from groq import Groq
import anthropic
from typing import List, Dict, Optional
import json

class LLMClient:
    def __init__(self, provider: str = "gemini"):
        self.provider = provider
        self._init_client()
    
    def _init_client(self):
        if self.provider == "gemini":
            genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
            self.model = genai.GenerativeModel('gemini-pro')
        
        elif self.provider == "groq":
            self.client = Groq(api_key=os.getenv('GROQ_API_KEY'))
            self.model = "mixtral-8x7b-32768"
        
        elif self.provider == "anthropic":
            self.client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
            self.model = "claude-3-haiku-20240307"
    
    def generate_slide_outline(self, query: str, context: str, slide_count: int = 5) -> Dict:
        """Generate presentation outline from context"""
        
        prompt = f"""
        You are Mr. Clarke's Automated Briefing Generator. Based on the following documents,
        create a detailed presentation outline about: {query}
        
        Retrieved Documents Context:
        {context}
        
        Generate a {slide_count}-slide presentation outline with:
        1. Title slide
        2. Introduction (2-3 key points)
        3. Main content slides (bullet points)
        4. Conclusion slide
        5. References slide with source citations
        
        Format the response as valid JSON with this structure:
        {{
            "title": "Presentation Title",
            "slides": [
                {{
                    "type": "title",
                    "title": "Slide Title",
                    "content": ["bullet point 1", "bullet point 2"]
                }},
                // more slides...
            ],
            "references": [
                {{
                    "source": "filename.pdf",
                    "page": 5,
                    "snippet": "quoted text"
                }}
            ]
        }}
        
        IMPORTANT: Only return valid JSON, no other text.
        """
        
        if self.provider == "gemini":
            return self._generate_gemini(prompt)
        elif self.provider == "groq":
            return self._generate_groq(prompt)
        elif self.provider == "anthropic":
            return self._generate_anthropic(prompt)
    
    def _generate_gemini(self, prompt: str) -> Dict:
        response = self.model.generate_content(prompt)
        # Extract JSON from response
        text = response.text
        # Find JSON between triple backticks if present
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]
        
        return json.loads(text.strip())
    
    def _generate_groq(self, prompt: str) -> Dict:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        text = response.choices[0].message.content
        return json.loads(text)
    
    def _generate_anthropic(self, prompt: str) -> Dict:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4000,
            messages=[{"role": "user", "content": prompt}]
        )
        text = response.content[0].text
        return json.loads(text)