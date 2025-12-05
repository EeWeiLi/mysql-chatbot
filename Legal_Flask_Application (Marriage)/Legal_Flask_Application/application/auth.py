import functools
from flask import (
    Blueprint,Flask,g,flash,session, render_template, request, redirect, url_for,jsonify
)
from werkzeug.security import check_password_hash, generate_password_hash
# from application.db import get_db
from .db import db
from sqlalchemy.exc import IntegrityError
from datetime import datetime


# Define User Model
class User(db.Model):
    __tablename__ = 'user'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username=db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    web_role=db.Column(db.String(255), nullable=False)
    job_department = db.Column(db.String(255), nullable=False)
    document_permission= db.Column(db.String(255), nullable=False)
    password = db.Column(db.String(255), nullable=False)
    created_at=db.Column(db.DateTime, nullable=False)
    
    @property
    def date_only(self):
        return self.created_at.strftime('%Y-%d-%m')

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.route('/login', methods=('GET', 'POST'))
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        #db = get_db()
        error = None

        user = User.query.filter_by(email=email).first()

        if user is None:
            error = 'Invalid email. Please try again.'
        elif not check_password_hash(user.password, password):
            error = 'Incorrect password. Please try again.'

        if error is None:
            session.clear()
            session['user_id'] = user.id

            return redirect(url_for('index'))

        flash(error)
        return redirect(url_for('auth.login'))

    return render_template('auth/login.html')

@bp.route('/register', methods=('GET', 'POST'))
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        job_department = request.form['job_department']

        exitsting_user=User.query.first()
        role="admin" if exitsting_user is None else "user"

        if role=="admin":
            document_permission="Science,Apologetic,Ethic,Marriage"
        else:
            if job_department=="Engineering":
                document_permission="Science"
            elif job_department=="Marketing":
                document_permission="Apologetic"
            elif job_department=="Sales":
                document_permission="Ethic"
            elif job_department=="HR":
                document_permission="Ethic"

        # db = get_db()
        error = None

        if not email:
            error = 'Email is required.'
        elif not username:
            error = 'Username is required.'
        elif not password:
            error = 'Password is required.'
        elif not job_department:
            error = 'Job department is required.'

        if error is None:
            try:
                new_user = User(
                    username=username,
                    email=email, 
                    web_role=role,
                    job_department=job_department, 
                    document_permission=document_permission,
                    password=generate_password_hash(password),
                    created_at=datetime.utcnow()
                )
                db.session.add(new_user)
                db.session.commit()
                return jsonify({
                    'status': 'success',
                    'message': 'Registration successful! Please login.',
                    'redirect': url_for('auth.login')
                })
            except IntegrityError as e:
                db.session.rollback()

                if "Duplicate entry" in str(e.orig):
                    if "username" in str(e.orig):
                        message = f"Username {username} is already taken."
                    else:
                        message = f"Email {email} is already registered."
                return jsonify({
                    'status': 'error',
                    'message': message
                }), 400
            


                # return redirect(url_for("auth.login"))

        return jsonify({
            'status': 'error',
            'message': error
        }), 400
    
        flash(error)

    return render_template('auth/register.html')

# Route for the "Forgot Password" page
@bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']

        error = None

        user_email = User.query.filter_by(email=email).first()
        
        if user_email is None:
            error = 'Your email entered was not found in our application.'
        
        if error is None:
            session.clear()
            session['user_id'] = user_email.id
            return redirect(url_for('auth.reset_password'))

        flash(error)
    return render_template('auth/forgot_password.html')

@bp.route('/reset-password', methods=['GET', 'POST'])
def reset_password():

    if 'user_id' not in session:
        flash('Please go through the forgot password process first.')
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        new_password = request.form['new_password']
        confirm_password = request.form['confirm_password']

        error=None

        if new_password != confirm_password:
            error = 'Passwords do not match.'
        
        if not new_password:
            error = 'Password is required.'
        elif len(new_password) < 1:
            error = 'Password must be at least 1 characters long.'
        
        # If no errors, proceed with password reset
        if error is None:
            try:
                user=User.query.get(session['user_id'])

                if user:
                    user.password=generate_password_hash(new_password)

                    db.session.commit()

                    session.clear()
                
                    #flash('Password successfully reset. Please log in.')
                    return redirect(url_for('auth.success_reset_password'))
            
                else:
                    error='User not found'
                    flash(error)

            except Exception as e:
                db.session.rollback()
                error = 'An error occurred while resetting the password.'
        
        flash(error)

    return render_template('auth/reset_password.html')

@bp.route('/success-reset-password', methods=['GET', 'POST'])
def success_reset_password():
    
    return render_template('auth/success_reset_password.html')

def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            return redirect(url_for('auth.login'))

        return view(**kwargs)

    return wrapped_view

@bp.before_app_request
def load_logged_in_user():
    user_id = session.get('user_id')
    
    if user_id is None:
        g.user = None
    else:
        try:
            g.user = User.query.get(user_id)
        except Exception as e:
            print(f"Database error: {e}")
            g.user = None

@bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))

