from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
import asyncio
import os
from bot.logging_config import get_logger

router = APIRouter()
logger = get_logger("api.stream")

async def log_generator(request: Request):
    log_path = os.getenv("LOG_PATH", "logs/trading_bot.log")
    
    if not os.path.exists(log_path):
        yield f"data: Log file not found at {log_path}\\n\\n"
        return
        
    try:
        with open(log_path, "r") as f:
            lines = f.readlines()
            for line in lines[-200:]:
                yield f"data: {line.strip()}\\n\\n"
                
            f.seek(0, 2)
            
            while True:
                if await request.is_disconnected():
                    break
                    
                line = f.readline()
                if not line:
                    await asyncio.sleep(0.5)
                    continue
                    
                yield f"data: {line.strip()}\\n\\n"
    except Exception as e:
        logger.error(f"Stream error: {e}")
        yield f"data: Error streaming logs: {e}\\n\\n"
    finally:
        logger.info("Client disconnected from log stream")

@router.get("/logs")
async def stream_logs(request: Request):
    return StreamingResponse(log_generator(request), media_type="text/event-stream")
