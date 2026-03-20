from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
import json

db = SQLAlchemy()

class Lead(db.Model):
    __tablename__ = 'Leads'
    
    lead_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100))
    status = db.Column(db.String(20), default='New')
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    conversations = db.relationship('Conversation', backref='lead', lazy=True)
    qualifications = db.relationship('QualificationResult', backref='lead', lazy=True)

class Conversation(db.Model):
    __tablename__ = 'Conversations'
    
    conversation_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    lead_id = db.Column(db.Integer, db.ForeignKey('Leads.lead_id'))
    started_at = db.Column(db.DateTime, default=datetime.now)
    ended_at = db.Column(db.DateTime)
    channel = db.Column(db.String(10), default='chat')
    call_sid = db.Column(db.String(100))
    call_status = db.Column(db.String(20))
    
    messages = db.relationship('Message', backref='conversation', lazy=True)

class Message(db.Model):
    __tablename__ = 'Messages'
    
    message_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('Conversations.conversation_id'))
    sender = db.Column(db.String(20))
    message = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.now)

class QualificationResult(db.Model):
    __tablename__ = 'QualificationResults'
    
    result_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('Conversations.conversation_id'))
    lead_id = db.Column(db.Integer, db.ForeignKey('Leads.lead_id'))
    
    confirmed_name = db.Column(db.String(100))
    location = db.Column(db.String(200))
    property_type = db.Column(db.String(20))
    topology = db.Column(db.String(50))
    budget_min = db.Column(db.Float)
    budget_max = db.Column(db.Float)
    budget_raw = db.Column(db.String(100))
    consent_for_rep = db.Column(db.Boolean, default=False)
    properties_found = db.Column(db.Integer, default=0)
    is_qualified = db.Column(db.Boolean)
    final_decision = db.Column(db.String(20))
    qualification_reason = db.Column(db.Text)
    json_summary = db.Column(db.Text)
    search_source = db.Column(db.String(20), default='simulated')  # New field
    created_at = db.Column(db.DateTime, default=datetime.now)

# NEW CACHE TABLE
class PropertySearchCache(db.Model):
    __tablename__ = 'PropertySearchCache'
    
    cache_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    location = db.Column(db.String(200))
    property_type = db.Column(db.String(20))
    topology = db.Column(db.String(50))
    budget_min = db.Column(db.Float)
    budget_max = db.Column(db.Float)
    results_count = db.Column(db.Integer)
    results_json = db.Column(db.Text)
    cached_at = db.Column(db.DateTime, default=datetime.now)
    expires_at = db.Column(db.DateTime, default=lambda: datetime.now() + timedelta(hours=24))