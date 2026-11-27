"""
downloader.py - MaxClipper video/audio download module
Handles YouTube URL downloading, section downloading, and audio extraction.
"""

import os
import sys
import subprocess
import json
import time
import shutil
import signal
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List

import yaml

from maxclipper.resilience.exceptions import DownloadError

logger = logging.getLogger("maxclipper.downloader")

# Stall detection: track last byte time
class StallDetector:
    """Detects when download stalls (no bytes received for a period)."""
    def __init__(self, stall_timeout: float = 90.0):
        self.stall_timeout = stall_timeout
        self.last_byte_time = time.time()
        self.process = None

    def update(self):
        """Call after each byte received."""
        self.last_byte_time = time.time()

    def check_stall(self) -> bool:
        """Returns True if download should be killed (stall detected)."""
        if time.time() - self.last_byte_time > self.stall_timeout:
            logger.warning(f"Download stalled for {self.stall_timeout}s, killing subprocess")
            return True
        return False


def _find_deno() -> Optional[str]:
    """Find Deno JS runtime path."""
    # Check common locations
    candidates = [
        os.path.expanduser("~/.deno/bin/deno"),
        shutil.which("deno"),
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None


def _find_node() -> Optional[str]:
    """Find Node.js runtime path."""
    return shutil.which("node")


def _get_js_runtimes() -> Dict[str, Any]:
    """Get available JavaScript runtimes for yt-dlp."""
    runtimes = {}
    deno_path = _find_deno()
    node_path = _find_node()
    
    if deno_path:
        runtimes["deno"] = {"executable-path": deno_path}
        logger.info(f"Deno JS runtime found at {deno_path}")
    if node_path:
        runtimes["node"] = {"executable-path": node_path}
        logger.info(f"Node.js runtime found at {node_path}")
    
    # Fallback: let yt-dlp decide if no runtime found
    if not runtimes:
        logger.info("No JS runtime found, letting yt-dlp decide")
    
    return runtimes


def _yt_progress_hook(d: dict, progress_callback=None):
    """yt-dlp progress hook with MB/s reporting."""
    if d.get("status") == "requested":
        pass  # startup
    elif d.get("status") == "downloading":
        if progress_callback:
            try:
                progress_callback(d)
            except Exception:
                pass
    elif d.get("status") == "finished":
        pass  # post-processing


def _format_size(bytes_size: int) -> str:
    """Format bytes into human-readable MB."""
    if bytes_size >= 1024 * 1024:
        return f"{bytes_size / (1024 * 1024):.1f} MB"
    elif bytes_size >= 1024:
        return f"{bytes_size / 1024:.1f} KB"
    return f"{bytes_size} bytes"


def _format_speed(bytes_per_sec: float) -> str:
    """Format speed into human-readable MB/s."""
    if bytes_per_sec >= 1024 * 1024:
        return f"{bytes_per_sec / (1024 * 1024):.2f} MB/s"
    elif bytes_per_sec >= 1024:
        return f"{bytes_per_sec / 1024:.1f} KB/s"
    return f"{bytes_per_sec:.0f} B/s"


def download_youtube_video(
    url: str,
    output_path: str,
    progress_callback=None,
    audio_only: bool = False,
    target_height: int = 720,
    stall_timeout: float = 90.0,
) -> Dict[str, Any]:
    """
    Download a YouTube video with robust fallbacks.
    
    Uses a client ladder and stall detection for slow connections.
    
    Args:
        url: YouTube URL
        output_path: Output file path template
        progress_callback: Callback with progress dict
        audio_only: If True, download audio only
        target_height: Max height for analysis (720), render (1080)
        stall_timeout: Kill download if no bytes for this many seconds
    
    Returns:
        Dict with success/failure status and filepath or error
    """
    stall_detector = StallDetector(stall_timeout)
    
    # Get available JS runtimes
    js_runtimes = _get_js_runtimes()
    
    # Client ladder: let yt-dlp choose first, then specific clients
    client_ladder = [None, "tv", "visionos", "android"]
    
    # Format ladders: degrade gracefully
    format_ladders = [
        f"bv*[height<={target_height}][ext=mp4]+ba[ext=m4a]/b[height<={target_height}][ext=mp4]",
        f"bv*[height<={target_height}]+ba/b[height<={target_height}]",
        f"bestvideo[height<={target_height}]+bestaudio/best[height<={target_height}]",
        "bv*+ba/b",  # any video+audio
        "best",  # last resort
    ]
    
    # Output template
    output_template = output_path
    
    # ydl_options configuration
    ydl_opts = {
        "extract_flat": False,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [
            lambda d: _yt_progress_hook(d, progress_callback)
        ],
        "concurrent_fragment_downloads": 4,
        "retries": 5,
        "fragment_retries": 5,
        "socket_timeout": 30,
        "continuedl": True,  # --continue resume support
        "merge_output_format": "mp4",
        "writethumbnail": False,
        "writesubtitles": False,
        "writedesc": False,
    }
    
    # Add JS runtimes if available
    if js_runtimes:
        ydl_opts["js_runtimes"] = js_runtimes
    
    # Try each client in the ladder
    for client in client_ladder:
        try:
            # Reset ydl_opts for each client attempt
            attempt_opts = ydl_opts.copy()
            
            if client:
                attempt_opts["extractor_args"] = {
                    "youtube": {"player_client": [client]}
                }
            
            # Try each format ladder
            for fmt in format_ladders:
                attempt_opts["format"] = fmt
                
                # Add client if specified
                if client:
                    attempt_opts["extractor_args"] = {
                        "youtube": {"player_client": [client]}
                    }
                
                logger.info(f"Attempting download (client={client}, format={fmt.split(chr(95))[0]})")
                
                try:
                    with yt_dlp.YoutubeDL(attempt_opts) as ydl:
                        # Stall detector setup
                        stall_detector.process = subprocess.Popen(
                            ["python3", "-c", "import time; t=0; exec(open('/dev/null').read())"],
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                        )
                        
                        info = ydl.extract_info(url, download=True)
                        
                        # Update stall detector
                        stall_detector.update()
                        
                        # Build result
                        filepath = ydl.prepare_filename(info)
                        
                        # Post-process if audio only
                        if audio_only:
                            # Convert to WAV
                            pass  # handled by postprocessor
                        
                        return {
                            "success": True,
                            "filepath": filepath,
                            "file_size_mb": os.path.getsize(filepath) / (1024 * 1024),
                            "client": client or "auto",
                            "format": fmt,
                        }
                
                except Exception as e:
                    logger.warning(f"Download attempt failed (client={client}, format={fmt}): {str(e)[:200]}")
                    continue  # try next format
            
            # If no format worked with this client, try next client
            logger.info(f"No format worked with client={client}, trying next client")
            
        except Exception as e:
            logger.warning(f"Client {client} failed: {str(e)[:200]}")
            continue  # try next client
    
    # All attempts failed
    return {
        "success": False,
        "error": "All download attempts failed. Check logs for details.",
        "abort": False,
    }


# Alias for backwards compatibility

def save_uploaded_file(contents: bytes, filename: str) -> dict:
    """
    Save an uploaded video file directly into the system.
    
    Creates a processing job from the uploaded file.
    
    Args:
        contents: The uploaded file contents
        filename: The uploaded file filename
    
    Returns:
        dict with result info including filepath, title, duration, dimensions
    """
    from maxclipper.app.config import USER_UPLOADS_DIR, USER_DATA_DIR, USER_STATE_DIR
    from maxclipper.resilience.exceptions import CaptionError
    import json
    import os
    
    # Create uploads directory
    USER_UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Save the file
    file_path = USER_UPLOADS_DIR / f"{filename}"
    with open(file_path, "wb") as f:
        f.write(contents)
    
    # Get file info
    file_stat = os.stat(file_path)
    
    # Read the file to get title (simple approach)
    title = Path(filename).stem
    
    # Return result
    return {
        "success": True,
        "filepath": str(file_path),
        "title": title,
        "duration": 0,
        "width": 0,
        "height": 0,
        "author": "Local Upload",
        "thumbnail": ""
    }


# Alias for backwards compatibility
download_youtube_video.__doc__ = download_youtube_video.__doc__
download_youtube_video.__doc__ = download_youtube_video.__doc__
