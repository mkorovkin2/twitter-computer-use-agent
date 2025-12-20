"""Screenshot capture and processing for the Twitter agent."""

import base64
import hashlib
import logging
import math
import subprocess
from typing import Optional
from PIL import Image

logger = logging.getLogger(__name__)

SCREENSHOT_PATH = '/tmp/twitter_agent_screenshot.png'


def take_screenshot() -> Optional[str]:
    """
    Take a screenshot using macOS screencapture and resize to meet API constraints.

    Returns:
        Base64-encoded PNG image data, or None if capture failed.
    """
    try:
        subprocess.run(['screencapture', '-x', SCREENSHOT_PATH], check=True)

        # Open and resize image to meet API constraints
        img = Image.open(SCREENSHOT_PATH)
        width, height = img.size

        # Calculate scale factor to meet API constraints:
        # - Max 1568px on longest edge
        # - Max ~1.15 megapixels total
        long_edge = max(width, height)
        total_pixels = width * height

        long_edge_scale = 1568 / long_edge
        total_pixels_scale = math.sqrt(1_150_000 / total_pixels)

        scale = min(1.0, long_edge_scale, total_pixels_scale)

        if scale < 1.0:
            new_width = int(width * scale)
            new_height = int(height * scale)
            img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            logger.debug(
                f"Resized screenshot from {width}x{height} to {new_width}x{new_height}"
            )

        # Save resized image
        img.save(SCREENSHOT_PATH, 'PNG', optimize=True)

        with open(SCREENSHOT_PATH, 'rb') as f:
            screenshot_data = f.read()

        # Verify size is under 5MB
        size_mb = len(screenshot_data) / (1024 * 1024)
        logger.debug(f"Screenshot size: {size_mb:.2f}MB")

        # Convert to base64
        screenshot_base64 = base64.b64encode(screenshot_data).decode('utf-8')
        return screenshot_base64

    except Exception as e:
        logger.error(f"Failed to take screenshot: {e}")
        return None


def hash_screenshot(screenshot_b64: str) -> str:
    """
    Create hash of screenshot to detect if content changed after scroll.

    Args:
        screenshot_b64: Base64-encoded screenshot data

    Returns:
        Short MD5 hash string
    """
    return hashlib.md5(screenshot_b64.encode()).hexdigest()[:16]
