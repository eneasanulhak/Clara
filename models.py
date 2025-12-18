from extensions import db
from datetime import datetime

class ChatConversation(db.Model):
    __tablename__ = 'chat_conversations' 

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(255), nullable=False, index=True) 
    sender = db.Column(db.String(50), nullable=False) 
    message = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    user_data_id = db.Column(db.Integer, db.ForeignKey('user_data.id'), nullable=False, index=True)
    tipo_chat = db.Column(db.String(50), nullable=False, default='web')
    
    user_data = db.relationship('UserData', backref='conversations')
    
    def __repr__(self):
        return f"<ChatConversation {self.id} | Session: {self.session_id} | Sender: {self.sender}>"

class UserData(db.Model):
    __tablename__ = 'user_data' 

    id = db.Column(db.Integer, primary_key=True)
    user_identifier = db.Column(db.String(255), unique=True, nullable=False, index=True) # Ex: ID do Facebook, WhatsApp, E-mail
    name = db.Column(db.String(255))
    email = db.Column(db.String(255))
    phone = db.Column(db.String(50))
    
    def __repr__(self):
        return f"<UserData {self.id} | Identifier: {self.user_identifier}>"

