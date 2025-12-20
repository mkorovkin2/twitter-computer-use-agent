"""Tool definitions for the Anthropic API."""

from typing import Dict, List


def get_tools(screen_width: int, screen_height: int) -> List[Dict]:
    """
    Get the list of tools for the agent.

    Args:
        screen_width: Display width in pixels
        screen_height: Display height in pixels

    Returns:
        List of tool definitions for the Anthropic API
    """
    return [
        {
            "type": "computer_20250124",
            "name": "computer",
            "display_width_px": screen_width,
            "display_height_px": screen_height,
            "display_number": 1
        },
        {
            "type": "custom",
            "name": "check_commented",
            "description": (
                "Check if we've already commented on a post. "
                "Provide the post text to check."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "post_text": {
                        "type": "string",
                        "description": "The full text content of the post to check"
                    }
                },
                "required": ["post_text"]
            }
        },
        {
            "type": "custom",
            "name": "mark_commented",
            "description": (
                "Mark a post as commented on. "
                "Call this after successfully posting a comment."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "post_text": {
                        "type": "string",
                        "description": (
                            "The full text content of the post that was commented on"
                        )
                    }
                },
                "required": ["post_text"]
            }
        },
        {
            "type": "custom",
            "name": "get_progress",
            "description": (
                "Get statistics about your progress so far "
                "(scrolls performed, posts commented on, etc.)"
            ),
            "input_schema": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    ]


# API beta flags required for computer use
BETA_FLAGS = ["computer-use-2025-01-24", "prompt-caching-2024-07-31"]

# Default model to use
DEFAULT_MODEL = "claude-sonnet-4-20250514"
