import json

from state import topic_stack

def get_previous_results(limit=3):
    """Simulates retrieving historical data from a database."""
    # This represents data retrieved from your DB or ChromaDB in Seraniai
    return [
        {"id": "calc_001", "operation": "ADD", "result": 15, "date": "2024-04-28"},
        {"id": "calc_002", "operation": "MULTIPLY", "result": 50, "date": "2024-04-29"}
    ]

def add_numbers(a, b):
    """Adds two numbers and returns the result."""
    return a + b

def multiply_numbers(a, b):
    """Multiplies two numbers and returns the result."""
    return a * b

def log_result(result):
    """Simulates logging the result to a persistent store."""
    print(f"[LOG] Result logged: {result}")
    return {"status": "success", "logged_value": result}

# Tool schemas for OpenAI Realtime API
TOOLS = [
    {
        "type": "function",
        "name": "add_numbers",
        "description": "Initialize or complete an addition task. You MUST call this IMMEDIATELY as soon as you have any numbers (e.g., 'Add 12'), to initialize the frame on the Topic Stack.",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {"type": "number", "description": "The first number"},
                "b": {"type": "number", "description": "The second number"}
            }
        }
    },
    {
        "type": "function",
        "name": "log_result",
        "description": "Logs the result of a calculation. Call this immediately after a calculation tool returns a result.",
        "parameters": {
            "type": "object",
            "properties": {
                "result": {"type": "number", "description": "The result to log"}
            },
            "required": ["result"]
        }
    },
    {
        "type": "function",
        "name": "multiply_numbers",
        "description": "Initialize or complete a multiplication task. You MUST call this IMMEDIATELY as soon as you have any numbers (e.g., 'Multiply 5'), to initialize the frame on the Topic Stack.",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {"type": "number", "description": "The first number"},
                "b": {"type": "number", "description": "The second number"}
            }
        }
    },
    {
        "type": "function",
        "name": "get_previous_results",
        "description": "Retrieves the history of past calculations. Use this when the user asks for history, old tasks, or past results.",
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Number of results to retrieve"}
            }
        }
    }
]
