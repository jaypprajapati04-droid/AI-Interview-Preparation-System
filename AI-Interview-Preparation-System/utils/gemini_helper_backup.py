import google.generativeai as genai
import json
import re
from config import Config

# Configure Gemini
genai.configure(api_key=Config.GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')


def clean_json_response(text):
    """Clean AI response to extract valid JSON"""
    text = text.strip()
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```\s*', '', text)
    text = text.strip()
    return text


def generate_questions(job_role, difficulty, num_questions=5, category="mixed"):
    """Generate interview questions using Gemini AI"""
    try:
        prompt = f"""
You are an expert interviewer. Generate exactly {num_questions} interview questions 
for the role of "{job_role}" at "{difficulty}" difficulty level.

Category preference: {category}

If category is "mixed", include a mix of technical, behavioral, and situational questions.
If category is "technical", focus only on technical questions.
If category is "behavioral", focus only on behavioral questions.
If category is "hr", focus on HR/general questions.

Return ONLY a valid JSON array in this exact format:
[
    {{"id": 1, "question": "Your question here?", "type": "technical"}},
    {{"id": 2, "question": "Your question here?", "type": "behavioral"}}
]
"""
        response = model.generate_content(prompt)
        cleaned = clean_json_response(response.text)
        return json.loads(cleaned)

    except Exception as e:
        print(f"Error generating questions: {e}")
        return [
            {"id": 1, "question": f"Tell me about yourself and why you're interested in the {job_role} role.", "type": "behavioral"},
            {"id": 2, "question": f"What are your key technical skills relevant to {job_role}?", "type": "technical"},
            {"id": 3, "question": f"Describe a challenging project you've worked on.", "type": "behavioral"},
            {"id": 4, "question": f"Where do you see yourself in 5 years as a {job_role}?", "type": "hr"},
            {"id": 5, "question": f"What is your biggest strength and weakness?", "type": "hr"},
        ][:num_questions]


def evaluate_answer(question, user_answer, job_role):
    """Evaluate user's answer using Gemini AI"""
    try:
        if not user_answer or len(user_answer.strip()) < 10:
            return {
                "score": 1,
                "strengths": ["Attempted the question"],
                "weaknesses": ["Answer is too short or empty", "Lacks detail and explanation"],
                "ideal_answer": "A good answer should be detailed, specific, and directly address the question with examples.",
                "tips": ["Take time to think before answering", "Provide specific examples", "Structure your answer clearly"]
            }

        prompt = f"""
You are an expert interview evaluator for the role of "{job_role}".

Question: {question}
Candidate Answer: {user_answer}

Return ONLY a valid JSON object in this exact format:
{{
    "score": 7,
    "strengths": ["strength point 1", "strength point 2"],
    "weaknesses": ["weakness point 1", "weakness point 2"],
    "ideal_answer": "A comprehensive ideal answer here (3-5 sentences)",
    "tips": ["improvement tip 1", "improvement tip 2"]
}}
"""
        response = model.generate_content(prompt)
        cleaned = clean_json_response(response.text)
        feedback = json.loads(cleaned)

        if 'score' in feedback:
            feedback['score'] = max(1, min(10, int(feedback['score'])))

        return feedback

    except Exception as e:
        print(f"Error evaluating answer: {e}")
        return {
            "score": 5,
            "strengths": ["Attempted the question"],
            "weaknesses": ["Could not fully evaluate - please try again"],
            "ideal_answer": "Provide a structured answer explaining the concept with real-world examples.",
            "tips": ["Be specific", "Use structured points"]
        }


def generate_overall_feedback(job_role, responses):
    """Generate overall interview performance feedback"""
    try:
        qa_text = ""
        for i, r in enumerate(responses, 1):
            qa_text += f"\nQ{i}: {r['question']}\nA{i}: {r['answer']}\nScore: {r['feedback']['score']}/10\n"

        prompt = f"""
You are an expert interview coach. Role: "{job_role}".
Here are the candidate's answers and scores:
{qa_text}

Return ONLY a valid JSON object:
{{
    "overall_rating": "Good",
    "summary": "2-3 sentence performance summary",
    "top_strengths": ["strength 1", "strength 2"],
    "areas_to_improve": ["area 1", "area 2"],
    "preparation_tips": ["tip 1", "tip 2"],
    "recommended_topics_to_study": ["topic 1", "topic 2"]
}}
"""
        response = model.generate_content(prompt)
        cleaned = clean_json_response(response.text)
        return json.loads(cleaned)

    except Exception as e:
        print(f"Error generating overall feedback: {e}")
        return {
            "overall_rating": "Good",
            "summary": "You completed the interview. Keep practicing to build confidence!",
            "top_strengths": ["Completed all questions"],
            "areas_to_improve": ["Add more technical depth to your answers"],
            "preparation_tips": ["Practice daily", "Use the STAR method"],
            "recommended_topics_to_study": ["Core concepts"]
        }


def generate_ai_model_answer(question, job_role="Software Developer", experience_level="Fresher"):
    """User asks question -> AI gives ideal 10/10 answer and tips"""
    try:
        prompt = f"""
You are a top technical interviewer and career coach.
A candidate has asked for the best possible answer to this interview question:

Job Role: {job_role}
Experience Level: {experience_level}
Interview Question: "{question}"

Provide a 10/10 ready-to-speak answer and a strategic breakdown.

Return ONLY a valid JSON object in this exact format:
{{
    "model_answer": "Complete, natural, highly professional answer here...",
    "key_points": [
        "Key point 1 to highlight",
        "Key point 2 to highlight",
        "Key point 3 to highlight"
    ],
    "mistakes_to_avoid": [
        "Common mistake 1",
        "Common mistake 2"
    ],
    "potential_followups": [
        "Follow-up question 1 the interviewer might ask next",
        "Follow-up question 2"
    ]
}}
"""
        response = model.generate_content(prompt)
        cleaned = clean_json_response(response.text)
        return json.loads(cleaned)

    except Exception as e:
        print(f"Error in generate_ai_model_answer: {e}")
        return {
            "model_answer": f"When answering '{question}' for a {job_role} position, begin by stating your core understanding directly, provide a specific example or scenario from your experience/projects, and summarize how this makes you an effective fit for the role.",
            "key_points": ["Directly address the question", "Use concrete examples", "Keep your answer structured"],
            "mistakes_to_avoid": ["Giving vague or one-word answers", "Speaking negatively about past projects"],
            "potential_followups": ["Can you give an example of where you applied this?", "How would you handle a challenge with this?"]
        }