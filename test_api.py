#!/usr/bin/env python3
"""
Test script to verify Anthropic API computer use + custom tools work correctly.
NO MOCKS. NO FALLBACKS. REAL API CALLS.
"""
import os
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()

def test_computer_use_with_custom_tools():
    """Test the exact tool configuration we're using in the agent."""

    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        print("❌ ANTHROPIC_API_KEY not found in .env")
        return False

    client = Anthropic(api_key=api_key)

    # Exact tool configuration from the agent
    tools = [
        {
            "type": "computer_20250124",
            "name": "computer",
            "display_width_px": 1920,
            "display_height_px": 1080,
            "display_number": 1
        },
        {
            "type": "custom",
            "name": "check_commented",
            "description": "Check if we've already commented on a post.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "post_text": {
                        "type": "string",
                        "description": "The post text to check"
                    }
                },
                "required": ["post_text"]
            }
        },
        {
            "type": "custom",
            "name": "mark_commented",
            "description": "Mark a post as commented.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "post_text": {
                        "type": "string",
                        "description": "The post text to mark"
                    }
                },
                "required": ["post_text"]
            }
        },
        {
            "type": "custom",
            "name": "get_progress",
            "description": "Get progress statistics.",
            "input_schema": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    ]

    system_message = {
        "type": "text",
        "text": "You are a test agent. Your only job is to call the get_progress tool once, then stop.",
        "cache_control": {"type": "ephemeral"}
    }

    print("Testing API call with computer_20250124 + custom tools...")
    print(f"Tools: {len(tools)} tools configured")

    try:
        response = client.beta.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system=[system_message],
            tools=tools,
            messages=[
                {
                    "role": "user",
                    "content": "Call the get_progress tool."
                }
            ],
            betas=["computer-use-2025-01-24", "prompt-caching-2024-07-31"]
        )

        print("✅ API call succeeded!")
        print(f"Response stop_reason: {response.stop_reason}")
        print(f"Content blocks: {len(response.content)}")

        for block in response.content:
            print(f"  - Block type: {block.type}")
            if block.type == "tool_use":
                print(f"    Tool: {block.name}")

        return True

    except Exception as e:
        print(f"❌ API call failed: {e}")
        print(f"Error type: {type(e).__name__}")
        if hasattr(e, 'response'):
            print(f"Response: {e.response}")
        return False

if __name__ == "__main__":
    print("="*60)
    print("REAL API TEST - NO MOCKS")
    print("="*60)
    success = test_computer_use_with_custom_tools()
    print("="*60)
    if success:
        print("✅ TEST PASSED")
    else:
        print("❌ TEST FAILED")
    print("="*60)
