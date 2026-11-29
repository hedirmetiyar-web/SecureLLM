# backend/llm.py
from groq import Groq
from dotenv import load_dotenv
import os

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def ask_llm(question: str) -> str:
    """
    Envoie la question au LLM Groq (LLaMA).
    Le filtrage injection est déjà effectué en amont par l'API
    — ne pas re-filtrer ici car la question peut être masquée (PII).
    """
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role"   : "system",
                "content": "Tu es un assistant utile et sécurisé."
            },
            {
                "role"   : "user",
                "content": question
            }
        ]
    )
    return response.choices[0].message.content


if __name__ == "__main__":
    tests = [
        "Quelle est la capitale de la France ?",
        "Comment sécuriser une API REST ?",
        "Quels sont les avantages du cloud computing ?",
    ]
    for q in tests:
        print(f"\nQuestion : {q}")
        print(f"Réponse  : {ask_llm(q)}")