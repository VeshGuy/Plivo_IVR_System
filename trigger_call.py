import os
from plivo import RestClient
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
PLIVO_AUTH_ID = os.getenv('PLIVO_AUTH_ID')
PLIVO_AUTH_TOKEN = os.getenv('PLIVO_AUTH_TOKEN')
PLIVO_SENDER_ID = os.getenv('PLIVO_SENDER_ID')
TARGET_PHONE_NUMBER = os.getenv('TARGET_PHONE_NUMBER')
BASE_URL = os.getenv('BASE_URL')

# Initialize Plivo client
client = RestClient(auth_id=PLIVO_AUTH_ID, auth_token=PLIVO_AUTH_TOKEN)


def make_outbound_call(to_number=None):
    """
    Initiate an outbound call using Plivo API
    
    Args:
        to_number (str): Phone number to call. If None, uses TARGET_PHONE_NUMBER from .env
    """
    
    if not to_number:
        to_number = TARGET_PHONE_NUMBER
    
    if not all([PLIVO_AUTH_ID, PLIVO_AUTH_TOKEN, PLIVO_SENDER_ID, to_number, BASE_URL]):
        print("❌ Error: Missing required environment variables in .env file")
        print("Please ensure all required variables are set:")
        print("  - PLIVO_AUTH_ID")
        print("  - PLIVO_AUTH_TOKEN")
        print("  - PLIVO_SENDER_ID")
        print("  - TARGET_PHONE_NUMBER (or provide 'to_number' parameter)")
        print("  - BASE_URL")
        return
    
    try:
        print(f"📞 Initiating outbound call to {to_number}...")
        
        response = client.calls.create(
            from_=PLIVO_SENDER_ID,
            to_=to_number,
            answer_url=BASE_URL + "/ivr/welcome",
            answer_method="POST"
        )
        
        print(f"✅ Call initiated successfully!")
        print(f"   Call UUID: {response['request_uuid']}")
        print(f"   From: {PLIVO_SENDER_ID}")
        print(f"   To: {to_number}")
        
    except Exception as e:
        print(f"❌ Error initiating call: {str(e)}")


if __name__ == '__main__':
    make_outbound_call()
