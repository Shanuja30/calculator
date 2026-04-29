# Smart Realtime Calculator Assistant (PoC)

This project is a Proof-of-Concept (PoC) built for the **Seraniai** project to demonstrate advanced conversational AI patterns using the **OpenAI Realtime API**.

## 🚀 Overview
The assistant demonstrates a "Frame-Based" dialogue system capable of handling nested tasks, interruptions, and sequential tool execution in real-time via voice and text.

## ✨ Key Features
- **Realtime Interaction**: Near-zero latency streaming of audio and text using WebSockets.
- **Topic Stack (Frame Management)**: Handles multiple pending tasks. If interrupted, the assistant remembers the previous task and proactively returns to it.
- **Sequential Tool Chaining**: Automatically triggers secondary actions (like logging to a database) after primary tasks are completed.
- **Intent Classification**: Native intent detection via tool schemas—no separate classifier needed.
- **Multilingual Support**: Automatically detects and responds in the user's spoken language.
- **Hybrid Modality**: Unified session that handles both voice and text chat seamlessly.

## 🛠️ Tech Stack
- **Backend**: Python 3.13, FastAPI, WebSockets, Uvicorn.
- **Frontend**: Vanilla JavaScript, HTML5 Web Audio API (PCM16 24kHz).
- **AI Engine**: OpenAI Realtime API (`gpt-4o-realtime-preview`).

## 📋 Installation & Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment**:
   Create a `.env` file in the root directory and add your OpenAI API Key:
   ```env
   OPENAI_API_KEY=your_api_key_here
   ```

3. **Run the Server**:
   ```bash
   python main.py
   ```

4. **Access the App**:
   Open your browser to `http://localhost:8000`.

## 🧠 Architecture
- **WebSocket Relay**: A secure backend intermediary that manages the connection to OpenAI, protects API keys, and executes local tools.
- **Dynamic System Prompt**: The backend dynamically updates the AI's instructions at every turn to include the current state of the **Topic Stack**.
- **Partial Tool Calling**: Tools are designed with optional parameters, allowing the AI to "initialize" a task frame on the backend as soon as partial information is received.

## 📂 Project Structure
- `main.py`: The core WebSocket relay and session controller.
- `state.py`: Implementation of the `TopicStack` and `TaskFrame` logic.
- `tools.py`: Definitions of Python functions and their corresponding OpenAI JSON schemas.
- `static/`: Frontend assets (HTML/JS/CSS).

---
*Built as part of the Seraniai Project development.*
