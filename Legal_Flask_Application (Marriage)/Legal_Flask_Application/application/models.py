from .db import db

class ConversationHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(255), nullable=False)
    session_id = db.Column(db.String(255), nullable=False)
    message_type = db.Column(db.Enum('user', 'ai'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    message_source=db.Column(db.Text,nullable=False)
    timestamp = db.Column(db.DateTime, default=db.func.current_timestamp())