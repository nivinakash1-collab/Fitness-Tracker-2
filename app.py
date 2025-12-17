from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Workout, DailyRecord
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-key-change-this-in-prod'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///fitness.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))




@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password', 'error')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        
        user_exists = User.query.filter_by(email=email).first()
        if user_exists:
            flash('Email already registered', 'error')
            return redirect(url_for('register'))
        
        new_user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password)
        )
        db.session.add(new_user)
        db.session.commit()
        
        login_user(new_user)
        return redirect(url_for('dashboard'))
        
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Calculate BMI for display
    bmi_display = "--"
    if current_user.height and current_user.weight:
        bmi_val = round(current_user.weight / ((current_user.height/100)**2), 1)
        bmi_display = str(bmi_val)
        
    return render_template('dashboard.html', bmi=bmi_display)

@app.route('/workout', methods=['GET', 'POST'])
@login_required
def workout():
    if request.method == 'POST':
        type = request.form.get('type')
        duration = int(request.form.get('duration'))
        calories = int(request.form.get('calories'))
        date_str = request.form.get('date')
        
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d')
        except ValueError:
            date_obj = datetime.utcnow()
            
        new_workout = Workout(
            user_id=current_user.id,
            type=type,
            duration=duration,
            calories_burned=calories,
            date=date_obj
        )
        db.session.add(new_workout)
        db.session.commit()
        flash('Workout added successfully!', 'success')
        return redirect(url_for('workout'))

    workouts = Workout.query.filter_by(user_id=current_user.id).order_by(Workout.date.desc()).all()
    return render_template('workout.html', workouts=workouts)

@app.route('/bmi', methods=['GET', 'POST'])
@login_required
def bmi():
    bmi_value = None
    category = None
    if request.method == 'POST':
        try:
            height = float(request.form.get('height')) # cm
            weight = float(request.form.get('weight')) # kg
            
            # Save to profile
            current_user.height = height
            current_user.weight = weight
            db.session.commit()
            
            bmi_value = round(weight / ((height / 100) ** 2), 1)
            
            if bmi_value < 18.5:
                category = "Underweight"
            elif 18.5 <= bmi_value < 25:
                category = "Normal weight"
            elif 25 <= bmi_value < 30:
                category = "Overweight"
            else:
                category = "Obese"
                
        except ValueError:
            flash("Please enter valid numbers.", "error")
            
    return render_template('bmi.html', bmi=bmi_value, category=category)

@app.route('/calories', methods=['GET', 'POST'])
@login_required
def calories():
    tdee = None
    if request.method == 'POST':
        try:
            age = int(request.form.get('age'))
            gender = request.form.get('gender')
            height = float(request.form.get('height'))
            weight = float(request.form.get('weight'))
            activity = request.form.get('activity')
            
            # Mifflin-St Jeor Equation
            if gender == 'male':
                bmr = (10 * weight) + (6.25 * height) - (5 * age) + 5
            else:
                bmr = (10 * weight) + (6.25 * height) - (5 * age) - 161
                
            activity_multipliers = {
                'sedentary': 1.2,
                'light': 1.375,
                'moderate': 1.55,
                'active': 1.725,
                'very_active': 1.9
            }
            
            tdee = round(bmr * activity_multipliers.get(activity, 1.2))
            
            # Save basic stats
            current_user.age = age
            current_user.gender = gender
            current_user.activity_level = activity
            db.session.commit()
            
        except ValueError:
            flash("Please enter valid numbers.", "error")
            
    return render_template('calories.html', tdee=tdee)

@app.route('/diet')
@login_required
def diet():
    # Simple logic based on goal/BMI (could be more complex)
    goal = current_user.goal or 'maintain'
    bmi_val = 0
    if current_user.weight and current_user.height:
        bmi_val = current_user.weight / ((current_user.height/100)**2)
    
    suggestions = []
    if goal == 'weight_loss' or bmi_val > 25:
        suggestions = [
            {"title": "High Protein Breakfast", "desc": "Oatmeal with whey protein or egg whites."},
            {"title": "Lean Lunch", "desc": "Grilled chicken breast with steamed broccoli and quinoa."},
            {"title": "Light Dinner", "desc": "Baked salmon with asparagus."}
        ]
        advice = "Focus on a caloric deficit. Reduce carbs in the evening."
    elif goal == 'muscle_gain':
        suggestions = [
            {"title": "Power Breakfast", "desc": "Whole eggs, toast, and avocado."},
            {"title": "Pre-Workout", "desc": "Banana and peanut butter."},
            {"title": "Post-Workout", "desc": "Protein shake with dextrose."}
        ]
        advice = "Prioritize protein intake (1.6g-2.2g per kg of bodyweight) and surplus calories."
    else:
        suggestions = [
            {"title": "Balanced Plate", "desc": "1/2 veggies, 1/4 protein, 1/4 carbs."},
            {"title": "Hydration", "desc": "Drink at least 3L of water daily."}
        ]
        advice = "Maintain a balanced diet rich in whole foods."

    return render_template('diet.html', suggestions=suggestions, advice=advice)

@app.route('/progress_data')
@login_required
def progress_data():
    # Aggregate data for charts
    # For now, let's return last 7 workouts calories
    workouts = Workout.query.filter_by(user_id=current_user.id).order_by(Workout.date.asc()).limit(30).all()
    
    dates = [w.date.strftime('%Y-%m-%d') for w in workouts]
    calories = [w.calories_burned for w in workouts]
    
    return jsonify({'dates': dates, 'calories': calories})

@app.route('/progress')
@login_required
def progress():
    return render_template('progress.html')

@app.route('/daily_log', methods=['GET', 'POST'])
@login_required
def daily_log():
    if request.method == 'POST':
        weight = request.form.get('weight')
        water = request.form.get('water')
        calories = request.form.get('calories')
        date_str = request.form.get('date')
        
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            date_obj = datetime.utcnow().date()
            
        # Update or Create
        record = DailyRecord.query.filter_by(user_id=current_user.id, date=date_obj).first()
        if not record:
            record = DailyRecord(user_id=current_user.id, date=date_obj)
            db.session.add(record)
        
        if weight:
            record.weight = float(weight)
            # transform User weight too
            current_user.weight = float(weight)
        if water:
            record.water_intake = float(water)
        if calories:
            record.calories_consumed = int(calories)
            
        db.session.commit()
        flash('Daily record updated!', 'success')
        return redirect(url_for('daily_log'))
        
    today = datetime.utcnow().date()
    record = DailyRecord.query.filter_by(user_id=current_user.id, date=today).first()
    return render_template('daily_log.html', record=record)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000, host='0.0.0.0')
