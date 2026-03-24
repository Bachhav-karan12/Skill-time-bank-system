"""
config.py - Configuration Settings
====================================
This file stores all the configuration settings for our Flask app.
Think of it like a settings page for the entire application.
"""

import os

# Get the folder where this file lives
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Main configuration class"""

    # SECRET_KEY is used to keep sessions and cookies secure
    # In production, use a strong random key!
    SECRET_KEY = 'skill-time-bank-secret-key-change-in-production'

    # Database location - we use SQLite (a simple file-based database)
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'database.db')

    # Turn off a feature we don't need (saves memory)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
