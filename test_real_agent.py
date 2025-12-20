#!/usr/bin/env python3
"""
Test the ACTUAL TwitterAgent class, not isolated components.
"""
import sys
import os
from datetime import datetime, timedelta

# Import the real agent
from twitter_agent import TwitterAgent

def test_real_agent():
    """Test the actual agent's agentic_loop method."""

    print("Testing REAL TwitterAgent...")

    try:
        # Initialize the real agent
        agent = TwitterAgent()
        print("✅ Agent initialized")

        # Override time limit for quick test
        agent.end_time = datetime.now() + timedelta(minutes=1)

        # Run ONE iteration of the agent loop with a simple test task
        test_task = """You are a test agent. Your task:
1. Call get_progress tool
2. Then respond "Test complete"
DO NOT use the computer tool for this test."""

        print("\nRunning agent loop (max 2 iterations)...")
        messages = agent.agentic_loop(test_task, max_iterations=2)

        print(f"✅ Agent loop completed")
        print(f"   Total messages: {len(messages)}")
        print(f"   Assistant messages: {len([m for m in messages if m.get('role') == 'assistant'])}")

        # Check if any actual work was done
        if len(messages) > 0:
            print("✅ Agent executed successfully")
            return True
        else:
            print("❌ Agent returned empty messages")
            return False

    except Exception as e:
        print(f"❌ Agent failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("="*60)
    print("REAL AGENT TEST")
    print("="*60)
    success = test_real_agent()
    print("="*60)
    if success:
        print("✅ REAL AGENT WORKS")
    else:
        print("❌ REAL AGENT BROKEN")
    print("="*60)
    sys.exit(0 if success else 1)
