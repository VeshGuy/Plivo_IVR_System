import os
import json
import logging
from flask import Flask, request, render_template, jsonify, send_from_directory
import plivo
from plivo import RestClient
from plivo.xml import ResponseElement, GetDigitsElement, DialElement
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Local IVR audio folder (served via a Flask route below)
IVR_VOICE_DIR = os.path.join(os.path.dirname(__file__), "IVR_Voice")

# Basic logging setup (prints to console)
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("ivr")

# Plivo Configuration
PLIVO_AUTH_ID = os.getenv('PLIVO_AUTH_ID')
PLIVO_AUTH_TOKEN = os.getenv('PLIVO_AUTH_TOKEN')
PLIVO_SENDER_ID = os.getenv('PLIVO_SENDER_ID')
BASE_URL = os.getenv('BASE_URL')
ASSOCIATE_NUMBER = os.getenv('ASSOCIATE_NUMBER')

# Log env presence (do not print secrets)
logger.info(
    "Env loaded. PLIVO_AUTH_ID=%s, PLIVO_AUTH_TOKEN=%s, PLIVO_SENDER_ID=%s, BASE_URL=%s, ASSOCIATE_NUMBER=%s",
    "set" if PLIVO_AUTH_ID else "missing",
    "set" if PLIVO_AUTH_TOKEN else "missing",
    "set" if PLIVO_SENDER_ID else "missing",
    BASE_URL or "missing",
    "set" if ASSOCIATE_NUMBER else "missing",
)

def missing_env_vars(*names: str) -> list[str]:
    return [name for name in names if not os.getenv(name)]

def normalize_e164(phone: str) -> str:
    """
    Best-effort E.164 normalization for Plivo.
    - If already starts with '+', keep it.
    - If digits-only, prepend '+' (assumes country code is included).
    This avoids <Number> values like '9180...' which often fail vs '+9180...'.
    """
    if not phone:
        return phone
    s = phone.strip()
    if s.startswith("+"):
        return s
    digits_only = "".join(ch for ch in s if ch.isdigit())
    return f"+{digits_only}" if digits_only else s

# Initialize Plivo client (only if credentials exist)
# This allows the Flask UI (`/`) to load even before .env is configured.
client = None
if PLIVO_AUTH_ID and PLIVO_AUTH_TOKEN:
    client = RestClient(auth_id=PLIVO_AUTH_ID, auth_token=PLIVO_AUTH_TOKEN)


# ============ Frontend Routes ============
@app.route('/')
def index():
    """Render the frontend page to trigger calls"""
    logger.info("GET / - serving index.html (base_url=%s)", BASE_URL or "missing")
    return render_template('index.html', base_url=BASE_URL)


@app.route('/make-call', methods=['POST'])
def make_call():
    """
    API endpoint to initiate an outbound call from the frontend
    Expects JSON: { "phone_number": "1234567890" }
    """
    try:
        logger.info("POST /make-call - request received")
        data = request.get_json()
        logger.info("POST /make-call - payload keys=%s", list(data.keys()) if isinstance(data, dict) else type(data).__name__)
        phone_number = data.get('phone_number', '').strip()
        
        if not phone_number:
            logger.warning("POST /make-call - missing phone_number in request")
            return jsonify({'success': False, 'error': 'Phone number is required'}), 400

        required = ("PLIVO_AUTH_ID", "PLIVO_AUTH_TOKEN", "PLIVO_SENDER_ID", "BASE_URL")
        missing = missing_env_vars(*required)
        if missing:
            logger.error("POST /make-call - missing required env vars: %s", ", ".join(missing))
            return jsonify({'success': False, 'error': f"Missing value(s) in .env: {', '.join(missing)}"}), 500

        global client
        if client is None:
            logger.info("POST /make-call - initializing Plivo client")
            client = RestClient(auth_id=os.getenv("PLIVO_AUTH_ID"), auth_token=os.getenv("PLIVO_AUTH_TOKEN"))

        logger.info("POST /make-call - making call to %s (answer_url=%s/ivr/welcome)", phone_number, BASE_URL)
        
        response = client.calls.create(
            from_=PLIVO_SENDER_ID,
            to_=phone_number,
            answer_url=BASE_URL + "/ivr/welcome",
            answer_method="POST"
        )

        # Plivo SDK may return a ResponseObject (not a dict). Support both.
        request_uuid = None
        try:
            request_uuid = response["request_uuid"]
        except Exception:
            request_uuid = getattr(response, "request_uuid", None)

        logger.info("POST /make-call - call initiated request_uuid=%s", request_uuid)
        
        return jsonify({
            'success': True,
            'call_uuid': request_uuid,
            'message': f'Call initiated to {phone_number}'
        }), 200
        
    except Exception as e:
        logger.exception("POST /make-call - error making call: %s", str(e))
        return jsonify({'success': False, 'error': str(e)}), 500


# ============ IVR Webhook Routes ============

@app.route('/ivr-voice/<path:filename>', methods=['GET'])
def ivr_voice(filename: str):
    """Serve local IVR audio files (must be reachable via BASE_URL/ngrok)."""
    logger.info("GET /ivr-voice/%s - serving from IVR_Voice/", filename)
    return send_from_directory(IVR_VOICE_DIR, filename)

@app.route('/ivr/welcome', methods=['GET', 'POST'])
def welcome():
    """
    Level 1: Language Selection
    Greet user and capture language choice (1 for English, 2 for Spanish)
    """
    response = ResponseElement()
    
    logger.info("%s /ivr/welcome - presenting language selection menu", request.method)
    
    get_digits = GetDigitsElement(
        num_digits=1,
        action=BASE_URL + "/ivr/select-language",
        method="POST",
        timeout=5,
        play_beep=False,
    )
    # The prompt must be nested inside <GetDigits> so Plivo plays it while collecting input.
    get_digits.add_speak("Welcome to Plivo. For English, press 1. Para Español, presione 2.")
    response.add(get_digits)
    
    xml = response.to_string(pretty=True)
    logger.debug("%s /ivr/welcome - Plivo XML:\n%s", request.method, xml)
    return xml, 200, {'Content-Type': 'text/xml'}


@app.route('/ivr/select-language', methods=['GET', 'POST'])
def select_language():
    """
    Level 2: Menu Branching
    Process language choice and present action menu
    """
    digits = request.values.get('Digits', '')
    
    logger.info("%s /ivr/select-language - Digits=%s", request.method, digits or "missing")
    
    response = ResponseElement()
    
    if digits == '1':
        # English selected
        logger.info("POST /ivr/select-language - language=en")
        get_digits = GetDigitsElement(
            num_digits=1,
            action=BASE_URL + "/ivr/final-action?lang=en",
            method="POST",
            timeout=5,
            play_beep=True,
        )
        get_digits.add_speak("Press 1 to hear a short message. Press 2 to connect to a live associate.")
        response.add(get_digits)
    elif digits == '2':
        # Spanish selected
        logger.info("POST /ivr/select-language - language=es")
        get_digits = GetDigitsElement(
            num_digits=1,
            action=BASE_URL + "/ivr/final-action?lang=es",
            method="POST",
            timeout=5,
            play_beep=True,
        )
        get_digits.add_speak("Presione 1 para escuchar un mensaje corto. Presione 2 para hablar con un asociado.")
        response.add(get_digits)
    else:
        # Invalid input
        logger.warning("POST /ivr/select-language - invalid Digits=%s", digits or "missing")
        response.add_speak("Invalid selection. Returning to the main menu.")
        response.add_redirect(BASE_URL + "/ivr/welcome")
    
    xml = response.to_string(pretty=True)
    logger.debug("%s /ivr/select-language - Plivo XML:\n%s", request.method, xml)
    return xml, 200, {'Content-Type': 'text/xml'}


@app.route('/ivr/final-action', methods=['GET', 'POST'])
def final_action():
    """
    Level 3: Final Execution
    Perform the final requested action based on user input
    """
    digits = request.values.get('Digits', '')
    lang = request.args.get('lang', 'en')
    
    logger.info("%s /ivr/final-action - Digits=%s lang=%s", request.method, digits or "missing", lang)
    
    response = ResponseElement()
    
    if digits == '1':
        # Play audio message
        logger.info("POST /ivr/final-action - playing audio message (lang=%s)", lang)
        response.add_speak("Hi, I am Sarvesh, how can I help you today?")
        # Play local audio file from IVR_Voice/welcome.mp3
        response.add_play((BASE_URL or "").rstrip("/") + "/ivr-voice/welcome.mp3")
        response.add_speak("Thank you for listening. Goodbye!")
    elif digits == '2':
        # Connect to live associate
        logger.info("POST /ivr/final-action - dialing associate (configured=%s)", "yes" if ASSOCIATE_NUMBER else "no")
        response.add_speak("Connecting you to a live associate.")
        associate = normalize_e164(ASSOCIATE_NUMBER)
        if associate != (ASSOCIATE_NUMBER or ""):
            logger.warning("POST /ivr/final-action - normalized ASSOCIATE_NUMBER %r -> %r", ASSOCIATE_NUMBER, associate)

        # Use action= to capture dial completion and provide fallback behavior
        dial = DialElement(
            timeout=30,
            caller_id=normalize_e164(PLIVO_SENDER_ID),
            action=(BASE_URL or "").rstrip("/") + "/ivr/dial-result",
            method="POST",
        )
        dial.add_number(associate)
        response.add(dial)
    else:
        # Invalid input - repeat the menu once more
        logger.warning("POST /ivr/final-action - invalid Digits=%s; repeating menu", digits or "missing")
        
        if lang == 'en':
            response.add_speak("Invalid selection. Please try again.")
            get_digits = GetDigitsElement(
                num_digits=1,
                action=BASE_URL + "/ivr/final-action?lang=en",
                method="POST",
                timeout=5,
                play_beep=True,
            )
            get_digits.add_speak("Press 1 to hear a short message. Press 2 to connect to a live associate.")
            response.add(get_digits)
        else:
            response.add_speak("Selección inválida. Por favor, intente de nuevo.")
            get_digits = GetDigitsElement(
                num_digits=1,
                action=BASE_URL + "/ivr/final-action-hangup?lang=es",
                method="POST",
                timeout=5,
                play_beep=True,
            )
            get_digits.add_speak("Presione 1 para escuchar un mensaje corto. Presione 2 para hablar con un asociado.")
            response.add(get_digits)
    
    xml = response.to_string(pretty=True)
    logger.debug("%s /ivr/final-action - Plivo XML:\n%s", request.method, xml)
    return xml, 200, {'Content-Type': 'text/xml'}


@app.route('/ivr/dial-result', methods=['GET', 'POST'])
def dial_result():
    """
    Handle the result of the Dial action.
    Provides graceful fallback if associate is busy/unreachable.
    """
    dial_status = request.values.get('DialStatus', 'unknown')
    lang = request.args.get('lang', 'en')
    
    logger.info("%s /ivr/dial-result - DialStatus=%s lang=%s", request.method, dial_status, lang)
    
    response = ResponseElement()
    
    if dial_status == 'completed':
        # Call was successfully connected and completed
        logger.info("POST /ivr/dial-result - dial completed successfully")
        if lang == 'en':
            response.add_speak("Thank you for calling. Goodbye!")
        else:
            response.add_speak("Gracias por llamar. ¡Adiós!")
    else:
        # Dial failed (busy, no-answer, failed, etc.)
        logger.warning("POST /ivr/dial-result - dial failed with status: %s", dial_status)
        if lang == 'en':
            response.add_speak("Sorry, the associate is unavailable. Please try again later. Goodbye!")
        else:
            response.add_speak("Lo sentimos, el asociado no está disponible. Por favor, intente más tarde. ¡Adiós!")
    
    xml = response.to_string(pretty=True)
    logger.debug("%s /ivr/dial-result - Plivo XML:\n%s", request.method, xml)
    return xml, 200, {'Content-Type': 'text/xml'}


@app.route('/ivr/final-action-hangup', methods=['GET', 'POST'])
def final_action_hangup():
    """
    Final action handler - if invalid input again, hang up
    """
    digits = request.values.get('Digits', '')
    lang = request.args.get('lang', 'en')
    
    logger.info("%s /ivr/final-action-hangup - Digits=%s lang=%s", request.method, digits or "missing", lang)
    
    response = ResponseElement()
    
    if digits == '1':
        logger.info("POST /ivr/final-action-hangup - playing audio message")
        response.add_speak("Playing your message.")
        response.add_play((BASE_URL or "").rstrip("/") + "/ivr-voice/welcome.mp3")
        response.add_speak("Thank you for listening. Goodbye!")
    elif digits == '2':
        logger.info("POST /ivr/final-action-hangup - dialing associate (configured=%s)", "yes" if ASSOCIATE_NUMBER else "no")
        response.add_speak("Connecting you to a live associate.")
        associate = normalize_e164(ASSOCIATE_NUMBER)
        dial = DialElement(
            timeout=30,
            caller_id=normalize_e164(PLIVO_SENDER_ID),
            callback_url=(BASE_URL or "").rstrip("/") + "/ivr/dial-status",
            callback_method="POST",
        )
        dial.add_number(associate)
        response.add(dial)
    else:
        # Invalid input - hang up
        logger.warning("POST /ivr/final-action-hangup - invalid Digits=%s; hanging up", digits or "missing")
        if lang == 'en':
            response.add_speak("Invalid input. Ending call. Goodbye!")
        else:
            response.add_speak("Entrada inválida. Terminando llamada. ¡Adiós!")
    
    xml = response.to_string(pretty=True)
    logger.debug("%s /ivr/final-action-hangup - Plivo XML:\n%s", request.method, xml)
    return xml, 200, {'Content-Type': 'text/xml'}


@app.route('/ivr/dial-status', methods=['GET', 'POST'])
def dial_status():
    """
    Dial callback URL (does NOT control call flow).
    Useful for debugging why the B-leg ends quickly (busy/rejected/failed/no-answer).
    """
    # Log all fields Plivo posts back
    payload = dict(request.values)
    logger.info("%s /ivr/dial-status - payload=%s", request.method, payload)
    # Callback endpoints should be non-intrusive: just acknowledge.
    return "", 204


# ============ Health Check ============
@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return {'status': 'healthy'}, 200


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
