import requests
import json
import re


# ============================================================
# LOCAL QWEN CONFIGURATION
# ============================================================

QWEN_API_URL = "http://127.0.0.1:8080/v1/chat/completions"
QWEN_MODEL = "Qwen3-4B"


# ============================================================
# QWEN API CALL
# ============================================================

def ask_qwen(prompt, system_prompt=None, max_tokens=1000, temperature=0.7):
    """
    Send a prompt to the locally running Qwen3-4B model.
    No Gemini API key or internet connection is required.
    """

    if system_prompt is None:
        system_prompt = (
            "You are an intelligent, professional AI interview assistant. "
            "Give accurate, useful and natural answers."
        )

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": prompt
        }
    ]

    payload = {
        "model": QWEN_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,

        # Qwen3 can use a reasoning mode.
        # For your application we want direct answers.
        "chat_template_kwargs": {
            "enable_thinking": False
        }
    }

    try:
        response = requests.post(
            QWEN_API_URL,
            json=payload,
            timeout=180
        )

        response.raise_for_status()

        data = response.json()

        return data["choices"][0]["message"]["content"].strip()

    except requests.exceptions.ConnectionError:
        print("\nERROR: Qwen server is not running.")
        print("Start it using:")
        print(
            'llama-server -m "models\\Qwen3-4B-Q4_K_M.gguf" '
            '--host 127.0.0.1 --port 8080 --jinja'
        )
        return ""

    except requests.exceptions.Timeout:
        print("\nERROR: Qwen took too long to respond.")
        return ""

    except Exception as e:
        print(f"\nERROR communicating with Qwen: {e}")
        return ""


# ============================================================
# JSON CLEANER
# ============================================================

def clean_json_response(text):
    """
    Extract JSON from the AI response.
    """

    if not text:
        return ""

    text = text.strip()

    # Remove markdown code blocks
    text = re.sub(r"```json\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"```\s*", "", text)

    text = text.strip()

    # Find JSON object
    object_start = text.find("{")
    object_end = text.rfind("}")

    if object_start != -1 and object_end != -1:
        return text[object_start:object_end + 1]

    # Find JSON array
    array_start = text.find("[")
    array_end = text.rfind("]")

    if array_start != -1 and array_end != -1:
        return text[array_start:array_end + 1]

    return text


# ============================================================
# 1. GENERATE INTERVIEW QUESTIONS
# ============================================================

def generate_questions(
    job_role,
    difficulty,
    num_questions=5,
    category="mixed"
):
    """
    Generate interview questions using local Qwen.
    """

    system_prompt = """
You are an expert professional interviewer.

Your job is to create realistic interview questions for candidates.

Always follow the requested role, difficulty and category.

Return ONLY valid JSON.
Do not add explanations.
Do not use markdown.
"""

    prompt = f"""
Generate exactly {num_questions} interview questions.

Job Role:
{job_role}

Difficulty:
{difficulty}

Category:
{category}

Rules:

If category is "mixed":
Include a suitable mixture of technical, behavioral and situational questions.

If category is "technical":
Focus only on technical questions.

If category is "behavioral":
Focus only on behavioral questions.

If category is "hr":
Focus on HR/general interview questions.

Return ONLY this JSON format:

[
    {{
        "id": 1,
        "question": "Your question here?",
        "type": "technical"
    }},
    {{
        "id": 2,
        "question": "Your question here?",
        "type": "behavioral"
    }}
]

Make sure there are exactly {num_questions} questions.
"""

    response = ask_qwen(
        prompt,
        system_prompt=system_prompt,
        max_tokens=1500,
        temperature=0.7
    )

    try:

        cleaned = clean_json_response(response)

        questions = json.loads(cleaned)

        if not isinstance(questions, list):
            raise ValueError("AI did not return a list")

        # Make sure we don't exceed requested number
        questions = questions[:num_questions]

        return questions

    except Exception as e:

        print(f"Error generating questions: {e}")

        # Safe fallback questions
        fallback = [
            {
                "id": 1,
                "question": f"Tell me about yourself and why you're interested in the {job_role} role.",
                "type": "behavioral"
            },
            {
                "id": 2,
                "question": f"What technical skills do you have that are relevant to {job_role}?",
                "type": "technical"
            },
            {
                "id": 3,
                "question": "Describe a challenging project you have worked on.",
                "type": "behavioral"
            },
            {
                "id": 4,
                "question": f"Where do you see yourself in five years as a {job_role}?",
                "type": "hr"
            },
            {
                "id": 5,
                "question": "What is your biggest strength and weakness?",
                "type": "hr"
            }
        ]

        return fallback[:num_questions]


# ============================================================
# 2. EVALUATE USER ANSWER
# ============================================================

def evaluate_answer(question, user_answer, job_role):
    """
    Evaluate candidate's interview answer using local Qwen.
    """

    if not user_answer or len(user_answer.strip()) < 10:

        return {
            "score": 1,
            "strengths": [
                "Attempted the question"
            ],
            "weaknesses": [
                "Answer is too short or empty",
                "Lacks detail and explanation"
            ],
            "ideal_answer": (
                "A good answer should be detailed, specific "
                "and directly address the question with an example."
            ),
            "tips": [
                "Take time to think before answering",
                "Provide specific examples",
                "Structure your answer clearly"
            ]
        }

    system_prompt = """
You are an expert technical interviewer and interview evaluator.

Evaluate answers fairly.

Consider:
- Correctness
- Relevance
- Technical understanding
- Communication
- Examples
- Completeness

Give a score from 1 to 10.

Return ONLY valid JSON.
Do not use markdown.
Do not add explanations outside JSON.
"""

    prompt = f"""
Evaluate this candidate's interview answer.

Job Role:
{job_role}

Question:
{question}

Candidate Answer:
{user_answer}

Return exactly this JSON format:

{{
    "score": 7,
    "strengths": [
        "strength point 1",
        "strength point 2"
    ],
    "weaknesses": [
        "weakness point 1",
        "weakness point 2"
    ],
    "ideal_answer": "A comprehensive ideal answer in 3-5 sentences.",
    "tips": [
        "improvement tip 1",
        "improvement tip 2"
    ]
}}

Important:
- Score must be an integer from 1 to 10.
- Evaluate the actual answer.
- Do not give a high score just because the answer is long.
- Do not give a low score if the answer is short but correct.
"""

    response = ask_qwen(
        prompt,
        system_prompt=system_prompt,
        max_tokens=1200,
        temperature=0.4
    )

    try:

        cleaned = clean_json_response(response)

        feedback = json.loads(cleaned)

        score = int(feedback.get("score", 5))

        feedback["score"] = max(1, min(10, score))

        return feedback

    except Exception as e:

        print(f"Error evaluating answer: {e}")

        return {
            "score": 5,
            "strengths": [
                "Attempted the question"
            ],
            "weaknesses": [
                "Could not fully evaluate the answer"
            ],
            "ideal_answer": (
                "Provide a structured answer explaining the concept "
                "with a relevant example."
            ),
            "tips": [
                "Be specific",
                "Use structured points"
            ]
        }


# ============================================================
# 3. OVERALL INTERVIEW FEEDBACK
# ============================================================

def generate_overall_feedback(job_role, responses):
    """
    Generate overall interview performance feedback.
    """

    qa_text = ""

    for i, r in enumerate(responses, 1):

        qa_text += (
            f"\nQ{i}: {r['question']}\n"
            f"A{i}: {r['answer']}\n"
            f"Score: {r['feedback']['score']}/10\n"
        )

    system_prompt = """
You are a professional interview coach.

Analyze the candidate's complete interview performance.

Return ONLY valid JSON.
Do not use markdown.
Do not add explanations outside JSON.
"""

    prompt = f"""
Analyze this interview.

Job Role:
{job_role}

Interview Performance:
{qa_text}

Return exactly this JSON format:

{{
    "overall_rating": "Good",
    "summary": "2-3 sentence performance summary.",
    "top_strengths": [
        "strength 1",
        "strength 2"
    ],
    "areas_to_improve": [
        "area 1",
        "area 2"
    ],
    "preparation_tips": [
        "tip 1",
        "tip 2"
    ],
    "recommended_topics_to_study": [
        "topic 1",
        "topic 2"
    ]
}}
"""

    response = ask_qwen(
        prompt,
        system_prompt=system_prompt,
        max_tokens=1200,
        temperature=0.5
    )

    try:

        cleaned = clean_json_response(response)

        return json.loads(cleaned)

    except Exception as e:

        print(f"Error generating overall feedback: {e}")

        return {
            "overall_rating": "Good",
            "summary": (
                "You completed the interview. "
                "Keep practicing to improve your confidence and skills."
            ),
            "top_strengths": [
                "Completed the interview"
            ],
            "areas_to_improve": [
                "Add more depth to your answers"
            ],
            "preparation_tips": [
                "Practice regularly",
                "Use the STAR method for behavioral questions"
            ],
            "recommended_topics_to_study": [
                "Core concepts related to your job role"
            ]
        }


# ============================================================
# 4. ASK AI / MODEL ANSWER
# ============================================================

def generate_ai_model_answer(
    question,
    job_role="Software Developer",
    experience_level="Fresher"
):
    """
    Generate a natural interview answer and guidance.
    """

    system_prompt = """
You are an expert technical interviewer, career coach
and interview preparation assistant.

Give practical, natural and realistic answers.

The answer should sound like something a real candidate
could actually say during an interview.

Return ONLY valid JSON.
Do not use markdown.
Do not add explanations outside JSON.
"""

    prompt = f"""
A candidate wants help answering this interview question.

Job Role:
{job_role}

Experience Level:
{experience_level}

Interview Question:
{question}

Create a strong 10/10 interview answer.

The answer should:
- Sound natural when spoken
- Be professional
- Be suitable for the candidate's experience level
- Directly answer the question
- Include an example where appropriate
- Avoid unrealistic claims

Return exactly:

{{
    "model_answer": "Complete natural ready-to-speak answer here...",
    "key_points": [
        "Key point 1",
        "Key point 2",
        "Key point 3"
    ],
    "mistakes_to_avoid": [
        "Common mistake 1",
        "Common mistake 2"
    ],
    "potential_followups": [
        "Follow-up question 1",
        "Follow-up question 2"
    ]
}}
"""

    response = ask_qwen(
        prompt,
        system_prompt=system_prompt,
        max_tokens=1500,
        temperature=0.7
    )

    try:

        cleaned = clean_json_response(response)

        return json.loads(cleaned)

    except Exception as e:

        print(f"Error generating AI model answer: {e}")

        return {
            "model_answer": (
                f"When answering '{question}' for a {job_role} "
                "position, begin by directly addressing the question, "
                "give a relevant example from your projects or experience, "
                "and finish by explaining what you learned."
            ),
            "key_points": [
                "Directly address the question",
                "Use a concrete example",
                "Keep your answer structured"
            ],
            "mistakes_to_avoid": [
                "Giving vague answers",
                "Making unrealistic claims"
            ],
            "potential_followups": [
                "Can you give an example?",
                "How would you handle a challenge related to this?"
            ]
        }