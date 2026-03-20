# RealtyAssistant Integration Notes

## Twilio Voice Integration
-TWILIO_ACCOUNT_SID=your_account_sid
-TWILIO_AUTH_TOKEN=your_auth_token
-TWILIO_PHONE_NUMBER=your_twilio_number
- Voice URL: https://unthreatening-bernarda-galvanically.ngrok-free.dev/api/voice/response
- Status URL: https://unthreatening-bernarda-galvanically.ngrok-free.dev/api/voice/status

## Audio-to-Text Provider
Twilio built-in speech recognition
- Model: phone_call
- Enhanced: true
- Language: en-US

## Retry/Backoff Strategy
- Max retries: 3
- Exponential backoff: 2s, 4s, 8s
- Fallback to simulated data if API fails

## Fallback Mechanism
Voice fails → Chat
API fails → Simulated data