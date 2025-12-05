import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import functools
from flask import (
    Blueprint,Flask,g,flash,session, render_template, request, redirect, url_for,jsonify
)
from werkzeug.security import check_password_hash, generate_password_hash
from application.conversation import generate_answer, generate_keywords
from application.models import ConversationHistory
import json
import uuid
from application.db import db
from sqlalchemy.sql import func
from sqlalchemy import text
from application.auth import User
from application.config_manager import ConfigManager

bp = Blueprint('chat', __name__)

# config_path = "C:/Virtual Logic/Legal_Flask_Application/app_config.json"
# with open(config_path, 'r') as file:
#     config = json.load(file)

config=ConfigManager.load_config()

@bp.route('/')
def main_page():
    if session.get("user_id") is None:
        return redirect(url_for("auth.login"))
    
    if session.get("session_id") is None:
        session["session_id"] = str(uuid.uuid4())

    # Check user role and update permissions if admin
    user = User.query.get(session.get("user_id"))
    if user.web_role == 'admin':
        # Ensure admin has all permissions
        all_permissions = "Science,Apologetic,Ethic,Marriage"
        if user.document_permission != all_permissions:
            user.document_permission = all_permissions
            db.session.commit()

    # Check user role and redirect accordingly
    if g.user.web_role == 'admin':
        return render_template("conversation/main_page_admin.html")
    else:
        return render_template("conversation/main_page.html")

@bp.route("/chat", methods=["POST"])
def chat():
    user_message = request.json.get("message")
    category = request.json.get("category") 
    user_id = session.get("user_id")

    # Original
    #session_id = request.json.get("session_id")

    # Modified
    session_id = request.json.get("session_id") or session.get("session_id")

    print(user_id,session_id)

    if user_message and category and user_id and session_id:
        try:
            # Store user message
            user_chat = ConversationHistory(
                user_id=user_id,
                session_id=session_id,
                message_type='user',
                message=user_message,
                message_source="None"
            )
            db.session.add(user_chat)

            if category == "Science":
                document_path = config['file_name']['Science_file_read']
                pkl_file = config['processed_pkl_file']['Science_pkl_file']
                mysql_table = config['mysql_database']['Science_table']
            elif category == "Apologetic":
                document_path = config['file_name']['Apologetic_file_read']
                pkl_file = config['processed_pkl_file']['Apologetic_pkl_file']
                mysql_table = config['mysql_database']['Apologetic_table']
            elif category == "Ethic":
                document_path = config['file_name']['Ethic_file_read']
                pkl_file = config['processed_pkl_file']['Ethic_pkl_file']
                mysql_table = config['mysql_database']['Ethic_table']
            elif category == "Marriage":
                document_path = config['file_name']['Marriage_file_read']
                pkl_file = config['processed_pkl_file']['Marriage_pkl_file']
                mysql_table = config['mysql_database']['Marriage_table']
            else:
                return jsonify({"response": "Invalid category."})
            
            ##bot_response = generate_keywords(user_message)
            bot_response,citation=generate_answer(user_message,language="English",document_path=document_path,pkl_file=pkl_file,mysql_table=mysql_table)
            
            formatted_response = bot_response.replace('\n', '<br>')

            json_data=json.dumps(citation)

            # Store bot response
            bot_chat = ConversationHistory(
                user_id=user_id,
                session_id=session_id,
                message_type='ai',
                message=formatted_response,
                message_source=json_data
            )
            db.session.add(bot_chat)
            db.session.commit()

            #return jsonify({"response": bot_response})
            return jsonify({
                'response': bot_response,
                'citations': citation
                # 'citations': citations  # Add citations to response
            })
        
        except Exception as e:
            db.session.rollback()
            print(f"Error: {str(e)}")
            return jsonify({"error": "Failed to process request"}), 500
        
    return jsonify({"response": "Something went wrong."})

@bp.route('/update_category', methods=['POST'])
def update_category():
    data = request.get_json()
    category = data.get('category')
    if category:
        # You might want to store or process this category if needed
        session['current_category'] = category  # Optional: store in session
        return jsonify({"status": "success", "category": category})
    else:
        return jsonify({"status": "error", "message": "No category provided"}), 400


@bp.route("/chat_history", methods=["GET"])
def chat_history():
    user_id = session.get("user_id")
    if user_id:
        # Get first message for each session along with timestamp
        subquery = db.session.query(
            ConversationHistory.session_id,
            ConversationHistory.message,
            ConversationHistory.timestamp,
            func.row_number().over(
                partition_by=ConversationHistory.session_id,
                order_by=ConversationHistory.timestamp
            ).label('rn')
        ).filter(
            ConversationHistory.user_id == user_id,
            ConversationHistory.message_type == 'user'  # Only get user messages
        ).subquery()

        # Get sessions where rn=1 (first message of each session)
        sessions = db.session.query(
            subquery.c.session_id,
            subquery.c.message,
            subquery.c.timestamp
        ).filter(subquery.c.rn == 1).all()
        
        return jsonify([{
            "session_id": session.session_id,
            "first_message": session.message,
            "timestamp": session.timestamp.isoformat()
        } for session in sessions])
    return jsonify([])

@bp.route("/new_chat", methods=["POST"])
def new_chat():
    session["session_id"] = str(uuid.uuid4())
    return jsonify({"session_id": session["session_id"]})

@bp.route("/chat_history/<session_id>", methods=["GET"])
def get_chat_history(session_id):
    user_id = session.get("user_id")
    if user_id:
        messages = ConversationHistory.query.filter_by(user_id=user_id, session_id=session_id).all()
        return jsonify([{
            "message_type": m.message_type, 
            "message": m.message,
            "message_source": m.message_source  # Add the message source
        } for m in messages])
    return jsonify([])

@bp.route("/delete_all_chats", methods=["POST"])
def delete_all_chats():
    try:
        # Execute SQL commands using text()
        db.session.execute(text("SET SQL_SAFE_UPDATES = 0"))
        db.session.execute(text("DELETE FROM conversation_history"))
        db.session.execute(text("SET SQL_SAFE_UPDATES = 1"))
        db.session.commit()
        return jsonify({"success": True})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)})

@bp.route('/delete_chat/<session_id>', methods=['DELETE'])
def delete_chat(session_id):
    try:
        ConversationHistory.query.filter_by(
            session_id=session_id,
            user_id=session.get("user_id")
        ).delete()
        db.session.commit()
        return jsonify({'status': 'success'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
@bp.route('/admin/users')
def admin_users():
    if g.user is None or g.user.web_role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    users = User.query.all()
    return jsonify([{
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'web_role': user.web_role,
        'job_department': user.job_department,
        'created_at': user.date_only
    } for user in users])

@bp.route('/admin/user/<int:user_id>', methods=['GET', 'DELETE'])
def manage_user(user_id):
    if g.user is None or g.user.web_role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    if request.method == 'GET':
        user = User.query.get_or_404(user_id)
        return jsonify({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'web_role': user.web_role,
            'job_department': user.job_department
        })
    elif request.method == 'DELETE':
        user = User.query.get_or_404(user_id)
        db.session.delete(user)
        db.session.commit()
        return jsonify({'message': 'User deleted successfully'})

@bp.route('/admin/user/<int:user_id>/role', methods=['PUT'])
def update_user_role(user_id):
    if g.user is None or g.user.web_role != 'admin':
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    try:
        data = request.get_json()
        new_role = data.get('role')
        
        if new_role not in ['admin', 'user']:
            return jsonify({'success': False, 'message': 'Invalid role'}), 400
        
        user = User.query.get_or_404(user_id)
        
        if user.id == g.user.id and new_role != 'admin':
            return jsonify({
                'success': False, 
                'message': 'Cannot remove admin role from yourself'
            }), 400
        
        user.web_role = new_role
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Role updated to {new_role}'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@bp.route('/user/<int:user_id>', methods=['DELETE'])
# @login_required
# @admin_required
def delete_user(user_id):
    try:
        user = User.query.get_or_404(user_id)
        db.session.delete(user)
        db.session.commit()

        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@bp.route('/user/<int:user_id>/permissions', methods=['GET'])
def get_user_permissions(user_id):
    try:
        user = User.query.get_or_404(user_id)
        # Return the raw permission string
        return jsonify(user.document_permission)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@bp.route('/user/<int:user_id>/permissions', methods=['PUT'])
def update_user_permissions(user_id):
    try:
        user = User.query.get_or_404(user_id)
        data = request.get_json()
        # Update the document_permission field with the new permission string
        user.document_permission = data.get('permissions', '')
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500