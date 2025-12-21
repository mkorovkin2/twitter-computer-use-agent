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
        },
        {
            "type": "custom",
            "name": "cache_action",
            "description": (
                "Cache a UI element location by name for later reuse. "
                "Use this to store frequently-used button locations like 'back_button', "
                "'home_feed', 'reply_button'. After caching, use use_cached_action to "
                "click the cached location. If a cached location is wrong, recache it "
                "with the correct coordinates."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "action_name": {
                        "type": "string",
                        "description": "Name for this cached action (e.g., 'back_button', 'home_feed')"
                    },
                    "x": {
                        "type": "integer",
                        "description": "X coordinate of the UI element"
                    },
                    "y": {
                        "type": "integer",
                        "description": "Y coordinate of the UI element"
                    }
                },
                "required": ["action_name", "x", "y"]
            }
        },
        {
            "type": "custom",
            "name": "use_cached_action",
            "description": (
                "Click on a previously cached UI element location. "
                "Returns a screenshot so you can verify the action worked. "
                "If the cached location was wrong, use cache_action to update it "
                "with the correct coordinates, then try again."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "action_name": {
                        "type": "string",
                        "description": "Name of the cached action to execute"
                    }
                },
                "required": ["action_name"]
            }
        },
        {
            "type": "custom",
            "name": "list_cached_actions",
            "description": "List all currently cached action locations.",
            "input_schema": {
                "type": "object",
                "properties": {},
                "required": []
            }
        },
        {
            "type": "custom",
            "name": "generate_reply",
            "description": (
                "Generate a thoughtful reply to a tweet using AI. "
                "Provide the tweet text and get back a ready-to-post reply. "
                "The reply will be genuine, conversational, and under 280 characters."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "post_text": {
                        "type": "string",
                        "description": "The full text of the tweet to reply to"
                    }
                },
                "required": ["post_text"]
            }
        }
    ]


# API beta flags required for computer use
BETA_FLAGS = ["computer-use-2025-01-24", "prompt-caching-2024-07-31"]

# Default model to use
DEFAULT_MODEL = "claude-sonnet-4-20250514"
