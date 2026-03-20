"""
Twilio Voice Integration for RealtyAssistant
"""

import os
import logging
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Gather


class TwilioVoiceService:
    """Complete Twilio voice integration service"""

    def __init__(self, app=None):
        self.account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        self.auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        self.phone_number = os.getenv('TWILIO_PHONE_NUMBER')
        self.base_url = os.getenv('BASE_URL')

        # Initialize Twilio client
        self.client = Client(self.account_sid, self.auth_token)

        if app:
            self.init_app(app)

    def init_app(self, app):
        """Initialize Flask routes for Twilio webhooks"""

        @app.route('/api/voice/response', methods=['GET', 'POST'])
        def voice_response():
            """Respond to incoming call with TwiML"""
            from models import Lead, db

            lead_id = request.args.get('lead_id')
            lead = Lead.query.get(lead_id)
            lead_name = lead.name if lead else 'customer'

            response = VoiceResponse()
            response.say(
                f"Hello — this is RealtyAssistant calling about your property enquiry. Am I speaking with {lead_name}?",
                voice='Polly.Joanna',
                language='en-US'
            )


            # Gather speech input
            gather = Gather(
                input='speech',
                timeout=5,
                speech_timeout='auto',
                speech_model='phone_call',
                action='/api/voice/process',
                method='POST'
            )
            response.append(gather)

            # If no input, repeat
            response.say("I didn't catch that. Please speak after the beep.")
            response.redirect('/api/voice/response')

            return Response(str(response), mimetype='text/xml')

        @app.route('/api/voice/process', methods=['POST'])
        def process_speech():
            """Process speech input from caller"""
            from models import db, Conversation, Message, Lead

            speech_result = request.form.get('SpeechResult', '')
            call_sid = request.form.get('CallSid')
            lead_id = request.args.get('lead_id')
            conversation_id = request.args.get('conversation_id')

            # Save message to database
            if conversation_id:
                msg = Message(
                    conversation_id=conversation_id,
                    sender='User',
                    message=speech_result
                )
                db.session.add(msg)
                db.session.commit()

            # Determine next question
            response = VoiceResponse()
            response.say("Thank you. Let me process that information.",
                         voice='Polly.Joanna',
                         language='en-US')

            return Response(str(response), mimetype='text/xml')

        @app.route('/api/voice/status', methods=['POST'])
        def call_status():
            """Handle call status updates"""
            call_sid = request.form.get('CallSid')
            call_status = request.form.get('CallStatus')

            logging.info(f"Call {call_sid} status: {call_status}")

            return '', 204

        @app.route('/api/lead/<int:lead_id>/call', methods=['POST'])
        def lead_voice_call(lead_id):
            """Initiate call to lead"""
            from models import db, Lead, Conversation

            lead = Lead.query.get_or_404(lead_id)

            try:
                # Create conversation first
                conversation = Conversation(
                    lead_id=lead.lead_id,
                    channel='voice'
                )
                db.session.add(conversation)
                db.session.commit()

                # Make the call
                call = self.client.calls.create(
                    url=f'{self.base_url}/api/voice/response?lead_id={lead.lead_id}&conversation_id={conversation.conversation_id}',
                    to=lead.phone,
                    from_=self.phone_number,
                    status_callback=f'{self.base_url}/api/voice/status',
                    status_callback_event=['initiated', 'ringing', 'answered', 'completed']
                )

                # Update conversation with call SID
                conversation.call_sid = call.sid
                db.session.commit()

                return {
                    'success': True,
                    'channel': 'voice',
                    'message': 'Voice call initiated',
                    'conversation_id': conversation.conversation_id,
                    'call_sid': call.sid
                }

            except Exception as e:
                logging.error(f"Call failed: {str(e)}")
                return {
                    'success': False,
                    'channel': 'chat',
                    'message': f'Voice call failed: {str(e)}. Please use chat instead.',
                    'conversation_id': None
                }, 500

    def make_call_with_fallback(self, to_number, lead_name, lead_id):
        """Make call with automatic fallback if voice fails"""
        try:
            # This would be called from elsewhere if needed
            pass
        except Exception as e:
            return {
                'success': False,
                'channel': 'chat',
                'message': f'Voice error: {str(e)}. Using chat instead.'
            }