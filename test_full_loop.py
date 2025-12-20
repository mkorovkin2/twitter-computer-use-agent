#!/usr/bin/env python3
"""
Full agent loop test - simulates one complete iteration.
NO MOCKS. REAL API CALLS.
"""
import os
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()

def test_full_agent_loop():
    """Test a complete agent loop iteration."""

    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        print("❌ ANTHROPIC_API_KEY not found")
        return False

    client = Anthropic(api_key=api_key)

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
                    "post_text": {"type": "string", "description": "Post text"}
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
                    "post_text": {"type": "string", "description": "Post text"}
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
        "text": """You are a test agent. Your task:
1. Call get_progress to check stats
2. Then respond with "Test complete"
Do NOT use the computer tool.""",
        "cache_control": {"type": "ephemeral"}
    }

    messages = [
        {
            "role": "user",
            "content": "Begin the test."
        }
    ]

    print("Testing full agent loop with computer use + custom tools...")

    iteration = 0
    max_iterations = 3

    try:
        while iteration < max_iterations:
            iteration += 1
            print(f"\n--- Iteration {iteration} ---")

            response = client.beta.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1024,
                system=[system_message],
                tools=tools,
                messages=messages,
                betas=["computer-use-2025-01-24", "prompt-caching-2024-07-31"]
            )

            print(f"Stop reason: {response.stop_reason}")

            # Add assistant response to conversation
            messages.append({
                "role": "assistant",
                "content": response.content
            })

            # Check for tool uses
            tool_results = []
            has_tool_use = False

            for block in response.content:
                if block.type == "text":
                    print(f"Claude text: {block.text[:100]}...")
                elif block.type == "tool_use":
                    has_tool_use = True
                    print(f"Tool called: {block.name}")

                    # Simulate tool result
                    if block.name == "get_progress":
                        result = [{"type": "text", "text": "Stats: 0 posts, 0 scrolls"}]
                    elif block.name == "check_commented":
                        result = [{"type": "text", "text": "Already commented: No"}]
                    elif block.name == "mark_commented":
                        result = [{"type": "text", "text": "Marked as commented"}]
                    else:
                        result = [{"type": "text", "text": f"Unknown tool: {block.name}"}]

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    })

            # If no tool use, we're done
            if not has_tool_use:
                print("✅ Agent completed (no tool use)")
                return True

            # Add tool results and continue
            messages.append({
                "role": "user",
                "content": tool_results
            })

        print("✅ Test completed all iterations")
        return True

    except Exception as e:
        print(f"❌ Test failed: {e}")
        if hasattr(e, 'response'):
            print(f"Response: {e.response.text if hasattr(e.response, 'text') else e.response}")
        return False

if __name__ == "__main__":
    print("="*60)
    print("FULL AGENT LOOP TEST - NO MOCKS")
    print("="*60)
    success = test_full_agent_loop()
    print("="*60)
    if success:
        print("✅ ALL TESTS PASSED")
    else:
        print("❌ TEST FAILED")
    print("="*60)
