import os
from groq import Groq
from dotenv import load_dotenv
import json
import re
load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def generate_summary(text):
    try:
        response = client.chat.completions.create(
             model="llama-3.1-8b-instant",    # ✅ your available model
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful study assistant."
                },
                {
                    "role": "user",
                    "content": f"Summarize the following text into short bullet points:\n\n{text[:1500]}"
                }
            ],
            temperature=0.5,
            max_tokens=500
        )

        return response.choices[0].message.content

    except Exception as e:
        return f"Error: {str(e)}"
    

def generate_flashcards(text):
    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {
                    "role": "user",
                    "content": f"Create 5 flashcards (Q&A format) from this:\n\n{text[:1500]}"
                }
            ],
            max_tokens=500
        )

        return response.choices[0].message.content

    except Exception as e:
        return f"Error: {str(e)}"
    
def generate_quiz(text, difficulty="medium"):
    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {
                    "role": "user",
                    "content": f"""
Generate 5 {difficulty} MCQs in STRICT JSON format only.

Return ONLY JSON like this:
[
  {{
    "question": "...",
    "options": ["A. ...", "B. ...", "C. ...", "D. ..."],
    "answer": "A"
  }}
]

Text:
{text[:1500]}
"""
                }
            ],
            max_tokens=800
        )

        content = response.choices[0].message.content

        # 🔥 Extract JSON safely
        json_match = re.search(r"\[.*\]", content, re.DOTALL)

        if not json_match:
            return {"error": "Invalid JSON format from AI"}

        quiz_json = json_match.group(0)

        return json.loads(quiz_json)

    except Exception as e:
        return {"error": str(e)}