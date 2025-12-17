from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    
    # Physical Stats
    height = db.Column(db.Float) # in cm
    weight = db.Column(db.Float) # in kg
    age = db.Column(db.Integer)
    gender = db.Column(db.String(20))
    activity_level = db.Column(db.String(50)) # sedentary, active, etc.
    goal = db.Column(db.String(50)) # weight_loss, muscle_gain, maintain
    
    workouts = db.relationship('Workout', backref='user', lazy=True)
    daily_records = db.relationship('DailyRecord', backref='user', lazy=True)

class Workout(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    type = db.Column(db.String(100), nullable=False) # Cardio, Strength, etc.
    duration = db.Column(db.Integer, nullable=False) # minutes
    calories_burned = db.Column(db.Integer)
    notes = db.Column(db.Text)

class DailyRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.Date, default=datetime.utcnow, nullable=False)
    weight = db.Column(db.Float)
    water_intake = db.Column(db.Float) # Liters
    calories_consumed = db.Column(db.Integer)
    
    def to_dict(self):
        return {
            'date': self.date.strftime('%Y-%m-%d'),
            'weight': self.weight,
            'calories': self.calories_consumed
        }
