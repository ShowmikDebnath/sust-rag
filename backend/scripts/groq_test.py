"""
Compare Groq models on English and Bangla questions about a notice.
Run from the backend folder:
    python -m scripts.groq_test
"""
from groq import Groq

from app.core.config import settings

client = Groq(api_key=settings.groq_api_key)

# Models to compare. Edit this list if Groq's list changes.
MODELS = ["openai/gpt-oss-120b", "qwen/qwen3.8-27b"]

# A short piece of notice text, like what retrieval will hand to the model.
CONTEXT = """Masters in Information Technology
1st Year 2nd Semester/M2 Final Exam Routine (Revised)
Date: 16/11/2026
Wednesday, November 25, 2026 5.30-08.30 Advanced Software Engineering and Project Management
Monday, November 30, 2026 5.30-08.30 Research Methodology
Saturday, December 5, 2026 5.30-08.30 Machine Learning and Neural Network
Thursday, December 10, 2026 5.30-08.30 Cloud Computing"""

# One English and one Bangla question about the same context.
QUESTIONS = [
    "When is the Cloud Computing exam?",
    "মেশিন লার্নিং পরীক্ষা কবে হবে?",
]

# Rules for the model: answer only from the context, and admit if unsure.
SYSTEM = (
    "Answer using only the notice text. Include directly relevant details from the notice, such as the day, date, time, venue, and amount etc.. "
    "Do not add details that are not written in the notice."
    " If the answer is not in it, "
    "say you do not know. Reply in the same language as the question."
)

for model in MODELS:
    print(f"\n===== {model} =====")
    for question in QUESTIONS:
        try:
            reply = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user",
                     "content": f"Notice:\n{CONTEXT}\n\nQuestion: {question}"},
                ],
            )
            print(f"\nQ: {question}\nA: {reply.choices[0].message.content}")
        except Exception as error:
            # Print the error instead of crashing, so one failure
            # does not stop the comparison.
            print(f"\nQ: {question}\nERROR: {error}")


