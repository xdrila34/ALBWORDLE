# app.py - Main Flask application with routes and game logic

from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, date
import random
from models import db, Word, Suggestion, User
from forms import SuggestionForm, LoginForm, AddWordForm, ApproveForm
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Allowed Albanian letters (uppercase for simplicity)
ALLOWED_LETTERS = set('ABCÇDEFGHIJKLMNOPQRSHTUVXYZË')

# Fallback word list (expandable; all 5-letter, uppercase, common/clean Albanian words)
FALLBACK_WORDS = [
    'BARDH', 'ZIERR', 'QENDR', 'FJALE', 'SHQIP', 'MIRËM', 'NATËN', 'DITËN', 'LIBËR', 'LIBRA',
    'KËNGË', 'KËRCY', 'PUNON', 'KATËR', 'NËNTË', 'VIJNË', 'FJALË', 'ÇFARË', 'TREGO', 'DUHET',
    'NDJEK', 'BURRA', 'SHKOI', 'DRITË', 'PRANË', 'PRAPA', 'VETËM', 'NJERI', 'ERDHI', 'FORMË',
    'FJALI', 'GISHT', 'NESËR', 'SHIKO', 'XHEPI', 'ÇANTË', 'DHOMË', 'HOTEL', 'KËMBA', 'MOTËR',
    'RADIO', 'SHUMË', 'SIPËR', 'KRYER', 'LIBRI', 'SHTOJ', 'MADJE', 'JETO', 'PJESË', 'VEND',
    'BËHEM', 'DHËNË', 'GRUA', 'FËMIJ', 'ZËRI', 'PLAK', 'RI', 'VJETË', 'KOHË', 'JETË'
]  # ~60 words; can be more in production

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Initialize database and add default admin if not exists
with app.app_context():
    db.create_all()
    if User.query.count() == 0:
        admin = User(username='admin', password_hash=generate_password_hash('password'), is_admin=True)
        db.session.add(admin)
        db.session.commit()
    # Add fallback words if db empty
    if Word.query.count() == 0:
        for w in FALLBACK_WORDS:
            db.session.add(Word(word=w.upper()))
        db.session.commit()

# Get daily word (date-seeded random choice from DB words)
def get_daily_word():
    words = [w.word.upper() for w in Word.query.filter_by(approved=True).all()]
    if not words:
        words = FALLBACK_WORDS
    today = date.today().isoformat()
    random.seed(today)
    return random.choice(words)

# Validate guess: 5 letters, uppercase, Albanian chars only
def is_valid_guess(guess):
    if len(guess) != 5 or not guess.isalpha():
        return False
    return all(c in ALLOWED_LETTERS for c in guess.upper())

# Compute Wordle feedback
def get_feedback(guess, secret):
    feedback = ['gray'] * 5
    secret_list = list(secret)
    # First pass: greens
    for i in range(5):
        if guess[i] == secret[i]:
            feedback[i] = 'green'
            secret_list[i] = None
    # Second pass: yellows
    for i in range(5):
        if feedback[i] == 'gray' and guess[i] in secret_list:
            feedback[i] = 'yellow'
            secret_list[secret_list.index(guess[i])] = None
    return feedback

@app.route('/')
def index():
    # Reset session for new game if needed (but daily, so persist guesses per session)
    if 'guesses' not in session:
        session['guesses'] = []
        session['feedbacks'] = []
        session['game_over'] = False
    return render_template('index.html')

@app.route('/guess', methods=['POST'])
def guess():
    if session.get('game_over'):
        return jsonify({'error': 'Game over'}), 400
    data = request.json
    guess = data.get('guess', '').upper()
    if not is_valid_guess(guess):
        return jsonify({'error': 'Invalid guess'}), 400
    secret = get_daily_word()
    feedback = get_feedback(guess, secret)
    session['guesses'].append(guess)
    session['feedbacks'].append(feedback)
    won = guess == secret
    lost = len(session['guesses']) >= 6 and not won
    session['game_over'] = won or lost
    return jsonify({
        'feedback': feedback,
        'won': won,
        'lost': lost,
        'secret': secret if won or lost else None
    })

@app.route('/suggest', methods=['GET', 'POST'])
def suggest():
    form = SuggestionForm()
    if form.validate_on_submit():
        suggestion = Suggestion(
            suggested_word=form.word.data.upper(),
            email=form.email.data,
            comment=form.comment.data
        )
        db.session.add(suggestion)
        db.session.commit()
        flash('Suggestion submitted successfully!', 'success')
        return redirect(url_for('index'))
    return render_template('suggest.html', form=form)

@app.route('/admin', methods=['GET', 'POST'])
@login_required
def admin():
    if not current_user.is_admin:
        return redirect(url_for('index'))
    add_form = AddWordForm()
    if add_form.validate_on_submit():
        word = Word(word=add_form.word.data.upper(), approved=True)
        db.session.add(word)
        db.session.commit()
        flash('Word added!', 'success')
    suggestions = Suggestion.query.all()
    words = Word.query.all()
    return render_template('admin.html', suggestions=suggestions, words=words, add_form=add_form)

@app.route('/approve/<int:sug_id>', methods=['POST'])
@login_required
def approve(sug_id):
    if not current_user.is_admin:
        return redirect(url_for('index'))
    sug = Suggestion.query.get_or_404(sug_id)
    if not sug.approved:
        # Check if not duplicate
        if not Word.query.filter_by(word=sug.suggested_word.upper()).first():
            word = Word(word=sug.suggested_word.upper(), approved=True)
            db.session.add(word)
        sug.approved = True
        db.session.commit()
        flash('Suggestion approved!', 'success')
    return redirect(url_for('admin'))

@app.route('/reject/<int:sug_id>', methods=['POST'])
@login_required
def reject(sug_id):
    if not current_user.is_admin:
        return redirect(url_for('index'))
    sug = Suggestion.query.get_or_404(sug_id)
    db.session.delete(sug)
    db.session.commit()
    flash('Suggestion rejected!', 'success')
    return redirect(url_for('admin'))

@app.route('/delete_word/<int:word_id>', methods=['POST'])
@login_required
def delete_word(word_id):
    if not current_user.is_admin:
        return redirect(url_for('index'))
    word = Word.query.get_or_404(word_id)
    db.session.delete(word)
    db.session.commit()
    flash('Word deleted!', 'success')
    return redirect(url_for('admin'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            return redirect(url_for('admin'))
        flash('Invalid credentials', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)