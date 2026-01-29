# InspireWorks IVR Demo System

A multi-level Interactive Voice Response (IVR) system built with Python/Flask and the Plivo Voice API. This project demonstrates outbound calling, DTMF input handling, and branching logic for a customer interaction system.

## 🎯 Features

- **Outbound Call Initiation**: Trigger calls to any phone number
- **Multi-Level IVR Menu**:
  - **Level 1**: Language selection (English/Spanish)
  - **Level 2**: Action selection (Play message/Connect to associate)
  - **Level 3**: Execute action or hang up gracefully
- **Simple Web Frontend**: Intuitive UI to trigger calls without CLI
- **Error Handling**: Invalid inputs repeat menu once before disconnecting
- **Logging**: Console output for debugging call flow

## 📋 Prerequisites

- Python 3.7+
- Plivo account with active credentials
- Ngrok (for exposing localhost to Plivo webhooks)
- A phone number (for testing)

## 🚀 Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/inspireworks-ivr-python.git
cd inspireworks-ivr-python
```

### 2. Create Virtual Environment

```bash
# On Windows
python -m venv venv
venv\Scripts\activate

# On macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your Plivo credentials:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
PLIVO_AUTH_ID=your_auth_id_here
PLIVO_AUTH_TOKEN=your_auth_token_here
PLIVO_SENDER_ID=your_plivo_phone_number
TARGET_PHONE_NUMBER=your_test_phone_number
ASSOCIATE_NUMBER=associate_phone_number
BASE_URL=https://your-ngrok-url.ngrok-free.app
FLASK_ENV=development
FLASK_DEBUG=True
```

### 5. Set Up Ngrok

Ngrok creates a public URL for your local Flask server so Plivo can reach your webhooks.

```bash
# Download and run ngrok (download from https://ngrok.com)
ngrok http 5000
```

This will output something like:
```
Forwarding https://abc123.ngrok-free.app -> http://localhost:5000
```

Copy the HTTPS URL and add it to your `.env`:
```env
BASE_URL=https://abc123.ngrok-free.app
```

### 6. Run the Flask Server

```bash
python app.py
```

The server will start on `http://localhost:5000`

Access the web interface at: **http://localhost:5000**

## 📱 How to Use

### Option 1: Web Frontend (Recommended)

1. Open http://localhost:5000 in your browser
2. Enter a phone number
3. Click "Make Call"
4. Answer the call and follow the IVR prompts

### Option 2: Command Line Script

```bash
python trigger_call.py
```

This will call the `TARGET_PHONE_NUMBER` from your `.env` file.

## 📞 IVR Menu Flow

```
┌─ Level 1: Language Selection
│  Press 1 → English
│  Press 2 → Spanish
│
├─ Level 2: Action Selection
│  Press 1 → Play Audio Message
│  Press 2 → Connect to Associate
│
└─ Level 3: Final Action
   Press 1 → Play message (using Plivo default audio)
   Press 2 → Dial associate number
   Invalid → Repeat menu once, then hangup
```

## 📁 Project Structure

```
inspireworks-ivr-python/
├── .env.example              # Environment variables template
├── .gitignore                # Git ignore rules
├── requirements.txt          # Python dependencies
├── README.md                 # This file
├── app.py                    # Flask server with IVR logic
├── trigger_call.py           # Script to initiate calls
└── templates/
    └── index.html            # Web frontend
```

## 🔑 Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `PLIVO_AUTH_ID` | Your Plivo Auth ID | `abc123def456` |
| `PLIVO_AUTH_TOKEN` | Your Plivo Auth Token | `token_xyz` |
| `PLIVO_SENDER_ID` | Your Plivo phone number | `+14155552671` |
| `TARGET_PHONE_NUMBER` | Test phone number | `+1234567890` |
| `ASSOCIATE_NUMBER` | Associate/operator number | `+1987654321` |
| `BASE_URL` | Ngrok tunnel URL | `https://abc123.ngrok-free.app` |

## 🧪 Testing Checklist

- [ ] Web frontend loads without errors
- [ ] Call is initiated when clicking "Make Call"
- [ ] Language selection works (Press 1 for English)
- [ ] Action selection works (Press 1 for message, 2 for associate)
- [ ] Audio message plays successfully
- [ ] Associate connection works
- [ ] Invalid inputs repeat menu once and hang up
- [ ] Console logs show proper flow

## 🔧 API Endpoints

### Webhook Routes (Plivo)
- `POST /ivr/welcome` - Initial greeting and language selection
- `POST /ivr/select-language` - Process language choice
- `POST /ivr/final-action` - Execute final action (play/dial)
- `POST /ivr/final-action-hangup` - Final action with hangup on invalid

### Web Routes
- `GET /` - Frontend UI
- `POST /make-call` - API to trigger calls from frontend
- `GET /health` - Health check

## 📝 Logging

The application prints detailed logs to the console:

```
User answered the call - presenting Language Selection menu
User selected digit: 1
User selected: English
Final action - User selected: 1, Language: en
Playing audio message for en
```

## 🐛 Troubleshooting

### Call not connecting
- Ensure Ngrok is running and `BASE_URL` matches the ngrok URL
- Check Plivo credentials in `.env`
- Verify firewall isn't blocking port 5000

### No audio playing
- Ensure the audio file URL is accessible
- Check that `add_play()` method receives a valid URL

### Webhook not reaching Flask
- Verify `BASE_URL` is correct and matches Ngrok URL
- Check Flask is running on port 5000
- Look for error messages in Flask console

### Phone number issues
- Ensure numbers include country code (e.g., +1 for USA)
- Format should be: `+1234567890`

## 📚 Dependencies

- **Flask** - Web framework
- **Plivo** - Voice API SDK
- **python-dotenv** - Environment variable management
- **requests** - HTTP library

## 🤝 Contributing

Feel free to fork, modify, and improve this demo!

## 📄 License

This project is provided as-is for demonstration purposes.

## 🎓 Learning Resources

- [Plivo Voice API Docs](https://www.plivo.com/docs/voice/api/overview/)
- [Plivo XML Documentation](https://www.plivo.com/docs/voice/xml/overview/)
- [Flask Documentation](https://flask.palletsprojects.com/)

## 📧 Support

For issues with Plivo API, visit [Plivo Support](https://support.plivo.com)

For Flask issues, check [Flask Documentation](https://flask.palletsprojects.com/)

---

**Built with ❤️ for the InspireWorks Technical Assignment**
