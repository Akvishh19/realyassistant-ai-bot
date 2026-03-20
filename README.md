# RealtyAssistant - AI Lead Qualification Bot

An AI-powered lead qualification bot for real estate that interacts with leads via voice or chat, extracts information, searches properties, and applies qualification rules.

## 📋 Project Overview

This bot automates the lead qualification process for a real estate company. It follows a script to extract key information from leads, searches for matching properties, applies deterministic qualification rules, and stores full transcripts with JSON summaries.

## 🚀 Features

- **Lead Management**: Add and track leads with status
- **Voice Calls**: Twilio integration with automatic fallback to chat
- **AI Conversation**: Bot follows script to extract:
  - Confirmed contact name
  - Location preference
  - Property type (Residential/Commercial)
  - Topology (1BHK/2BHK/3BHK/4BHK or Shop/Office/Plot)
  - Budget (parsed to numeric range)
  - Sales representative consent
- **Property Search**: realtyassistant.in API integration with retry logic
- **Qualification Rules**: 7 deterministic rules with detailed reasons
- **Data Persistence**: SQL Server database with full transcripts and JSON summaries

## 🛠️ Tech Stack

| Technology | Purpose |
|------------|---------|
| Python Flask | Backend web framework |
| SQL Server | Database with Windows Authentication |
| Twilio | Voice calls and speech recognition |
| pyodbc | SQL Server connection |
| tenacity | Retry/backoff logic for API calls |
| HTML/CSS | Frontend interface |

## 📁 Project Structure

realtyassistant-bot/
├── app.py # Main Flask application
├── models.py # Database models
├── config.py # Configuration
├── prompts.py # Bot conversation prompts
├── voice_service.py # Twilio voice integration
├── realty_api.py # realtyassistant.in API with retry
├── requirements.txt # Dependencies
├── .env # Environment variables (not in repo)
├── database.sql # SQL Server schema
├── templates/ # HTML templates
│ ├── index.html
│ ├── leads.html
│ ├── new_lead.html
│ ├── chat.html
│ ├── results.html
│ └── result_detail.html
└── static/
└── style.css

## ⚙️ Installation & Setup

### Prerequisites
- Python 3.8+
- SQL Server with ODBC Driver 17
- Twilio Account (free trial available)

1. Clone repository
   git clone https://github.com/Akvishh19/realyassistant-ai-bot.git
   cd realyassistant-ai-bot

2. Create virtual environment
   python -m venv venv
   venv\Scripts\activate

3. Install dependencies
   pip install -r requirements.txt

4. Run database.sql in SSMS

5. Create .env file with credentials

6. Run application
   python app.py

7. Open browser
   http://localhost:5000

## Qualification Rules

All 7 rules must pass:
1. Valid location
2. Valid property type
3. Valid topology
4. Valid budget
5. Consent given
6. Properties found > 0
7. Minimum 5 properties

## Database Tables

- Leads - Lead information
- Conversations - Chat sessions
- Messages - Full transcripts
- QualificationResults - JSON summaries
- PropertySearchCache - API cache

**##📞 Voice Call Setup**

- Create Twilio account (free trial at https://www.twilio.com)
- Purchase a phone number
- Configure webhooks in Twilio Console:
- Voice URL: {BASE_URL}/api/voice/response
- Status URL: `{BASE_URL

  ## Author
Akanksha Vishwakarma
