from flask import Flask, render_template, request, jsonify, redirect, url_for, Response
from models import db, Lead, Conversation, Message, QualificationResult, PropertySearchCache
from config import Config
from prompts import Prompts
from voice_service import TwilioVoiceService
from realty_api import RealtyAssistantAPI  # NEW IMPORT
from datetime import datetime, timedelta
import re
import random
import json
import logging

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)
logging.basicConfig(level=logging.INFO)
voice_service = TwilioVoiceService(app)

with app.app_context():
    db.create_all()
    print("="*50)
    print("RealtyAssistant Bot Started")
    print("Database: SQL Server")
    print("Voice: Twilio Integrated")
    print("API: realtyassistant.in with retry")
    print("="*50)

# ============================================
# Helper Functions
# ============================================

def parse_budget(budget_text):
    """Parse budget text to min and max values"""
    if not budget_text:
        return 0, 999999999

    budget_text = budget_text.lower().strip()
    min_val = 0
    max_val = 999999999

    if 'crore' in budget_text or 'cr' in budget_text:
        multiplier = 10000000
        budget_text = budget_text.replace('crore', '').replace('cr', '').strip()
    elif 'lakh' in budget_text or 'lac' in budget_text:
        multiplier = 100000
        budget_text = budget_text.replace('lakh', '').replace('lac', '').strip()
    else:
        multiplier = 1

    range_match = re.search(r'(\d+)[-\s]+(\d+)', budget_text)
    if range_match:
        min_val = float(range_match.group(1)) * multiplier
        max_val = float(range_match.group(2)) * multiplier
    else:
        num_match = re.search(r'(\d+(?:\.\d+)?)', budget_text)
        if num_match:
            val = float(num_match.group(1)) * multiplier
            min_val = val
            max_val = val * 1.2

    return min_val, max_val

def qualify_lead(extracted_data, property_count):
    """Apply qualification rules and return decision with reason"""
    rules_passed = []
    rules_failed = []

    # Rule 1: Valid location
    if extracted_data.get('location') and len(extracted_data.get('location', '').strip()) > 0:
        rules_passed.append("Location provided")
    else:
        rules_failed.append("Location not provided")

    # Rule 2: Valid property type
    property_type = extracted_data.get('property_type')
    if property_type in ['Residential', 'Commercial']:
        rules_passed.append(f"Property type: {property_type}")
    else:
        rules_failed.append("Invalid property type (must be Residential or Commercial)")

    # Rule 3: Valid topology
    topology = extracted_data.get('topology', '')
    property_type = extracted_data.get('property_type', '')

    if property_type == 'Residential':
        if topology in ['1BHK', '2BHK', '3BHK', '4BHK']:
            rules_passed.append(f"Topology: {topology}")
        else:
            rules_failed.append("Invalid BHK selection (must be 1BHK/2BHK/3BHK/4BHK)")
    elif property_type == 'Commercial':
        if topology in ['Shop', 'Office', 'Plot']:
            rules_passed.append(f"Topology: {topology}")
        else:
            rules_failed.append("Invalid commercial type (must be Shop/Office/Plot)")
    else:
        if topology:
            rules_failed.append("Topology provided but property type invalid")

    # Rule 4: Valid budget
    if extracted_data.get('budget'):
        min_val, max_val = parse_budget(extracted_data.get('budget', ''))
        if min_val > 0:
            rules_passed.append(f"Budget: {extracted_data.get('budget')}")
        else:
            rules_failed.append("Budget could not be parsed")
    else:
        rules_failed.append("Budget not provided")

    # Rule 5: Consent for sales rep
    consent = extracted_data.get('consent_for_rep')
    if consent == 'Yes':
        rules_passed.append("Consent given for sales representative")
    else:
        rules_failed.append("No consent for sales representative")

    # Rule 6: Properties found > 0
    if property_count > 0:
        rules_passed.append(f"{property_count} properties found")
    else:
        rules_failed.append("No matching properties found")

    # Rule 7: Minimum threshold
    min_threshold = app.config.get('MIN_PROPERTIES_THRESHOLD', 5)
    if property_count >= min_threshold:
        rules_passed.append(f"Meets minimum threshold ({property_count} >= {min_threshold})")
    else:
        rules_failed.append(f"Only {property_count} properties found (minimum {min_threshold} required)")

    is_qualified = len(rules_failed) == 0

    if is_qualified:
        reason = "QUALIFIED: All criteria met.\n\n"
        reason += "Requirements satisfied:\n" + "\n".join(rules_passed)
    else:
        reason = f"NOT QUALIFIED: {len(rules_failed)} requirement(s) not met.\n\n"
        reason += "Missing requirements:\n" + "\n".join(rules_failed)
        if rules_passed:
            reason += "\n\nRequirements satisfied:\n" + "\n".join(rules_passed)

    return is_qualified, reason

def get_next_bot_response(messages, lead_name):
    """Determine next bot response based on conversation stage"""
    bot_msgs = [m for m in messages if m.sender == 'Bot']
    stage = len(bot_msgs)

    if stage == 0:
        return f"Hello — this is RealtyAssistant calling about the enquiry you submitted. Am I speaking with {lead_name}?"
    elif stage == 1:
        return "Which location are you searching in?"
    elif stage == 2:
        return "Residential or Commercial?"
    elif stage == 3:
        user_msgs = [m for m in messages if m.sender == 'User']
        if user_msgs:
            last_user = user_msgs[-1].message.lower()
            if 'commercial' in last_user:
                return "Shops, Offices, or Commercial Plot?"
            else:
                return "Which BHK: 1, 2, 3, or 4?"
        else:
            return "Which BHK: 1, 2, 3, or 4?"
    elif stage == 4:
        return "What is your budget? (Please specify amount like 50 lakhs or 1 crore)"
    elif stage == 5:
        return "Would you like a sales representative to call you to discuss? (Yes/No)"
    else:
        return "Thank you for your time. We'll process your information."

def check_conversation_complete(messages):
    """Check if all required questions are answered"""
    bot_msgs = [m for m in messages if m.sender == 'Bot']
    user_msgs = [m for m in messages if m.sender == 'User']

    if len(bot_msgs) >= 6 and len(user_msgs) >= 6:
        return True
    return False

def extract_info_from_conversation(messages):
    """Extract all required information from conversation"""
    extracted = {
        'confirmed_name': None,
        'location': None,
        'property_type': None,
        'topology': None,
        'budget': None,
        'consent_for_rep': None
    }

    for i, msg in enumerate(messages):
        if msg.sender == 'User':
            prev_msg = messages[i-1] if i > 0 else None
            if prev_msg and prev_msg.sender == 'Bot':
                bot_msg = prev_msg.message.lower()

                if 'speaking with' in bot_msg or 'your name' in bot_msg:
                    extracted['confirmed_name'] = msg.message
                elif 'location' in bot_msg:
                    extracted['location'] = msg.message
                elif 'residential' in bot_msg or 'commercial' in bot_msg:
                    extracted['property_type'] = msg.message
                    if 'residential' in msg.message.lower():
                        extracted['property_type'] = 'Residential'
                    elif 'commercial' in msg.message.lower():
                        extracted['property_type'] = 'Commercial'
                elif 'bhk' in bot_msg or 'shops' in bot_msg or 'offices' in bot_msg or 'plot' in bot_msg:
                    extracted['topology'] = msg.message
                    msg_lower = msg.message.lower()
                    if '1' in msg_lower:
                        extracted['topology'] = '1BHK'
                    elif '2' in msg_lower:
                        extracted['topology'] = '2BHK'
                    elif '3' in msg_lower:
                        extracted['topology'] = '3BHK'
                    elif '4' in msg_lower:
                        extracted['topology'] = '4BHK'
                    elif 'shop' in msg_lower:
                        extracted['topology'] = 'Shop'
                    elif 'office' in msg_lower:
                        extracted['topology'] = 'Office'
                    elif 'plot' in msg_lower:
                        extracted['topology'] = 'Plot'
                elif 'budget' in bot_msg:
                    extracted['budget'] = msg.message
                elif 'sales representative' in bot_msg or 'call you' in bot_msg:
                    extracted['consent_for_rep'] = msg.message
                    if 'yes' in msg.message.lower():
                        extracted['consent_for_rep'] = 'Yes'
                    else:
                        extracted['consent_for_rep'] = 'No'

    return extracted

# UPDATED QUALIFICATION FUNCTION WITH REAL API
def process_qualification(conversation_id):
    """Process qualification using real API with fallback"""
    conversation = Conversation.query.get(conversation_id)
    messages = Message.query.filter_by(conversation_id=conversation_id).order_by(Message.timestamp).all()

    extracted = extract_info_from_conversation(messages)
    budget_min, budget_max = parse_budget(extracted.get('budget', ''))

    # Use real API with retry
    api = RealtyAssistantAPI()
    search_result = api.search_properties(
        extracted.get('location', ''),
        extracted.get('property_type', ''),
        extracted.get('topology', ''),
        budget_min,
        budget_max
    )

    property_count = search_result.get('count', 0)
    search_source = search_result.get('source', 'simulated')

    is_qualified, reason = qualify_lead(extracted, property_count)

    result = QualificationResult(
        conversation_id=conversation_id,
        lead_id=conversation.lead_id,
        confirmed_name=extracted.get('confirmed_name'),
        location=extracted.get('location'),
        property_type=extracted.get('property_type'),
        topology=extracted.get('topology'),
        budget_min=budget_min,
        budget_max=budget_max,
        budget_raw=extracted.get('budget'),
        consent_for_rep=(extracted.get('consent_for_rep', '').lower() == 'yes'),
        properties_found=property_count,
        is_qualified=is_qualified,
        final_decision='Qualified' if is_qualified else 'Not Qualified',
        qualification_reason=reason,
        search_source=search_source
    )

    result.json_summary = json.dumps({
        "lead_id": result.lead_id,
        "confirmed_name": result.confirmed_name,
        "location": result.location,
        "property_type": result.property_type,
        "topology": result.topology,
        "budget": result.budget_raw,
        "consent_for_rep": result.consent_for_rep,
        "properties_found": result.properties_found,
        "is_qualified": result.is_qualified,
        "decision": result.final_decision,
        "reason": result.qualification_reason,
        "search_source": result.search_source
    }, indent=2)

    db.session.add(result)

    lead = Lead.query.get(conversation.lead_id)
    lead.status = 'Qualified' if is_qualified else 'Disqualified'
    conversation.ended_at = datetime.now()

    if is_qualified:
        closing = "Thanks — based on your inputs, we'll have a representative call you shortly."
    else:
        closing = "Thanks for your time — we'll keep you posted if any matching properties come up."

    closing_msg = Message(
        conversation_id=conversation_id,
        sender='Bot',
        message=closing
    )
    db.session.add(closing_msg)
    db.session.commit()

    return result

# ============================================
# Routes
# ============================================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/leads')
def leads():
    all_leads = Lead.query.order_by(Lead.created_at.desc()).all()
    return render_template('leads.html', leads=all_leads)

@app.route('/lead/new', methods=['GET', 'POST'])
def new_lead():
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        email = request.form.get('email', '')

        lead = Lead(name=name, phone=phone, email=email)
        db.session.add(lead)
        db.session.commit()

        conversation = Conversation(lead_id=lead.lead_id, channel='chat')
        db.session.add(conversation)
        db.session.commit()

        greeting = f"Hello — this is RealtyAssistant calling about the enquiry you submitted. Am I speaking with {name}?"
        msg = Message(conversation_id=conversation.conversation_id,
                     sender='Bot',
                     message=greeting)
        db.session.add(msg)
        db.session.commit()

        return redirect(url_for('chat', conversation_id=conversation.conversation_id))

    return render_template('new_lead.html')

@app.route('/chat/<int:conversation_id>')
def chat(conversation_id):
    conversation = Conversation.query.get_or_404(conversation_id)
    lead = Lead.query.get(conversation.lead_id)
    messages = Message.query.filter_by(conversation_id=conversation_id).order_by(Message.timestamp).all()

    return render_template('chat.html',
                         conversation=conversation,
                         lead=lead,
                         messages=messages)

@app.route('/api/send_message', methods=['POST'])
def send_message():
    data = request.json
    conversation_id = data['conversation_id']
    user_message = data['message']

    user_msg = Message(conversation_id=conversation_id,
                      sender='User',
                      message=user_message)
    db.session.add(user_msg)
    db.session.commit()

    conversation = Conversation.query.get(conversation_id)
    lead = Lead.query.get(conversation.lead_id)
    messages = Message.query.filter_by(conversation_id=conversation_id).order_by(Message.timestamp).all()

    bot_message = get_next_bot_response(messages, lead.name)

    bot_msg = Message(conversation_id=conversation_id,
                     sender='Bot',
                     message=bot_message)
    db.session.add(bot_msg)
    db.session.commit()

    messages = Message.query.filter_by(conversation_id=conversation_id).order_by(Message.timestamp).all()
    is_complete = check_conversation_complete(messages)

    if is_complete and not conversation.ended_at:
        process_qualification(conversation_id)

    return jsonify({
        'bot_message': bot_message,
        'conversation_complete': is_complete
    })

@app.route('/results')
def results():
    results = QualificationResult.query.order_by(QualificationResult.created_at.desc()).all()
    return render_template('results.html', results=results)

@app.route('/result/<int:conversation_id>')
def view_result(conversation_id):
    result = QualificationResult.query.filter_by(conversation_id=conversation_id).first()
    if not result:
        return redirect(url_for('results'))

    conversation = Conversation.query.get(conversation_id)
    lead = Lead.query.get(conversation.lead_id)
    messages = Message.query.filter_by(conversation_id=conversation_id).order_by(Message.timestamp).all()

    return render_template('result_detail.html',
                         result=result,
                         lead=lead,
                         messages=messages)

if __name__ == '__main__':
    app.run(debug=True, port=5000)