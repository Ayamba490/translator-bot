"""
WHATSAPP TRANSLATOR BOT - RAILWAY DEPLOY VERSION
9 Languages: Luganda, Runyankole, Swahili, French, Spanish, Italian, German, Latin
"""

import os
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
import pandas as pd
from dotenv import load_dotenv

# Load .env file for local development
load_dotenv()

# ============================================================================
# LOAD CREDENTIALS FROM ENVIRONMENT VARIABLES
# ============================================================================

TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID', '')
TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN', '')

if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
    print("⚠️  WARNING: Twilio credentials not found in environment variables!")

# ============================================================================
# LANGUAGE CONFIGURATION
# ============================================================================

LANGUAGES = {
    'luganda': {
        'name': 'Luganda 🇺🇬',
        'code': 'lg',
        'has_grammar': True,
        'has_ai': False
    },
    'runyankole': {
        'name': 'Runyankole 🇺🇬',
        'code': 'rn',
        'has_grammar': True,
        'has_ai': False
    },
    'swahili': {
        'name': 'Swahili 🇰🇪',
        'code': 'sw',
        'has_grammar': False,
        'has_ai': True
    },
    'french': {
        'name': 'French 🇫🇷',
        'code': 'fr',
        'has_grammar': False,
        'has_ai': True
    },
    'spanish': {
        'name': 'Spanish 🇪🇸',
        'code': 'es',
        'has_grammar': False,
        'has_ai': True
    },
    'italian': {
        'name': 'Italian 🇮🇹',
        'code': 'it',
        'has_grammar': False,
        'has_ai': True
    },
    'german': {
        'name': 'German 🇩🇪',
        'code': 'de',
        'has_grammar': False,
        'has_ai': True
    },
    'latin': {
        'name': 'Latin 🏛️',
        'code': 'la',
        'has_grammar': False,
        'has_ai': True
    }
}

# ============================================================================
# LOAD DATASETS
# ============================================================================

print("📚 Loading datasets...")
datasets = {}

for lang in ['luganda', 'runyankole', 'swahili']:
    try:
        datasets[lang] = pd.read_csv(f"datasets/{lang}.csv")
        print(f"  ✓ {lang.capitalize()}: {len(datasets[lang])} phrases")
    except Exception as e:
        datasets[lang] = pd.DataFrame(columns=['english', lang])
        print(f"  ⚠️  {lang.capitalize()}: No dataset (will use grammar/AI only)")

# ============================================================================
# GRAMMAR RULES
# ============================================================================

LUGANDA_GRAMMAR = {
    "subject_prefixes": {
        "i": "n", "you": "o", "he": "a", "she": "a", "we": "tu", "they": "ba"
    },
    "object_prefixes": {
        "me": "n", "you": "ku", "him": "mu", "her": "mu", "us": "tu", "them": "ba"
    },
    "verb_roots": {
        "love": "agala", "eat": "lya", "drink": "nywa", "go": "genda",
        "come": "jja", "see": "laba", "want": "agala", "need": "etaaga",
        "know": "manyi", "speak": "yogera", "understand": "tegeera",
        "help": "yamba", "give": "wa", "take": "twala", "work": "kola",
        "sleep": "eebaka", "cook": "fumba", "read": "soma", "write": "wandiika"
    },
    "nouns": {
        "water": "amazzi", "food": "emmere", "person": "omuntu",
        "book": "ekitabo", "house": "ennyumba", "money": "ssente"
    }
}

RUNYANKOLE_GRAMMAR = {
    "subject_prefixes": {
        "i": "n", "you": "o", "he": "a", "she": "a", "we": "tu", "they": "ba"
    },
    "object_prefixes": {
        "me": "n", "you": "ku", "him": "mu", "her": "mu", "us": "tu", "them": "ba"
    },
    "verb_roots": {
        "love": "kunda", "eat": "rya", "drink": "nywa", "go": "ja",
        "come": "ija", "see": "reeba", "want": "kwenda", "need": "kwetaaga",
        "know": "manyi", "speak": "gamba", "understand": "tegeera",
        "help": "yamba", "give": "ha", "take": "tunga", "work": "kora",
        "sleep": "raara", "cook": "teeka", "read": "soma", "write": "handika"
    },
    "nouns": {
        "water": "amazzi", "food": "ekyokulya", "person": "omuntu",
        "book": "ekitabo", "house": "enju", "money": "ensimbi"
    }
}

# ============================================================================
# AI TRANSLATION
# ============================================================================

try:
    from deep_translator import GoogleTranslator
    AI_AVAILABLE = True
    print("✓ AI Translation enabled (Google Translate)")
except ImportError:
    AI_AVAILABLE = False
    print("⚠️  AI not available - install: pip install deep-translator")

# ============================================================================
# TRANSLATION ENGINE
# ============================================================================

class GrammarEngine:
    """Generate translations using grammar rules"""
    
    def __init__(self, language):
        self.grammar = LUGANDA_GRAMMAR if language == 'luganda' else RUNYANKOLE_GRAMMAR
    
    def parse_sentence(self, text):
        """Parse English sentence into components"""
        words = text.lower().strip().split()
        
        helpers = ["do", "does", "did", "will", "is", "are", "am", "was", "were", "not"]
        words = [w for w in words if w not in helpers]
        
        if len(words) < 2:
            return None
        
        return {
            "subject": words[0],
            "verb": words[1],
            "object": " ".join(words[2:]) if len(words) > 2 else None
        }
    
    def conjugate(self, parsed):
        """Generate translation from parsed sentence"""
        if not parsed or not parsed["verb"]:
            return None
        
        subject = parsed["subject"]
        verb = parsed["verb"]
        obj = parsed["object"]
        
        subj_prefix = self.grammar["subject_prefixes"].get(subject, "")
        verb_root = self.grammar["verb_roots"].get(verb, None)
        
        if not subj_prefix or not verb_root:
            return None
        
        word = subj_prefix
        
        if obj and obj in self.grammar["object_prefixes"]:
            word += self.grammar["object_prefixes"][obj]
        
        word += verb_root
        
        if obj and obj not in self.grammar["object_prefixes"]:
            noun = self.grammar["nouns"].get(obj, obj)
            word = word + " " + noun
        
        return word
    
    def translate(self, text):
        """Full translation pipeline"""
        parsed = self.parse_sentence(text)
        if parsed:
            return self.conjugate(parsed)
        return None

def find_in_dataset(text, target_lang):
    """Search dataset for exact match"""
    if target_lang not in datasets:
        return None
    
    dataset = datasets[target_lang]
    text_lower = text.lower().strip()
    
    for idx, row in dataset.iterrows():
        try:
            if text_lower == str(row['english']).lower().strip():
                return row[target_lang]
        except:
            continue
    
    return None

def translate_with_grammar(text, target_lang):
    """Use grammar rules to generate translation"""
    if not LANGUAGES[target_lang]['has_grammar']:
        return None
    
    engine = GrammarEngine(target_lang)
    return engine.translate(text)

def translate_with_ai(text, target_lang):
    """Use AI for translation"""
    if not AI_AVAILABLE or not LANGUAGES[target_lang]['has_ai']:
        return None
    
    try:
        lang_code = LANGUAGES[target_lang]['code']
        translator = GoogleTranslator(source='auto', target=lang_code)
        result = translator.translate(text)
        return result
    except Exception as e:
        print(f"AI translation error: {e}")
        return None

def translate(text, target_lang='french', use_ai=True):
    """
    Master translation function
    Priority: Dataset → Grammar → AI
    """
    result = find_in_dataset(text, target_lang)
    if result:
        return f"✓ {result}"
    
    if LANGUAGES[target_lang]['has_grammar']:
        result = translate_with_grammar(text, target_lang)
        if result:
            return f"✓ {result}"
    
    if use_ai and LANGUAGES[target_lang]['has_ai']:
        result = translate_with_ai(text, target_lang)
        if result:
            return f"✓ {result}"
    
    return "❌ Translation not found. Try simpler phrases or add to dataset."

# ============================================================================
# USER SESSIONS
# ============================================================================

user_sessions = {}

def get_user_session(phone_number):
    """Get or create user session"""
    if phone_number not in user_sessions:
        user_sessions[phone_number] = {
            "language": "french",
            "ai_enabled": True
        }
    return user_sessions[phone_number]

# ============================================================================
# FLASK APP
# ============================================================================

app = Flask(__name__)

@app.route('/whatsapp', methods=['POST'])
def whatsapp_webhook():
    """Handle incoming WhatsApp messages"""
    incoming_msg = request.values.get('Body', '').strip()
    from_number = request.values.get('From', '')
    
    session = get_user_session(from_number)
    
    resp = MessagingResponse()
    msg = resp.message()
    
    cmd = incoming_msg.lower()
    
    if cmd in ['start', 'help', 'menu']:
        response_text = """🌍 *9-LANGUAGE TRANSLATOR*

🗣️ *Languages:*
• luganda 🇺🇬
• runyankole 🇺🇬
• swahili 🇰🇪
• french 🇫🇷
• spanish 🇪🇸
• italian 🇮🇹
• german 🇩🇪
• latin 🏛️

📖 *Commands:*
• switch - Cycle languages
• [language] - Jump to language
• list - Show all languages
• ai on/off - Toggle AI
• help - This menu

💡 *Examples:*
hello | I love you | good morning

*Current:* {}
*AI:* {}""".format(
            LANGUAGES[session['language']]['name'],
            "ON ✓" if session['ai_enabled'] else "OFF"
        )
        msg.body(response_text)
    
    elif cmd == 'switch':
        lang_list = list(LANGUAGES.keys())
        current_index = lang_list.index(session['language'])
        session['language'] = lang_list[(current_index + 1) % len(lang_list)]
        msg.body(f"✓ Switched to *{LANGUAGES[session['language']]['name']}*")
    
    elif cmd in LANGUAGES:
        session['language'] = cmd
        msg.body(f"✓ Switched to *{LANGUAGES[cmd]['name']}*")
    
    elif cmd in ['languages', 'list']:
        lang_list = "\n".join([f"• {key} - {info['name']}" for key, info in LANGUAGES.items()])
        msg.body(f"🗣️ *Available Languages:*\n\n{lang_list}\n\nType language name to switch")
    
    elif cmd == 'ai on':
        session['ai_enabled'] = True
        msg.body("✓ AI translation enabled")
    
    elif cmd == 'ai off':
        session['ai_enabled'] = False
        msg.body("✓ AI disabled (using dataset and grammar only)")
    
    else:
        target_lang = session['language']
        use_ai = session['ai_enabled']
        
        result = translate(incoming_msg, target_lang, use_ai)
        
        response_text = f"""🔍 *{LANGUAGES[target_lang]['name']}*

{result}

_Type 'help' for commands_"""
        
        msg.body(response_text)
    
    return str(resp)

@app.route('/')
def home():
    """Home page - shows bot is running"""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>WhatsApp Translator Bot</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                max-width: 800px;
                margin: 50px auto;
                padding: 20px;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
            }
            .container {
                background: rgba(255, 255, 255, 0.1);
                padding: 30px;
                border-radius: 10px;
                backdrop-filter: blur(10px);
            }
            h1 { margin: 0 0 20px 0; }
            .status { color: #4ade80; font-size: 24px; }
            ul { text-align: left; }
            li { margin: 10px 0; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🌍 WhatsApp Translator Bot</h1>
            <p class="status">✓ Bot is Running!</p>
            
            <h2>Supported Languages:</h2>
            <ul>
                <li>🇺🇬 Luganda (Grammar Rules)</li>
                <li>🇺🇬 Runyankole (Grammar Rules)</li>
                <li>🇰🇪 Swahili (AI)</li>
                <li>🇫🇷 French (AI)</li>
                <li>🇪🇸 Spanish (AI)</li>
                <li>🇮🇹 Italian (AI)</li>
                <li>🇩🇪 German (AI)</li>
                <li>🏛️ Latin (AI)</li>
            </ul>
            
            <h2>Setup:</h2>
            <ol>
                <li>Configure Twilio webhook to: <code>/whatsapp</code></li>
                <li>Join WhatsApp sandbox</li>
                <li>Send messages to test!</li>
            </ol>
            
            <p style="margin-top: 30px; font-size: 14px; opacity: 0.8;">
                Powered by AI Translation • Grammar Rules • Flask
            </p>
        </div>
    </body>
    </html>
    """

# ============================================================================
# RUN SERVER - Railway compatible
# ============================================================================

if __name__ == '__main__':
    PORT = int(os.environ.get("PORT", 5000))

    print("\n" + "="*70)
    print("🌍 WHATSAPP TRANSLATOR BOT - STARTING (Railway)")
    print("="*70)
    print("\n📚 Languages loaded:")
    for key, info in LANGUAGES.items():
        features = []
        if info['has_grammar']:
            features.append("Grammar")
        if info['has_ai']:
            features.append("AI")
        print(f"  {info['name']:20} - {', '.join(features)}")
    
    print("\n⚙️  Configuration:")
    print(f"  • AI Translation: {'✓ Enabled' if AI_AVAILABLE else '✗ Disabled'}")
    print(f"  • Twilio SID: {TWILIO_ACCOUNT_SID[:10]}..." if TWILIO_ACCOUNT_SID else "  • Twilio: ⚠️  NOT CONFIGURED")
    print(f"  • Port: {PORT}")
    print(f"\n🚀 Server starting on 0.0.0.0:{PORT}")
    print("="*70 + "\n")
    
    app.run(host='0.0.0.0', port=PORT, debug=False)