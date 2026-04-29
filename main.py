import os
import json
import asyncio
import ssl
import websockets
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

from tools import TOOLS, add_numbers, multiply_numbers, log_result, get_previous_results
from state import topic_stack

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

app = FastAPI()

# Mount static files
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def get():
    with open("static/index.html") as f:
        return HTMLResponse(content=f.read())

def get_system_instructions():
    stack_info = topic_stack.get_summary()
    current = topic_stack.current()
    
    context = f"\n\nCURRENT TOPIC STACK: {stack_info}\n"
    if current:
        context += f"ACTIVE FRAME: {current.operation} (a={current.a}, b={current.b})\n"
    
    return (
        "You are a Smart Realtime Calculator Assistant with a Topic Stack. "
        "Your goal is to help users add or multiply two numbers. "
        "1. Respond in the user's language. "
        "2. CRITICAL: As soon as a user mentions a task (e.g., 'Add 12'), you MUST IMMEDIATELY call the corresponding tool (e.g., add_numbers(a=12)) BEFORE you reply to the user. This updates the Topic Stack. "
        "3. Use the 'CURRENT TOPIC STACK' info below to understand your context. "
        "4. If a task is finished (log_result called), look at the stack to see if you should return to a pending task. "
        "5. Always be proactive about completing the stack."
        + context
    )

async def openai_relay(client_ws: WebSocket):
    url = "wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview"
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "OpenAI-Beta": "realtime=v1"
    }

    try:
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE

        async with websockets.connect(url, additional_headers=headers, ssl=ssl_context) as openai_ws:
            print("Connected to OpenAI Realtime API")

            # 1. Initialize Session
            session_update = {
                "type": "session.update",
                "session": {
                    "modalities": ["text", "audio"],
                    "instructions": get_system_instructions(),
                    "tools": TOOLS,
                    "tool_choice": "auto",
                }
            }
            await openai_ws.send(json.dumps(session_update))

            async def handle_client_to_openai():
                try:
                    async for message in client_ws.iter_text():
                        # Relay message from client to OpenAI
                        # Client sends events like 'input_audio_buffer.append'
                        await openai_ws.send(message)
                except Exception as e:
                    print(f"Client to OpenAI error: {e}")

            async def handle_openai_to_client():
                try:
                    async for message in openai_ws:
                        event = json.loads(message)
                        event_type = event.get("type")

                        # Handle Tool Calls
                        if event_type == "response.function_call_arguments.done":
                            name = event.get("name")
                            call_id = event.get("call_id")
                            args = json.loads(event.get("arguments"))

                            print(f"Tool call: {name}({args})")
                            
                            result = None
                            if name == "add_numbers":
                                a, b = args.get("a"), args.get("b")
                                topic_stack.push("ADD", a=a, b=b)
                                if a is not None and b is not None:
                                    result = add_numbers(a, b)
                                else:
                                    result = {"status": "pending", "message": "Missing information to complete addition."}
                            elif name == "multiply_numbers":
                                a, b = args.get("a"), args.get("b")
                                topic_stack.push("MULTIPLY", a=a, b=b)
                                if a is not None and b is not None:
                                    result = multiply_numbers(a, b)
                                else:
                                    result = {"status": "pending", "message": "Missing information to complete multiplication."}
                            elif name == "get_previous_results":
                                limit = args.get("limit", 3)
                                result = get_previous_results(limit)
                            elif name == "log_result":
                                res_val = args.get("result")
                                result = log_result(res_val)
                                topic_stack.pop() # Task completed!

                            # Send tool output back to OpenAI
                            tool_output = {
                                "type": "conversation.item.create",
                                "item": {
                                    "type": "function_call_output",
                                    "call_id": call_id,
                                    "output": json.dumps(result)
                                }
                            }
                            await openai_ws.send(json.dumps(tool_output))

                            # SYNC STATE WITH FRONTEND
                            current_task = topic_stack.current()
                            await client_ws.send_text(json.dumps({
                                "type": "state_update",
                                "state": current_task.to_dict() if current_task else {"operation": "IDLE", "a": "-", "b": "-"}
                            }))
                            
                            # UPDATE SYSTEM PROMPT WITH NEW STACK STATE
                            new_instructions = {
                                "type": "session.update",
                                "session": {
                                    "instructions": get_system_instructions()
                                }
                            }
                            await openai_ws.send(json.dumps(new_instructions))

                            # Ask OpenAI to continue the response
                            await openai_ws.send(json.dumps({"type": "response.create"}))

                        # Relay everything else to client
                        await client_ws.send_text(message)
                        
                except Exception as e:
                    print(f"OpenAI to Client error: {e}")

            # Run both handlers concurrently
            await asyncio.gather(handle_client_to_openai(), handle_openai_to_client())

    except Exception as e:
        print(f"Relay error: {e}")
        await client_ws.send_text(json.dumps({"type": "error", "message": str(e)}))

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    await openai_relay(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
