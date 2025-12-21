"""Computer control module for keyboard and mouse operations."""

import logging
import time
import pyautogui

from .screenshot import take_screenshot, hash_screenshot

logger = logging.getLogger(__name__)

# Configure pyautogui
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.1


def click_at(x: int, y: int) -> None:
    """Click at specific coordinates."""
    try:
        pyautogui.click(x, y)
        logger.info(f"Clicked at ({x}, {y})")
        time.sleep(0.5)
    except Exception as e:
        logger.error(f"Click failed: {e}")


def type_text(text: str) -> None:
    """Type text using keyboard."""
    try:
        pyautogui.write(text, interval=0.01)
        logger.info(f"Typed text: {text[:50]}...")
        time.sleep(0.5)
    except Exception as e:
        logger.error(f"Failed to type text: {e}")


def scroll_down(amount: int = 3) -> None:
    """Scroll down the page."""
    try:
        pyautogui.scroll(-300 * amount)  # Negative scrolls down
        logger.info("Scrolled down")
        time.sleep(1)
    except Exception as e:
        logger.error(f"Failed to scroll: {e}")


def press_key(key: str) -> None:
    """Press a keyboard key."""
    try:
        pyautogui.press(key)
        logger.info(f"Pressed key: {key}")
        time.sleep(0.5)
    except Exception as e:
        logger.error(f"Failed to press key: {e}")


def execute_computer_tool(tool_input: dict, scroll_counter: dict, actions_cache: dict = None) -> list:
    """
    Execute a computer use tool action and return results.

    Args:
        tool_input: Dictionary with 'action' and action-specific parameters
        scroll_counter: Dictionary with 'count' key to track scrolls
        actions_cache: Dictionary to cache UI element locations for reuse

    Returns:
        List of content blocks (text + screenshot if applicable)
    """
    if actions_cache is None:
        actions_cache = {}

    action = tool_input.get("action")

    if action == "screenshot":
        screenshot_b64 = take_screenshot()
        if screenshot_b64:
            return [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": screenshot_b64
                    }
                }
            ]
        else:
            return [{"type": "text", "text": "Failed to capture screenshot"}]

    elif action == "mouse_move":
        x = tool_input.get("coordinate", [0, 0])[0]
        y = tool_input.get("coordinate", [0, 0])[1]
        try:
            pyautogui.moveTo(x, y)
            return [{"type": "text", "text": f"Moved mouse to ({x}, {y})"}]
        except Exception as e:
            return [{"type": "text", "text": f"Failed to move mouse: {e}"}]

    elif action == "left_click":
        x = tool_input.get("coordinate", [0, 0])[0]
        y = tool_input.get("coordinate", [0, 0])[1]
        try:
            logger.info(f"[CLICK] Executing click at ({x}, {y})...")
            pyautogui.click(x, y)
            logger.info(f"[CLICK] Click executed at ({x}, {y})")
            time.sleep(0.5)
            # Take screenshot after click to show result
            screenshot_b64 = take_screenshot()
            logger.info("[CLICK] Screenshot captured after click")
            return [
                {"type": "text", "text": f"Clicked at ({x}, {y})"},
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": screenshot_b64
                    }
                }
            ]
        except Exception as e:
            logger.error(f"[CLICK] Failed: {e}")
            return [{"type": "text", "text": f"Click failed: {e}"}]

    elif action == "type":
        text = tool_input.get("text", "")
        try:
            # Wait before typing to ensure text box is fully loaded and focused
            logger.info("[TYPE] Waiting 2 seconds for text box to be ready...")
            time.sleep(2)

            logger.info(f"[TYPE] Starting to type {len(text)} characters...")
            # Use pyautogui.write for typing with realistic intervals
            pyautogui.write(text, interval=0.02)
            logger.info("[TYPE] Finished typing text")

            time.sleep(0.5)

            # Wait then submit with cmd+enter
            logger.info("[TYPE] Waiting 1.5 seconds before submitting...")
            time.sleep(1.5)
            logger.info("[TYPE] Pressing cmd+enter to submit...")
            pyautogui.hotkey('command', 'Return')
            logger.info("[TYPE] Submitted. Waiting for UI to update...")
            time.sleep(1)

            # Take screenshot after typing and submitting
            screenshot_b64 = take_screenshot()
            logger.info("[TYPE] Captured post-submit screenshot")
            return [
                {"type": "text", "text": f"Typed and submitted: {text[:100]}..."},
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": screenshot_b64
                    }
                }
            ]
        except Exception as e:
            logger.error(f"[TYPE] Failed: {e}")
            return [{"type": "text", "text": f"Typing failed: {e}"}]

    elif action == "key":
        key = tool_input.get("text", "")
        try:
            # Handle special keys and combinations
            if '+' in key:
                # Keyboard combination like "ctrl+a"
                keys = key.split('+')
                pyautogui.hotkey(*keys)
            else:
                pyautogui.press(key)
            time.sleep(0.5)
            screenshot_b64 = take_screenshot()
            return [
                {"type": "text", "text": f"Pressed key: {key}"},
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": screenshot_b64
                    }
                }
            ]
        except Exception as e:
            return [{"type": "text", "text": f"Key press failed: {e}"}]

    elif action == "scroll":
        amount = tool_input.get("amount", 5)
        try:
            logger.info(f"[SCROLL] Starting scroll by {amount} units...")
            # Take before screenshot to compare
            before_screenshot = take_screenshot()
            before_hash = hash_screenshot(before_screenshot) if before_screenshot else None

            # Perform scroll
            logger.info(f"[SCROLL] Executing pyautogui.scroll({-amount * 100})...")
            pyautogui.scroll(-amount * 100)
            logger.info("[SCROLL] Scroll executed, waiting for content to load...")
            time.sleep(1.5)  # Longer wait for content to load

            # Take after screenshot
            after_screenshot = take_screenshot()
            after_hash = hash_screenshot(after_screenshot) if after_screenshot else None

            # Check if content actually changed
            content_changed = before_hash != after_hash

            scroll_counter['count'] += 1

            message = f"Scrolled {'down' if amount > 0 else 'up'} by {abs(amount)} units."
            if not content_changed:
                message += (
                    " WARNING: Content appears unchanged - "
                    "you may have reached the end of available posts."
                )
            else:
                message += " New content is visible. Analyze the screenshot for new posts."

            return [
                {"type": "text", "text": message},
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": after_screenshot
                    }
                }
            ]
        except Exception as e:
            return [{"type": "text", "text": f"Scroll failed: {e}"}]

    else:
        return [{"type": "text", "text": f"Unknown action: {action}"}]
