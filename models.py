"""
models.py - Database Models (Tables)
======================================
This file defines the structure of our database tables.
Each class = one table in the database.
Each variable inside the class = one column in that table.

Think of it like designing an Excel spreadsheet:
- Class = Sheet name
- Variables = Column headers
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

# Create the database object (we connect it to Flask in app.py)
db = SQLAlchemy()


# ============================================================
# USER TABLE - Stores all user information
# ============================================================
class User(UserMixin, db.Model):
    """
    User model - stores info about each registered user.
    UserMixin adds helper methods needed by Flask-Login
    (like is_authenticated, get_id, etc.)
    """
    id = db.Column(db.Integer, primary_key=True)           # Unique ID for each user
    username = db.Column(db.String(80), unique=True, nullable=False)  # Username (must be unique)
    email = db.Column(db.String(120), unique=True, nullable=False)    # Email (must be unique)
    password_hash = db.Column(db.String(256), nullable=False)         # Encrypted password
    bio = db.Column(db.Text, default='')                              # Short bio/description
    skills_offered = db.Column(db.Text, default='')       # Skills the user can teach (comma-separated)
    skills_wanted = db.Column(db.Text, default='')        # Skills the user wants to learn (comma-separated)
    credits = db.Column(db.Float, default=5.0)            # Time credits (start with 5 free credits!)
    is_admin = db.Column(db.Boolean, default=False)       # Is this user an admin?
    created_at = db.Column(db.DateTime, default=datetime.utcnow)  # When they registered

    def set_password(self, password):
        """Encrypt and store the password (never store plain text!)"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Check if a given password matches the stored hash"""
        return check_password_hash(self.password_hash, password)

    def get_skills_offered_list(self):
        """Return skills offered as a Python list"""
        if self.skills_offered:
            return [s.strip() for s in self.skills_offered.split(',') if s.strip()]
        return []

    def get_skills_wanted_list(self):
        """Return skills wanted as a Python list"""
        if self.skills_wanted:
            return [s.strip() for s in self.skills_wanted.split(',') if s.strip()]
        return []


# ============================================================
# SKILL EXCHANGE TABLE - Tracks exchange requests
# ============================================================
class SkillExchange(db.Model):
    """
    SkillExchange model - records each skill exchange request.
    Status flow: pending -> accepted -> completed (or rejected/cancelled)
    """
    id = db.Column(db.Integer, primary_key=True)
    requester_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Who is asking
    provider_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)   # Who will teach
    skill = db.Column(db.String(100), nullable=False)    # What skill is being exchanged
    hours = db.Column(db.Float, nullable=False)          # How many hours (= credits)
    status = db.Column(db.String(20), default='pending') # pending / accepted / completed / rejected
    message = db.Column(db.Text, default='')             # Optional message with request
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)

    # Relationships - lets us easily access the User objects
    requester = db.relationship('User', foreign_keys=[requester_id], backref='requests_made')
    provider = db.relationship('User', foreign_keys=[provider_id], backref='requests_received')


# ============================================================
# TRANSACTION TABLE - Records credit transfers
# ============================================================
class Transaction(db.Model):
    """
    Transaction model - logs every credit transfer.
    This is like a bank statement showing money in/out.
    """
    id = db.Column(db.Integer, primary_key=True)
    exchange_id = db.Column(db.Integer, db.ForeignKey('skill_exchange.id'), nullable=False)
    from_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Who paid credits
    to_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)    # Who received credits
    credits = db.Column(db.Float, nullable=False)         # How many credits transferred
    description = db.Column(db.String(200))               # Description of the transaction
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    exchange = db.relationship('SkillExchange', backref='transactions')
    from_user = db.relationship('User', foreign_keys=[from_user_id], backref='credits_sent')
    to_user = db.relationship('User', foreign_keys=[to_user_id], backref='credits_received')


# ============================================================
# RATING TABLE - Stores feedback and ratings
# ============================================================
class Rating(db.Model):
    """
    Rating model - stores ratings and feedback after exchanges.
    Users rate each other after completing a skill exchange.
    """
    id = db.Column(db.Integer, primary_key=True)
    exchange_id = db.Column(db.Integer, db.ForeignKey('skill_exchange.id'), nullable=False)
    rater_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)   # Who gave the rating
    rated_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)   # Who received the rating
    rating = db.Column(db.Integer, nullable=False)       # Rating from 1 to 5 stars
    feedback = db.Column(db.Text, default='')            # Written feedback
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    exchange = db.relationship('SkillExchange', backref='ratings')
    rater = db.relationship('User', foreign_keys=[rater_id], backref='ratings_given')
    rated = db.relationship('User', foreign_keys=[rated_id], backref='ratings_received')


# ============================================================
# MESSAGE TABLE - Chat messages between users
# ============================================================
class Message(db.Model):
    """
    Message model - stores chat messages between users.
    """
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)          # The message text
    is_read = db.Column(db.Boolean, default=False)        # Has it been read?
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    sender = db.relationship('User', foreign_keys=[sender_id], backref='messages_sent')
    receiver = db.relationship('User', foreign_keys=[receiver_id], backref='messages_received')
