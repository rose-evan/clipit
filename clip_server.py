"""Simple FastAPI server that displays clips in a gallery."""
from pathlib import Path
from datetime import datetime
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, Response
from fastapi.middleware.cors import CORSMiddleware
import mimetypes

BASE_DIR = Path(__file__).resolve().parent
CLIPS_DIR = BASE_DIR / "clips"

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def format_size(bytes):
    mb = bytes / (1024 * 1024)
    return f"{mb:.1f} MB"

def format_date(timestamp):
    return datetime.fromtimestamp(timestamp).strftime("%b %d, %Y %I:%M %p")

@app.get("/", response_class=HTMLResponse)
async def gallery():
    if not CLIPS_DIR.exists():
        return HTMLResponse("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>ClipIt Gallery</title>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
        </head>
        <body style="background: #000; color: #fff; font-family: system-ui; padding: 40px; text-align: center;">
            <h1>No clips folder found</h1>
        </body>
        </html>
        """)
    
    clips = sorted(
        [f for f in CLIPS_DIR.iterdir() if f.is_file() and f.suffix.lower() in {".mp4", ".mov", ".mkv"}],
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )
    
    if not clips:
        return HTMLResponse("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>ClipIt Gallery</title>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
        </head>
        <body style="background: #000; color: #fff; font-family: system-ui; padding: 40px; text-align: center;">
            <h1>ClipIt Gallery</h1>
            <p style="color: #888;">No clips found. Add videos to the clips/ folder.</p>
        </body>
        </html>
        """)
    
    video_cards = []
    for clip in clips:
        stat = clip.stat()
        size = format_size(stat.st_size)
        date = format_date(stat.st_mtime)
        video_cards.append(f"""
            <div class="video-card">
                <div class="video-wrapper">
                    <video controls preload="metadata" playsinline>
                        <source src="/video/{clip.name}" type="video/mp4">
                        Your browser does not support the video tag.
                    </video>
                </div>
                <div class="video-info">
                    <h3>{clip.name}</h3>
                    <p class="meta">{date} • {size}</p>
                </div>
            </div>
        """)
    
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>ClipIt Gallery</title>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            body {{
                background: linear-gradient(135deg, #0a0a0a 0%, #1a1a2e 100%);
                color: #fff;
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                padding: 40px 20px;
                min-height: 100vh;
            }}
            .container {{
                max-width: 1200px;
                margin: 0 auto;
            }}
            header {{
                text-align: center;
                margin-bottom: 50px;
            }}
            h1 {{
                font-size: 3rem;
                font-weight: 700;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                background-clip: text;
                margin-bottom: 10px;
            }}
            .subtitle {{
                color: #888;
                font-size: 1.1rem;
            }}
            .gallery {{
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(400px, 1fr));
                gap: 30px;
                margin-top: 40px;
            }}
            .video-card {{
                background: rgba(255, 255, 255, 0.05);
                border-radius: 16px;
                overflow: hidden;
                border: 1px solid rgba(255, 255, 255, 0.1);
                transition: transform 0.3s ease, box-shadow 0.3s ease;
                backdrop-filter: blur(10px);
            }}
            .video-card:hover {{
                transform: translateY(-5px);
                box-shadow: 0 20px 40px rgba(0, 0, 0, 0.5);
            }}
            .video-wrapper {{
                position: relative;
                width: 100%;
                background: #000;
                aspect-ratio: 16 / 9;
            }}
            .video-wrapper video {{
                width: 100%;
                height: 100%;
                display: block;
                object-fit: contain;
            }}
            .video-info {{
                padding: 20px;
            }}
            .video-info h3 {{
                font-size: 1.1rem;
                margin-bottom: 8px;
                color: #fff;
                word-break: break-all;
            }}
            .video-info .meta {{
                color: #888;
                font-size: 0.9rem;
            }}
            @media (max-width: 768px) {{
                .gallery {{
                    grid-template-columns: 1fr;
                }}
                h1 {{
                    font-size: 2rem;
                }}
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <header>
                <h1>ClipIt Gallery</h1>
                <p class="subtitle">{len(clips)} clip{'s' if len(clips) != 1 else ''} found</p>
            </header>
            <div class="gallery">
                {''.join(video_cards)}
            </div>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html)

@app.get("/video/{filename}")
async def serve_video(filename: str, request: Request):
    path = CLIPS_DIR / filename
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Video not found")
    
    file_size = path.stat().st_size
    range_header = request.headers.get("range")
    
    # Determine content type
    content_type, _ = mimetypes.guess_type(str(path))
    if not content_type:
        content_type = "video/mp4"
    
    if range_header:
        # Parse range header
        range_match = range_header.replace("bytes=", "").split("-")
        start = int(range_match[0]) if range_match[0] else 0
        end = int(range_match[1]) if len(range_match) > 1 and range_match[1] else file_size - 1
        
        if start >= file_size or end >= file_size:
            start = 0
            end = file_size - 1
        
        content_length = end - start + 1
        
        def iterfile():
            with open(path, "rb") as f:
                f.seek(start)
                remaining = content_length
                while remaining:
                    chunk_size = min(8192, remaining)
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    remaining -= len(chunk)
                    yield chunk
        
        headers = {
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Accept-Ranges": "bytes",
            "Content-Length": str(content_length),
            "Content-Type": content_type,
        }
        return StreamingResponse(iterfile(), status_code=206, headers=headers)
    
    # Full file response
    headers = {
        "Content-Length": str(file_size),
        "Accept-Ranges": "bytes",
        "Content-Type": content_type,
    }
    
    def iterfile():
        with open(path, "rb") as f:
            while True:
                chunk = f.read(8192)
                if not chunk:
                    break
                yield chunk
    
    return StreamingResponse(iterfile(), headers=headers)
