"""
app.py - Main Application File
=================================
This is the heart of our application. It contains:
1. Flask app setup
2. All the routes (URLs) that users can visit
3. Logic for handling forms, requests, etc.

HOW IT WORKS:
- When a user visits a URL (like /dashboard), Flask finds the matching
  route function and runs it.
- The function processes data and returns an HTML page.
"""

from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from config import Config
from models import db, User, SkillExchange, Transaction, Rating, Message

# ============================================================
# APP SETUP
# ============================================================

app = Flask(__name__)
app.config.from_object(Config)

# Initialize database with the app
db.init_app(app)

# Initialize Flask-Login (handles user sessions)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'  # Redirect here if not logged in
login_manager.login_message_category = 'info'


@login_manager.user_loader
def load_user(user_id):
    """Flask-Login uses this to reload the user from the session."""
    return User.query.get(int(user_id))


def admin_required(f):
    """Decorator to restrict routes to admin users only."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('You need admin access for this page.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function


# ============================================================
# PUBLIC ROUTES (No login required)
# ============================================================

@app.route('/')
def index():
    """Landing page - the first page visitors see."""
    # Count some stats to show on the landing page
    total_users = User.query.count()
    total_exchanges = SkillExchange.query.filter_by(status='completed').count()
    total_skills = set()
    for user in User.query.all():
        for skill in user.get_skills_offered_list():
            total_skills.add(skill.lower())
    return render_template('index.html',
                           total_users=total_users,
                           total_exchanges=total_exchanges,
                           total_skills=len(total_skills))


@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Validation
        errors = []
        if not username or not email or not password:
            errors.append('All fields are required.')
        if password != confirm_password:
            errors.append('Passwords do not match.')
        if len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if User.query.filter_by(username=username).first():
            errors.append('Username already taken.')
        if User.query.filter_by(email=email).first():
            errors.append('Email already registered.')

        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('register.html')

        # Create new user
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login page."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user)
            flash('Welcome back, ' + user.username + '!', 'success')
            # Redirect to the page they were trying to access, or dashboard
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """Log the user out."""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))


# ============================================================
# DASHBOARD & PROFILE ROUTES
# ============================================================

@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard - shows credits, recent activity, and stats."""
    # Get recent exchanges involving the current user
    recent_exchanges = SkillExchange.query.filter(
        (SkillExchange.requester_id == current_user.id) |
        (SkillExchange.provider_id == current_user.id)
    ).order_by(SkillExchange.created_at.desc()).limit(5).all()

    # Get pending requests (requests received that need action)
    pending_requests = SkillExchange.query.filter_by(
        provider_id=current_user.id, status='pending'
    ).count()

    # Get user's average rating
    ratings = Rating.query.filter_by(rated_id=current_user.id).all()
    avg_rating = sum(r.rating for r in ratings) / len(ratings) if ratings else 0

    # Count completed exchanges
    completed = SkillExchange.query.filter(
        ((SkillExchange.requester_id == current_user.id) |
         (SkillExchange.provider_id == current_user.id)) &
        (SkillExchange.status == 'completed')
    ).count()

    # Unread messages count
    unread_messages = Message.query.filter_by(
        receiver_id=current_user.id, is_read=False
    ).count()

    return render_template('dashboard.html',
                           recent_exchanges=recent_exchanges,
                           pending_requests=pending_requests,
                           avg_rating=round(avg_rating, 1),
                           completed=completed,
                           unread_messages=unread_messages)


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """View and edit your own profile."""
    if request.method == 'POST':
        current_user.bio = request.form.get('bio', '')
        current_user.skills_offered = request.form.get('skills_offered', '')
        current_user.skills_wanted = request.form.get('skills_wanted', '')
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile'))

    # Get ratings received
    ratings = Rating.query.filter_by(rated_id=current_user.id).all()
    avg_rating = sum(r.rating for r in ratings) / len(ratings) if ratings else 0

    return render_template('profile.html', user=current_user,
                           ratings=ratings, avg_rating=round(avg_rating, 1))


@app.route('/user/<int:user_id>')
@login_required
def view_user(user_id):
    """View another user's public profile."""
    user = User.query.get_or_404(user_id)
    ratings = Rating.query.filter_by(rated_id=user_id).all()
    avg_rating = sum(r.rating for r in ratings) / len(ratings) if ratings else 0
    return render_template('view_user.html', user=user,
                           ratings=ratings, avg_rating=round(avg_rating, 1))


# ============================================================
# BROWSE & SEARCH ROUTES
# ============================================================

@app.route('/browse')
@login_required
def browse():
    """Browse all users and their skills."""
    search = request.args.get('search', '').strip().lower()
    skill_filter = request.args.get('skill', '').strip().lower()

    users = User.query.filter(User.id != current_user.id).all()

    if search:
        users = [u for u in users if search in u.username.lower()
                 or search in u.skills_offered.lower()
                 or search in u.bio.lower()]

    if skill_filter:
        users = [u for u in users if skill_filter in u.skills_offered.lower()]

    # Collect all unique skills for filter dropdown
    all_skills = set()
    for user in User.query.all():
        for skill in user.get_skills_offered_list():
            all_skills.add(skill)

    return render_template('browse.html', users=users,
                           all_skills=sorted(all_skills),
                           search=search, skill_filter=skill_filter)


@app.route('/recommendations')
@login_required
def recommendations():
    """
    Recommendation System:
    Suggests users whose offered skills match your wanted skills.
    This is a simple matching algorithm - perfect for beginners!
    """
    wanted = set(s.lower() for s in current_user.get_skills_wanted_list())

    if not wanted:
        flash('Add skills you want to learn in your profile to get recommendations!', 'info')
        return redirect(url_for('profile'))

    # Find users who offer skills that the current user wants
    all_users = User.query.filter(User.id != current_user.id).all()
    recommended = []

    for user in all_users:
        offered = set(s.lower() for s in user.get_skills_offered_list())
        matching = wanted.intersection(offered)
        if matching:
            # Calculate match score (how many skills match)
            score = len(matching)
            # Get average rating
            ratings = Rating.query.filter_by(rated_id=user.id).all()
            avg_rating = sum(r.rating for r in ratings) / len(ratings) if ratings else 0
            recommended.append({
                'user': user,
                'matching_skills': list(matching),
                'score': score,
                'avg_rating': round(avg_rating, 1)
            })

    # Sort by score (most matching skills first)
    recommended.sort(key=lambda x: (-x['score'], -x['avg_rating']))

    return render_template('recommendations.html', recommended=recommended)


# ============================================================
# SKILL EXCHANGE ROUTES
# ============================================================

@app.route('/request_exchange/<int:provider_id>', methods=['GET', 'POST'])
@login_required
def request_exchange(provider_id):
    """Send a skill exchange request to another user."""
    provider = User.query.get_or_404(provider_id)

    if provider_id == current_user.id:
        flash("You can't request an exchange with yourself!", 'warning')
        return redirect(url_for('browse'))

    if request.method == 'POST':
        skill = request.form.get('skill', '').strip()
        hours = float(request.form.get('hours', 1))
        message_text = request.form.get('message', '')

        if not skill:
            flash('Please select a skill.', 'danger')
            return render_template('request_exchange.html', provider=provider)

        if hours <= 0:
            flash('Hours must be greater than 0.', 'danger')
            return render_template('request_exchange.html', provider=provider)

        # Check if requester has enough credits
        if current_user.credits < hours:
            flash(f'Not enough credits! You have {current_user.credits} but need {hours}.', 'danger')
            return render_template('request_exchange.html', provider=provider)

        # Create the exchange request
        exchange = SkillExchange(
            requester_id=current_user.id,
            provider_id=provider_id,
            skill=skill,
            hours=hours,
            message=message_text,
            status='pending'
        )
        db.session.add(exchange)
        db.session.commit()

        flash(f'Exchange request sent to {provider.username}!', 'success')
        return redirect(url_for('my_exchanges'))

    return render_template('request_exchange.html', provider=provider)


@app.route('/my_exchanges')
@login_required
def my_exchanges():
    """View all your exchange requests (sent and received)."""
    sent = SkillExchange.query.filter_by(requester_id=current_user.id)\
        .order_by(SkillExchange.created_at.desc()).all()
    received = SkillExchange.query.filter_by(provider_id=current_user.id)\
        .order_by(SkillExchange.created_at.desc()).all()
    return render_template('my_exchanges.html', sent=sent, received=received)


@app.route('/accept_exchange/<int:exchange_id>')
@login_required
def accept_exchange(exchange_id):
    """Accept a pending exchange request."""
    exchange = SkillExchange.query.get_or_404(exchange_id)

    # Only the provider can accept
    if exchange.provider_id != current_user.id:
        flash('You cannot accept this request.', 'danger')
        return redirect(url_for('my_exchanges'))

    if exchange.status != 'pending':
        flash('This request has already been processed.', 'warning')
        return redirect(url_for('my_exchanges'))

    exchange.status = 'accepted'
    db.session.commit()
    flash('Exchange accepted! Start teaching and mark as complete when done.', 'success')
    return redirect(url_for('my_exchanges'))


@app.route('/reject_exchange/<int:exchange_id>')
@login_required
def reject_exchange(exchange_id):
    """Reject a pending exchange request."""
    exchange = SkillExchange.query.get_or_404(exchange_id)

    if exchange.provider_id != current_user.id:
        flash('You cannot reject this request.', 'danger')
        return redirect(url_for('my_exchanges'))

    if exchange.status != 'pending':
        flash('This request has already been processed.', 'warning')
        return redirect(url_for('my_exchanges'))

    exchange.status = 'rejected'
    db.session.commit()
    flash('Exchange request rejected.', 'info')
    return redirect(url_for('my_exchanges'))


@app.route('/complete_exchange/<int:exchange_id>')
@login_required
def complete_exchange(exchange_id):
    """
    Mark an exchange as completed.
    This triggers the credit transfer!
    """
    exchange = SkillExchange.query.get_or_404(exchange_id)

    # Only provider or requester can complete
    if exchange.provider_id != current_user.id and exchange.requester_id != current_user.id:
        flash('You cannot complete this exchange.', 'danger')
        return redirect(url_for('my_exchanges'))

    if exchange.status != 'accepted':
        flash('Exchange must be accepted first.', 'warning')
        return redirect(url_for('my_exchanges'))

    # Transfer credits: requester pays, provider earns
    requester = User.query.get(exchange.requester_id)
    provider = User.query.get(exchange.provider_id)

    if requester.credits < exchange.hours:
        flash('Requester does not have enough credits!', 'danger')
        return redirect(url_for('my_exchanges'))

    # Deduct from requester, add to provider
    requester.credits -= exchange.hours
    provider.credits += exchange.hours

    # Update exchange status
    exchange.status = 'completed'
    exchange.completed_at = datetime.utcnow()

    # Create transaction record
    transaction = Transaction(
        exchange_id=exchange.id,
        from_user_id=requester.id,
        to_user_id=provider.id,
        credits=exchange.hours,
        description=f'{provider.username} taught {exchange.skill} to {requester.username} for {exchange.hours} hour(s)'
    )
    db.session.add(transaction)
    db.session.commit()

    flash(f'Exchange completed! {exchange.hours} credits transferred.', 'success')
    return redirect(url_for('rate_exchange', exchange_id=exchange.id))


# ============================================================
# RATING & FEEDBACK ROUTES
# ============================================================

@app.route('/rate/<int:exchange_id>', methods=['GET', 'POST'])
@login_required
def rate_exchange(exchange_id):
    """Rate and give feedback after a completed exchange."""
    exchange = SkillExchange.query.get_or_404(exchange_id)

    if exchange.status != 'completed':
        flash('You can only rate completed exchanges.', 'warning')
        return redirect(url_for('my_exchanges'))

    # Determine who to rate
    if current_user.id == exchange.requester_id:
        rated_user = User.query.get(exchange.provider_id)
    elif current_user.id == exchange.provider_id:
        rated_user = User.query.get(exchange.requester_id)
    else:
        flash('You are not part of this exchange.', 'danger')
        return redirect(url_for('dashboard'))

    # Check if already rated
    existing_rating = Rating.query.filter_by(
        exchange_id=exchange_id, rater_id=current_user.id
    ).first()
    if existing_rating:
        flash('You have already rated this exchange.', 'info')
        return redirect(url_for('my_exchanges'))

    if request.method == 'POST':
        rating_value = int(request.form.get('rating', 5))
        feedback_text = request.form.get('feedback', '')

        # Validate rating
        rating_value = max(1, min(5, rating_value))

        rating = Rating(
            exchange_id=exchange_id,
            rater_id=current_user.id,
            rated_id=rated_user.id,
            rating=rating_value,
            feedback=feedback_text
        )
        db.session.add(rating)
        db.session.commit()

        flash('Thank you for your feedback!', 'success')
        return redirect(url_for('my_exchanges'))

    return render_template('rate_exchange.html',
                           exchange=exchange, rated_user=rated_user)


# ============================================================
# TRANSACTION HISTORY ROUTE
# ============================================================

@app.route('/transactions')
@login_required
def transactions():
    """View all your credit transactions."""
    user_transactions = Transaction.query.filter(
        (Transaction.from_user_id == current_user.id) |
        (Transaction.to_user_id == current_user.id)
    ).order_by(Transaction.created_at.desc()).all()
    return render_template('transactions.html', transactions=user_transactions)


# ============================================================
# CHAT / MESSAGING ROUTES
# ============================================================

@app.route('/messages')
@login_required
def messages():
    """View all conversations (list of users you've chatted with)."""
    # Get unique users that current user has chatted with
    sent_to = db.session.query(Message.receiver_id).filter_by(
        sender_id=current_user.id).distinct().all()
    received_from = db.session.query(Message.sender_id).filter_by(
        receiver_id=current_user.id).distinct().all()

    user_ids = set([u[0] for u in sent_to] + [u[0] for u in received_from])
    chat_users = []

    for uid in user_ids:
        user = User.query.get(uid)
        # Get last message
        last_msg = Message.query.filter(
            ((Message.sender_id == current_user.id) & (Message.receiver_id == uid)) |
            ((Message.sender_id == uid) & (Message.receiver_id == current_user.id))
        ).order_by(Message.created_at.desc()).first()
        # Count unread
        unread = Message.query.filter_by(
            sender_id=uid, receiver_id=current_user.id, is_read=False
        ).count()
        chat_users.append({
            'user': user,
            'last_message': last_msg,
            'unread': unread
        })

    # Sort by last message time
    chat_users.sort(key=lambda x: x['last_message'].created_at if x['last_message'] else datetime.min, reverse=True)

    return render_template('messages.html', chat_users=chat_users)


@app.route('/chat/<int:user_id>', methods=['GET', 'POST'])
@login_required
def chat(user_id):
    """Chat with a specific user."""
    other_user = User.query.get_or_404(user_id)

    if request.method == 'POST':
        content = request.form.get('message', '').strip()
        if content:
            msg = Message(
                sender_id=current_user.id,
                receiver_id=user_id,
                content=content
            )
            db.session.add(msg)
            db.session.commit()
        return redirect(url_for('chat', user_id=user_id))

    # Mark messages as read
    Message.query.filter_by(
        sender_id=user_id, receiver_id=current_user.id, is_read=False
    ).update({'is_read': True})
    db.session.commit()

    # Get all messages between these two users
    chat_messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
    ).order_by(Message.created_at.asc()).all()

    return render_template('chat.html', other_user=other_user,
                           chat_messages=chat_messages)


# ============================================================
# ADMIN ROUTES
# ============================================================

@app.route('/admin')
@login_required
@admin_required
def admin_panel():
    """Admin panel - manage users and view system stats."""
    users = User.query.all()
    exchanges = SkillExchange.query.all()
    total_credits = sum(u.credits for u in users)
    return render_template('admin.html', users=users,
                           exchanges=exchanges, total_credits=total_credits)


@app.route('/admin/toggle_admin/<int:user_id>')
@login_required
@admin_required
def toggle_admin(user_id):
    """Toggle admin status for a user."""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot change your own admin status.", 'warning')
    else:
        user.is_admin = not user.is_admin
        db.session.commit()
        status = 'admin' if user.is_admin else 'regular user'
        flash(f'{user.username} is now a {status}.', 'info')
    return redirect(url_for('admin_panel'))


@app.route('/admin/delete_user/<int:user_id>')
@login_required
@admin_required
def delete_user(user_id):
    """Delete a user (admin only)."""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot delete yourself!", 'warning')
    else:
        # Delete related records first
        Message.query.filter(
            (Message.sender_id == user_id) | (Message.receiver_id == user_id)
        ).delete()
        Rating.query.filter(
            (Rating.rater_id == user_id) | (Rating.rated_id == user_id)
        ).delete()
        Transaction.query.filter(
            (Transaction.from_user_id == user_id) | (Transaction.to_user_id == user_id)
        ).delete()
        SkillExchange.query.filter(
            (SkillExchange.requester_id == user_id) | (SkillExchange.provider_id == user_id)
        ).delete()
        db.session.delete(user)
        db.session.commit()
        flash(f'User {user.username} deleted.', 'info')
    return redirect(url_for('admin_panel'))


# ============================================================
# API ENDPOINTS (JSON responses for AJAX calls)
# ============================================================

@app.route('/api/stats')
def api_stats():
    """API endpoint returning system statistics as JSON."""
    return jsonify({
        'total_users': User.query.count(),
        'total_exchanges': SkillExchange.query.filter_by(status='completed').count(),
        'total_pending': SkillExchange.query.filter_by(status='pending').count(),
        'total_credits_in_system': sum(u.credits for u in User.query.all())
    })


@app.route('/api/skills')
def api_skills():
    """API endpoint returning all available skills as JSON."""
    all_skills = set()
    for user in User.query.all():
        for skill in user.get_skills_offered_list():
            all_skills.add(skill)
    return jsonify({'skills': sorted(all_skills)})


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

def create_tables():
    """Create all database tables and a default admin user."""
    with app.app_context():
        db.create_all()
        # Create a default admin user if none exists
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@skilltimebank.com',
                bio='System Administrator',
                skills_offered='System Administration, Python',
                skills_wanted='',
                credits=100,
                is_admin=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print('[OK] Default admin user created (username: admin, password: admin123)')


# ============================================================
# RUN THE APP
# ============================================================

if __name__ == '__main__':
    create_tables()  # Create database tables on first run
    print('\n=== Skill Time Bank System is running! ===')
    print('Visit: http://127.0.0.1:5000')
    print('Admin login: username=admin, password=admin123\n')
    app.run(debug=True, port=5000)
