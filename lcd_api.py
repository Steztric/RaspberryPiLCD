#!/usr/bin/env python3
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response
from pydantic import BaseModel
import time
import logging
from lcd1602 import LCD
import asyncio
from typing import Optional, Dict
from datetime import datetime
import json
from contextlib import asynccontextmanager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for FastAPI application."""
    # Initialize the LCD display and message queue
    global queue_processor_task
    queue_processor_task = asyncio.create_task(process_message_queue())
    
    yield  # yields control back to FastAPI
    
    # Cleanup
    if queue_processor_task:
        queue_processor_task.cancel()
        try:
            await queue_processor_task
        except asyncio.CancelledError:
            pass

class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.url.path == "/display" and request.method == "POST":
            try:
                # Create a copy of the request body
                body_bytes = await request.body()
                # Recreate the request with the same body
                request = Request(request.scope, request.receive)
                
                # Parse the body
                body = json.loads(body_bytes)
                
                # Get queue information
                queue_size = message_queue.qsize()
                active_messages = sum(1 for status in message_status.values() 
                                   if status["status"] in ["queued", "displaying"])
                
                # Create detailed log message
                log_data = {
                    "msg_type": "display_request",
                    "message": {
                        "line1": body.get("line1", ""),
                        "line2": body.get("line2", ""),
                        "duration": body.get("duration", 5.0)
                    },
                    "queue_stats": {
                        "queue_size": queue_size,
                        "active_msgs": active_messages,
                        "total_processed": current_message_id
                    }
                }
                
                logger.info(json.dumps(log_data, separators=(',', ':')))
            
            except Exception as e:
                logger.error(f"Error in logging middleware: {str(e)}")
        
        response = await call_next(request)
        return response

app = FastAPI(title="LCD Display API", lifespan=lifespan)
app.add_middleware(LoggingMiddleware)

# Initialize global variables
lcd = LCD()
message_queue = asyncio.Queue()
current_message_id = 0
message_status: Dict[int, dict] = {}
queue_processor_task = None

class DisplayMessage(BaseModel):
    line1: str
    line2: Optional[str] = ""
    duration: float = 5.0  # Display duration in seconds

async def process_message_queue():
    """Background task to process the message queue."""
    while True:
        message_id, message = await message_queue.get()
        try:
            # Update message status
            message_status[message_id]["status"] = "displaying"
            message_status[message_id]["displayed_at"] = datetime.now().isoformat()
            
            # Clear display before showing new message
            lcd.clear()
            
            # Get scroll lengths
            scroll_len1 = lcd.get_scroll_length(message.line1)
            scroll_len2 = lcd.get_scroll_length(message.line2) if message.line2 else 0
            
            # Calculate how many scroll cycles we can do in the duration
            if message.duration > 0:
                start_time = time.time()
                position1 = position2 = 0
                
                while (time.time() - start_time) < message.duration:
                    # Display both lines at current positions
                    lcd.display_scroll_position(message.line1, 1, position1)
                    if message.line2:
                        lcd.display_scroll_position(message.line2, 2, position2)
                    
                    # Update scroll positions if needed
                    if scroll_len1 > 0:
                        position1 = (position1 + 1) % scroll_len1
                    if scroll_len2 > 0:
                        position2 = (position2 + 1) % scroll_len2
                    
                    # Only sleep if we're actually scrolling
                    if scroll_len1 > 0 or scroll_len2 > 0:
                        await asyncio.sleep(0.5)  # Scroll delay
                    else:
                        await asyncio.sleep(message.duration)
                        break
                
                lcd.clear()
            
            # Update status
            message_status[message_id]["status"] = "completed"
            message_status[message_id]["completed_at"] = datetime.now().isoformat()
            
        except Exception as e:
            message_status[message_id]["status"] = "error"
            message_status[message_id]["error"] = str(e)
        finally:
            message_queue.task_done()

@app.post("/display")
async def display_message(message: DisplayMessage):
    """
    Queue a message to be displayed on the LCD screen.
    Returns immediately with a message ID that can be used to check status.
    
    Parameters:
    - line1: Text for the first line (required)
    - line2: Text for the second line (optional)
    - duration: How long to show the message in seconds (default: 5.0)
    """
    global current_message_id
    
    try:
        # Generate a unique message ID
        current_message_id += 1
        message_id = current_message_id
        
        # Create status entry
        message_status[message_id] = {
            "status": "queued",
            "queued_at": datetime.now().isoformat(),
            "message": {
                "line1": message.line1,
                "line2": message.line2,
                "duration": message.duration
            }
        }
        
        # Add to queue
        await message_queue.put((message_id, message))
        
        position_in_queue = message_queue.qsize()
        
        return {
            "status": "queued",
            "message_id": message_id,
            "position_in_queue": position_in_queue,
            "queued_at": message_status[message_id]["queued_at"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/clear")
def clear_display():
    """Clear the LCD display."""
    try:
        lcd.clear()
        return {"status": "success", "message": "Display cleared"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
