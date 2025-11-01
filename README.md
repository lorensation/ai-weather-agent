# ReAct Weather Agent - Python Implementation

A ReAct (Reasoning + Acting) AI agent built with Python, FastAPI, and OpenAI that answers questions requiring knowledge about your current location and weather. Features a modern chat interface with full conversation history.

## Features

- 🤖 **ReAct Agent Loop**: Implements the Thought → Action → Observation cycle
- � **Chat Interface**: Modern chatbot UI with persistent conversation history
- �📍 **Location Detection**: Uses browser geolocation API to determine user location
- 🌤️ **Weather Information**: Fetches real-time weather data using Open-Meteo API (free, no API key required)
- 🎯 **Context-Aware Responses**: Provides highly specific answers based on location and weather
- ✨ **Smooth Animations**: Polished user experience with message animations and thinking indicators

## Project Structure

```
ai-weather-agent/
├── backend/
│   ├── __init__.py
│   ├── main.py           # FastAPI server and endpoints
│   ├── react_agent.py    # ReAct loop implementation
│   └── prompts.py        # System prompt for the agent
├── web/
│   ├── index.html        # Chat interface UI
│   └── styles.css        # Modern chatbot styling
├── .env.example          # Environment variables template
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## Prerequisites

- Python 3.10 or higher
- OpenAI API key
- Modern web browser with geolocation support

## Installation

1. **Clone or navigate to the project directory**

2. **Create and activate a virtual environment**

```bash
# Windows CMD
python -m venv .venv
.venv\Scripts\activate.bat
```

3. **Install dependencies**

```bash
pip install -r requirements.txt
```

4. **Set up environment variables**

```bash
# Copy the example file
copy .env.example .env

# Edit .env and add your OpenAI API key
# OPENAI_API_KEY=sk-your-actual-key-here
```

## Usage

### 1. Start the FastAPI Backend

```bash
uvicorn backend.main:app --reload --port 8000
```

You should see output like:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### 2. Serve the Frontend

Open a new terminal and run:

```bash
# Windows PowerShell
python -m http.server 5500 -d web

# Or simply open web/index.html in your browser
```

### 3. Use the Application

1. Open your browser to `http://localhost:5500`
2. You'll see a modern chat interface with a welcome message
3. (Optional) Click "📍 Location" in the header to share your location for more personalized responses
4. Type your question in the chat input at the bottom and press Enter or click the send button
5. Watch the conversation history build up as you interact with the agent

**Example questions:**
- "What should I do this afternoon?"
- "What activities would you recommend based on the weather?"
- "Should I bring an umbrella today?"
- "Is it a good day for outdoor activities?"

## How It Works

### The ReAct Loop

The agent follows this cycle:

1. **Thought**: Analyzes the question and determines what information is needed
2. **Action**: Calls one of the available tools:
   - `getLocation`: Returns the user's location (city, region, country, coordinates)
   - `getCurrentWeather`: Returns current weather for a location
3. **PAUSE**: Waits for the observation result
4. **Observation**: Receives the result from the action
5. **Repeat** until enough information is gathered
6. **Answer**: Provides a final, specific answer based on observations

### Example Flow

```
User: "What should I do this afternoon?"

Thought: I need the user's location to give specific activity ideas.
Action: getLocation: null
PAUSE

Observation: {"city": "New York City", "region": "NY", "lat": 40.7128, "lon": -74.0060}

Thought: Now I should check the weather to recommend appropriate activities.
Action: getCurrentWeather: New York City
PAUSE

Observation: {"place": {...}, "current": {"temperature_2m": 72, "weather_code": 0}}

Answer: Based on the sunny 72°F weather in New York City, here are some great afternoon activities:
1. Take a stroll through Central Park
2. Visit the High Line
3. Explore outdoor markets in Chelsea
...
```

## API Endpoints

### `POST /set-location`
Sets the user's location from browser geolocation.

**Request Body:**
```json
{
  "lat": 40.7128,
  "lon": -74.0060
}
```

### `POST /ask`
Sends a question to the ReAct agent.

**Request Body:**
```json
{
  "question": "What should I do this afternoon?"
}
```

**Response:**
```json
{
  "answer": "Based on the sunny weather...",
  "trace": [...]
}
```

## Configuration

Edit `.env` to customize:

- `OPENAI_API_KEY`: Your OpenAI API key (required)
- `OPENAI_MODEL`: Model to use (default: `gpt-4o-mini`)
- `PORT`: Backend server port (default: `8000`)

## Technologies Used

- **Backend**: FastAPI, OpenAI API, Requests
- **Frontend**: Vanilla HTML/CSS/JavaScript with modern chat UI
- **Weather API**: Open-Meteo (free, no API key needed)
- **Geocoding**: Open-Meteo Geocoding API

## UI Features

The chat interface includes:

- 💬 **Persistent Chat History**: All questions and answers are preserved in the conversation
- 👤 **Distinct Message Bubbles**: User messages appear on the right (purple), agent responses on the left (blue)
- ⏳ **Thinking Indicator**: Animated dots show when the agent is processing your request
- 🎨 **Smooth Animations**: Messages slide in with fade effects for a polished experience
- 📱 **Responsive Design**: Works seamlessly on desktop and mobile devices
- 🎯 **Avatar Icons**: Visual distinction between user and agent messages
- 📍 **Integrated Location**: Location sharing button in the header with status indicator

## Troubleshooting

### Model produces Answer too early
- The system prompt can be adjusted to emphasize using tools first

### Location not detected
- Ensure you've clicked the "📍 Location" button in the header and granted permission
- Check for location status indicator (✓ = success, ❌ = error, ⏳ = loading)
- Check browser console for errors

### Weather data not found
- Verify the coordinates were set correctly via `/set-location`
- Check network connectivity to Open-Meteo API

### CORS errors
- Ensure the backend is running on the correct port
- Check that the `API` constant in `index.html` matches your backend URL

### Chat history not appearing
- Ensure JavaScript is enabled in your browser
- Check browser console for any errors
- Refresh the page to reset the chat interface

## Extending the Agent

You can add more tools to the agent by:

1. Creating a new function in `react_agent.py`
2. Adding it to the action parser in `run_react_loop()`
3. Documenting it in the system prompt in `prompts.py`

Example ideas:
- `searchPlaces`: Find nearby restaurants, parks, etc.
- `getEvents`: Find local events happening today
- `getTrafficInfo`: Check current traffic conditions

## License

See LICENSE file for details.

## Credits

Based on the ReAct (Reasoning and Acting) paradigm for AI agents. Inspired by the JavaScript implementation and adapted for Python with FastAPI.
