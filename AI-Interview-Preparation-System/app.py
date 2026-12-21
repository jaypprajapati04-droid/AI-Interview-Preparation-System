from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from config import Config
from utils.gemini_helper import (
    generate_questions, 
    evaluate_answer, 
    generate_overall_feedback, 
    generate_ai_model_answer
)
import json

app = Flask(__name__)
app.config.from_object(Config)

db = SQLAlchemy(app)


# ========================
# DATABASE MODELS
# ========================

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    interviews = db.relationship('Interview', backref='user', lazy=True)


class Interview(db.Model):
    __tablename__ = 'interviews'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    job_role = db.Column(db.String(100), nullable=False)
    difficulty = db.Column(db.String(50), nullable=False)
    category = db.Column(db.String(50), default='mixed')
    total_questions = db.Column(db.Integer, default=5)
    total_score = db.Column(db.Float, default=0)
    max_score = db.Column(db.Float, default=0)
    percentage = db.Column(db.Float, default=0)
    overall_feedback = db.Column(db.Text, default='{}')
    date = db.Column(db.DateTime, default=datetime.utcnow)
    responses = db.relationship('Response', backref='interview', lazy=True)

class Response(db.Model):
    __tablename__ = 'responses'
    id = db.Column(db.Integer, primary_key=True)
    interview_id = db.Column(db.Integer, db.ForeignKey('interviews.id'), nullable=False)
    question_number = db.Column(db.Integer, nullable=False)
    question_type = db.Column(db.String(50), default='general')
    question = db.Column(db.Text, nullable=False)
    user_answer = db.Column(db.Text, nullable=False)
    ai_feedback = db.Column(db.Text, default='{}')
    score = db.Column(db.Float, default=0)


class AskAiHistory(db.Model):
    __tablename__ = 'ask_ai_history'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    question = db.Column(db.Text, nullable=False)
    job_role = db.Column(db.String(100), default='Software Developer')
    experience_level = db.Column(db.String(50), default='Fresher')
    result_json = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


with app.app_context():
    db.create_all()


def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first to access this page!', 'warning')
            return redirect(url_for('login', next=request.path))
        return f(*args, **kwargs)
    return decorated_function


# ========================
# ROUTES
# ========================

@app.route('/')
def home():
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not name or not email or not password:
            flash('All fields are required!', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters!', 'danger')
            return render_template('register.html')

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered! Please login.', 'warning')
            return redirect(url_for('login'))

        hashed_password = generate_password_hash(password)
        new_user = User(name=name, email=email, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            flash(f'Welcome back, {user.name}!', 'success')
            
            # Return to originally requested page (e.g. /ask-ai)
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password!', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!', 'info')
    return redirect(url_for('home'))


@app.route('/dashboard')
@login_required
def dashboard():
    user = User.query.get(session['user_id'])
    interviews = Interview.query.filter_by(user_id=user.id).order_by(Interview.date.desc()).limit(10).all()

    total_interviews = Interview.query.filter_by(user_id=user.id).count()
    avg_score = 0
    if total_interviews > 0:
        all_interviews = Interview.query.filter_by(user_id=user.id).all()
        avg_score = round(sum(i.percentage for i in all_interviews) / total_interviews, 1)

    best_score = 0
    if total_interviews > 0:
        best = Interview.query.filter_by(user_id=user.id).order_by(Interview.percentage.desc()).first()
        best_score = round(best.percentage, 1) if best else 0

    return render_template('dashboard.html',
        user=user,
        interviews=interviews,
        total_interviews=total_interviews,
        avg_score=avg_score,
        best_score=best_score
    )


# --- 🤖 ASK AI FEATURE ---
@app.route('/ask-ai', methods=['GET', 'POST'])
@app.route('/ask-ai/<int:history_id>', methods=['GET'])
@login_required
def ask_ai(history_id=None):
    user_id = session['user_id']

    # Load sidebar history
    history_list = AskAiHistory.query.filter_by(user_id=user_id)\
        .order_by(AskAiHistory.created_at.desc()).all()

    result = None
    question = ""
    job_role = "Software Developer"
    experience_level = "Fresher"
    active_history_id = history_id

    # Load existing history item
    if request.method == 'GET' and history_id:
        item = AskAiHistory.query.filter_by(id=history_id, user_id=user_id).first()
        if item:
            question = item.question
            job_role = item.job_role
            experience_level = item.experience_level
            try:
                result = json.loads(item.result_json)
            except Exception:
                result = None
            active_history_id = item.id

    # Generate new answer
    if request.method == 'POST':
        question = request.form.get('question', '').strip()
        job_role = request.form.get('job_role', 'Software Developer').strip() or 'Software Developer'
        experience_level = request.form.get('experience_level', 'Fresher')

        if question:
            result = generate_ai_model_answer(question, job_role, experience_level)
            
            # Save to history
            entry = AskAiHistory(
                user_id=user_id,
                question=question,
                job_role=job_role,
                experience_level=experience_level,
                result_json=json.dumps(result)
            )
            db.session.add(entry)
            db.session.commit()

            history_list = AskAiHistory.query.filter_by(user_id=user_id)\
                .order_by(AskAiHistory.created_at.desc()).all()
            active_history_id = entry.id
        else:
            flash('Please type a question!', 'warning')

    return render_template(
        'ask_ai.html', 
        result=result, 
        question=question, 
        job_role=job_role, 
        experience_level=experience_level,
        history_list=history_list,
        active_history_id=active_history_id
    )


@app.route('/ask-ai/delete/<int:history_id>', methods=['POST'])
@login_required
def delete_ask_ai_history(history_id):
    item = AskAiHistory.query.filter_by(
        id=history_id, 
        user_id=session['user_id']
    ).first()

    if item:
        db.session.delete(item)
        db.session.commit()
        flash('Chat history deleted!', 'success')

    return redirect(url_for('ask_ai'))


@app.route('/select-interview')
@login_required
def select_interview():
    return render_template('select_interview.html')


@app.route('/start-interview', methods=['POST'])
@login_required
def start_interview():
    job_role = request.form.get('job_role', '').strip()
    difficulty = request.form.get('difficulty', 'medium')
    num_questions = int(request.form.get('num_questions', 5))
    category = request.form.get('category', 'mixed')

    if not job_role:
        flash('Please enter a job role!', 'danger')
        return redirect(url_for('select_interview'))

    num_questions = max(3, min(15, num_questions))
    questions = generate_questions(job_role, difficulty, num_questions, category)

    session['current_interview'] = {
        'job_role': job_role,
        'difficulty': difficulty,
        'category': category,
        'questions': questions,
        'current_q': 0,
        'responses': [],
        'total_questions': len(questions)
    }

    return redirect(url_for('interview'))


@app.route('/interview')
@login_required
def interview():
    interview_data = session.get('current_interview')

    if not interview_data:
        flash('No active interview. Please start a new one.', 'warning')
        return redirect(url_for('select_interview'))

    current_q = interview_data['current_q']
    questions = interview_data['questions']

    if current_q >= len(questions):
        return redirect(url_for('result'))

    question = questions[current_q]

    return render_template('interview.html',
        question=question,
        q_number=current_q + 1,
        total=len(questions),
        job_role=interview_data['job_role'],
        difficulty=interview_data['difficulty']
    )


@app.route('/submit-answer', methods=['POST'])
@login_required
def submit_answer():
    interview_data = session.get('current_interview')

    if not interview_data:
        return jsonify({'error': 'No active interview'}), 400

    user_answer = request.form.get('answer', '').strip()
    current_q = interview_data['current_q']
    question_data = interview_data['questions'][current_q]
    question_text = question_data['question']

    feedback = evaluate_answer(question_text, user_answer, interview_data['job_role'])

    interview_data['responses'].append({
        'question': question_text,
        'question_type': question_data.get('type', 'general'),
        'answer': user_answer,
        'feedback': feedback
    })

    interview_data['current_q'] += 1
    session['current_interview'] = interview_data
    session.modified = True

    feedback['q_number'] = current_q + 1
    feedback['total'] = len(interview_data['questions'])
    feedback['is_last'] = (interview_data['current_q'] >= len(interview_data['questions']))

    return jsonify(feedback)


@app.route('/result')
@login_required
def result():
    interview_data = session.get('current_interview')

    if not interview_data or not interview_data.get('responses'):
        flash('No interview data found.', 'warning')
        return redirect(url_for('select_interview'))

    responses = interview_data['responses']

    total_score = sum(r['feedback']['score'] for r in responses)
    max_score = len(responses) * 10
    percentage = round((total_score / max_score) * 100, 1) if max_score > 0 else 0

    overall_feedback = generate_overall_feedback(interview_data['job_role'], responses)

    new_interview = Interview(
        user_id=session['user_id'],
        job_role=interview_data['job_role'],
        difficulty=interview_data['difficulty'],
        category=interview_data.get('category', 'mixed'),
        total_questions=len(responses),
        total_score=total_score,
        max_score=max_score,
        percentage=percentage,
        overall_feedback=json.dumps(overall_feedback)
    )
    db.session.add(new_interview)
    db.session.commit()

    for i, r in enumerate(responses, 1):
        new_response = Response(
            interview_id=new_interview.id,
            question_number=i,
            question_type=r.get('question_type', 'general'),
            question=r['question'],
            user_answer=r['answer'],
            ai_feedback=json.dumps(r['feedback']),
            score=r['feedback']['score']
        )
        db.session.add(new_response)
    db.session.commit()

    session.pop('current_interview', None)

    return render_template('result.html',
        interview=new_interview,
        responses=responses,
        total_score=total_score,
        max_score=max_score,
        percentage=percentage,
        overall_feedback=overall_feedback,
        job_role=interview_data['job_role'],
        difficulty=interview_data['difficulty']
    )


@app.route('/history')
@login_required
def history():
    interviews = Interview.query.filter_by(
        user_id=session['user_id']
    ).order_by(Interview.date.desc()).all()

    return render_template('history.html', interviews=interviews)


@app.route('/history/<int:interview_id>')
@login_required
def history_detail(interview_id):
    interview = Interview.query.get_or_404(interview_id)

    if interview.user_id != session['user_id']:
        flash('Access denied!', 'danger')
        return redirect(url_for('history'))

    responses = Response.query.filter_by(
        interview_id=interview.id
    ).order_by(Response.question_number).all()

    parsed_responses = []
    for r in responses:
        fb_data = {}
        if r.ai_feedback:
            try:
                fb_data = json.loads(r.ai_feedback) if isinstance(r.ai_feedback, str) else r.ai_feedback
            except Exception:
                fb_data = {}

        parsed_responses.append({
            'question_number': r.question_number,
            'question_type': r.question_type,
            'question': r.question,
            'user_answer': r.user_answer,
            'feedback': fb_data,
            'score': r.score or 0
        })

    overall_feedback = {}
    if interview.overall_feedback:
        try:
            overall_feedback = json.loads(interview.overall_feedback) if isinstance(interview.overall_feedback, str) else interview.overall_feedback
        except Exception:
            overall_feedback = {}

    return render_template('history_detail.html',
        interview=interview,
        responses=parsed_responses,
        overall_feedback=overall_feedback
    )


@app.route('/tips')
def tips():
    return render_template('tips.html')


@app.route('/api/chart-data')
@login_required
def chart_data():
    interviews = Interview.query.filter_by(
        user_id=session['user_id']
    ).order_by(Interview.date.asc()).limit(20).all()

    data = {
        'labels': [i.date.strftime('%d %b') for i in interviews],
        'scores': [round(i.percentage, 1) for i in interviews],
        'roles': [i.job_role for i in interviews]
    }

    return jsonify(data)


if __name__ == '__main__':
    app.run(debug=True, port=5000)