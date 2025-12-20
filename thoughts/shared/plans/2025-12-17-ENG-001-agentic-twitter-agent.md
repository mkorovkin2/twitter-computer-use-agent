# Agentic Twitter Computer Use Agent Implementation Plan

## Overview

This plan transforms the current Twitter agent from a rigid, scripted automation tool into a true agentic system that can continuously evaluate screen state, make intelligent decisions about next actions, and adaptively accomplish tasks like scrolling, finding content, and posting comments.

## Current State Analysis

### What Exists Now

**File**: `twitter_agent.py`

The current implementation has these components:
- Screenshot capture using macOS `screencapture` command (line 99-113)
- Claude vision API integration for analyzing screenshots (line 188-260)
- Basic mouse/keyboard control via `pyautogui` (lines 145-180)
- Comment generation with Claude (line 262-301)
- Rigid main loop that follows a fixed sequence (line 455-554)

### Key Problems Identified

1. **No True Agent Loop** (lines 471-536):
   - Fixed iteration: screenshot → analyze → comment → scroll
   - Doesn't let Claude decide what to do next
   - Can't adapt based on what it sees

2. **Dumb Scrolling** (line 163-171):
   - Just calls `pyautogui.scroll(-300 * amount)` with fixed amounts
   - No verification that scroll worked
   - No decision-making about when/how much to scroll

3. **No Continuous Evaluation**:
   - Takes one screenshot per iteration
   - Doesn't verify actions succeeded
   - Can't iteratively improve based on feedback

4. **Missing Proper Computer Use API Integration**:
   - Uses pyautogui directly instead of Claude's computer use tool
   - Doesn't follow Anthropic's agent loop pattern
   - No tool result feedback to Claude

5. **Single-Purpose, Inflexible Flow** (lines 303-406):
   - Hardcoded to: click reply → type → click post
   - Can't handle errors or variations
   - Can't adapt approach if something fails

### Key Constraints Discovered

- macOS-specific (uses `screencapture` and AppleScript)
- Must scale screenshots to API limits: max 1568px longest edge, ~1.15 megapixels total
- Needs Screen Recording and Accessibility permissions
- Uses pyautogui which has 0.1s pause between commands (line 19)

## Desired End State

### Specification

A fully agentic Twitter automation system where:

1. **Claude makes all decisions** about what actions to take based on current screen state
2. **Continuous evaluation loop** - takes screenshots, evaluates, decides next action, executes, repeats
3. **Intelligent scrolling** - Claude decides when and how to scroll based on what it sees
4. **Adaptive behavior** - can handle errors, try different approaches, verify success
5. **Proper agent loop** following Anthropic's reference implementation pattern

### Verification Criteria

The agent is working correctly when:
- You run the agent and see Claude explicitly stating "I am evaluating the screen..." in logs
- Claude makes decisions like "I should scroll down to see more posts" or "I found a relevant post, I will click the reply button"
- The agent can recover from errors (e.g., if click misses, Claude tries again)
- Scrolling happens only when Claude decides it's necessary based on screen content
- The agent verifies each action worked before proceeding to next step

## What We're NOT Doing

- Not adding multi-platform support (staying macOS-only for now)
- Not implementing multi-monitor support
- Not adding a GUI/dashboard
- Not changing the underlying task (still focused on Twitter commenting)
- Not implementing rate limiting or anti-detection measures (out of scope)
- Not adding image compression optimization beyond API requirements

## Implementation Approach

We'll transform the agent from a scripted automation tool into a true agentic system by:

1. **Replacing the main loop** with a proper agent loop that lets Claude decide actions
2. **Integrating Claude's computer use tool** instead of direct pyautogui calls
3. **Adding verification prompting** so Claude checks if actions succeeded
4. **Implementing proper tool result feedback** with screenshots after each action
5. **Managing conversation history** to maintain context while controlling token usage

This follows Anthropic's official agent loop pattern from their reference implementation.

## Phase 1: Core Agent Loop Infrastructure

### Overview
Replace the rigid iteration loop with a proper agentic loop that lets Claude decide all actions.

### Changes Required:

#### 1. Add Agent Loop Implementation
**File**: `twitter_agent.py`

**Changes**: Add new method `agentic_loop()` that implements Anthropic's agent loop pattern

```python
def agentic_loop(self, initial_task: str, max_iterations: int = 100):
    """
    Main agentic loop where Claude decides all actions.

    Follows Anthropic's agent loop pattern:
    1. Send message to Claude with tools
    2. Claude responds with tool uses or text
    3. Execute tool requests
    4. Return results to Claude
    5. Repeat until Claude says task is complete or iteration limit
    """
    # Initialize conversation with task and verification instructions
    messages = [
        {
            "role": "user",
            "content": f"""{initial_task}

IMPORTANT INSTRUCTIONS:
After each action you take, carefully evaluate the screenshot to verify the action succeeded.
Explicitly state your evaluation: "I have evaluated step X... I can see that [describe what you see]...
The outcome is [correct/incorrect] because [reason]..."

If an action didn't work, analyze what went wrong and try a different approach.
Only proceed to the next step when you confirm the current step succeeded.

You have access to computer control actions. Use them to:
- Take screenshots to see current state
- Scroll to view more content
- Click on UI elements
- Type text
- Press keyboard keys

Work systematically and verify each step before moving on."""
        }
    ]

    iteration = 0
    while iteration < max_iterations and datetime.now() < self.end_time:
        iteration += 1
        logger.info(f"\n{'='*60}")
        logger.info(f"Agent Loop Iteration {iteration}")
        logger.info(f"{'='*60}\n")

        try:
            # Call Claude with computer use tool
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                tools=[
                    {
                        "type": "computer_20250124",
                        "name": "computer",
                        "display_width_px": self.screen_width,
                        "display_height_px": self.screen_height,
                        "display_number": 1
                    }
                ],
                messages=messages,
                betas=["computer-use-2025-01-24"]
            )

            # Log Claude's response
            for block in response.content:
                if hasattr(block, 'text'):
                    logger.info(f"Claude: {block.text}")

            # Add Claude's response to conversation
            messages.append({
                "role": "assistant",
                "content": response.content
            })

            # Check for tool uses
            tool_results = []
            has_tool_use = False

            for block in response.content:
                if block.type == "tool_use":
                    has_tool_use = True
                    logger.info(f"Executing tool: {block.name} with action: {block.input.get('action', 'N/A')}")

                    # Execute the tool
                    result = self._execute_computer_tool(block.input)

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    })

            # If no tool use, Claude is done
            if not has_tool_use:
                logger.info("Claude completed the task (no more tool uses)")
                return messages

            # Add tool results to conversation
            messages.append({
                "role": "user",
                "content": tool_results
            })

            # Manage message history to avoid token limits
            messages = self._truncate_old_images(messages, keep_recent=3)

        except Exception as e:
            logger.error(f"Error in agent loop iteration: {e}")
            # Add error to conversation so Claude can adapt
            messages.append({
                "role": "user",
                "content": f"Error occurred: {str(e)}. Please try a different approach."
            })

    logger.info(f"Agent loop ended after {iteration} iterations")
    return messages
```

#### 2. Add Computer Tool Executor
**File**: `twitter_agent.py`

**Changes**: Add method to execute computer use tool actions

```python
def _execute_computer_tool(self, tool_input: dict) -> list:
    """
    Execute a computer use tool action and return results.

    Args:
        tool_input: Dictionary with 'action' and action-specific parameters

    Returns:
        List of content blocks (text + screenshot if applicable)
    """
    action = tool_input.get("action")

    if action == "screenshot":
        screenshot_b64 = self.take_screenshot()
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
            pyautogui.click(x, y)
            time.sleep(0.5)
            # Take screenshot after click to show result
            screenshot_b64 = self.take_screenshot()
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
            return [{"type": "text", "text": f"Click failed: {e}"}]

    elif action == "type":
        text = tool_input.get("text", "")
        try:
            # Use pyautogui.write for typing with realistic intervals
            pyautogui.write(text, interval=0.02)
            time.sleep(0.5)
            # Take screenshot after typing
            screenshot_b64 = self.take_screenshot()
            return [
                {"type": "text", "text": f"Typed: {text[:100]}..."},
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
            screenshot_b64 = self.take_screenshot()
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
            # Negative scrolls down, positive scrolls up
            pyautogui.scroll(-amount * 100)
            time.sleep(1)
            # Take screenshot to show new content
            screenshot_b64 = self.take_screenshot()
            return [
                {"type": "text", "text": f"Scrolled {'down' if amount > 0 else 'up'} by {abs(amount)} units"},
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
            return [{"type": "text", "text": f"Scroll failed: {e}"}]

    else:
        return [{"type": "text", "text": f"Unknown action: {action}"}]
```

#### 3. Add Message History Management
**File**: `twitter_agent.py`

**Changes**: Add method to truncate old images to manage token usage

```python
def _truncate_old_images(self, messages: list, keep_recent: int = 3) -> list:
    """
    Remove old screenshots from message history to control token usage.
    Keeps only the most recent N screenshots.

    Args:
        messages: Conversation history
        keep_recent: Number of recent screenshots to keep

    Returns:
        Modified messages with old images removed
    """
    image_count = 0

    # Count images from the end (most recent first)
    for i in range(len(messages) - 1, -1, -1):
        msg = messages[i]
        if msg.get("role") == "user":
            content = msg.get("content", [])
            if isinstance(content, list):
                for block in content:
                    if isinstance(block, dict):
                        # Check for tool_result with image
                        if block.get("type") == "tool_result":
                            tool_content = block.get("content", [])
                            if isinstance(tool_content, list):
                                for item in tool_content:
                                    if isinstance(item, dict) and item.get("type") == "image":
                                        image_count += 1
                                        if image_count > keep_recent:
                                            # Replace with text placeholder
                                            item["type"] = "text"
                                            item["text"] = "[Previous screenshot removed to save tokens]"
                                            if "source" in item:
                                                del item["source"]

    return messages
```

#### 4. Update Main run() Method
**File**: `twitter_agent.py`

**Changes**: Replace the rigid loop with agent loop call

```python
def run(self):
    """Main agent entry point."""
    logger.info("\n" + "="*60)
    logger.info("Agentic Twitter Computer Use Agent Starting")
    logger.info("="*60)

    # Check permissions first
    if not self.check_permissions():
        logger.error("\n❌ Missing required permissions. Please enable them and try again.")
        return

    logger.info("\n⚠️  IMPORTANT: Make sure Chrome is open and showing X/Twitter feed!")
    logger.info("⚠️  The agent will start in 5 seconds...\n")

    time.sleep(5)

    try:
        # Define the high-level task
        task = f"""You are controlling a macOS computer to browse Twitter/X and engage with content.

Your goal: Browse the Twitter/X feed, identify posts relevant to "{self.user_focus}",
and post thoughtful comments on them.

Guidelines:
1. First, take a screenshot to see the current state
2. Look for posts related to "{self.user_focus}"
3. For relevant posts:
   - Click the reply button
   - Generate a thoughtful comment (under 280 chars, genuine, conversational)
   - Type the comment
   - Click the Post/Reply button
4. Scroll down to see more posts
5. Repeat the process
6. Keep track of which posts you've commented on (check if you already replied)

Important behavioral notes:
- Verify each action worked before proceeding
- If you make a mistake, acknowledge it and try a different approach
- Be conservative with commenting - only on clearly relevant posts
- Wait a few seconds between actions to appear natural
- If you can't find the reply button coordinates, describe what you see and try a different approach

Work until the time limit is reached. I will notify you when to stop."""

        # Run the agentic loop
        self.agentic_loop(task, max_iterations=200)

        logger.info("\n" + "="*60)
        logger.info("⏰ Time limit reached. Shutting down agent.")
        logger.info("="*60)

    except KeyboardInterrupt:
        logger.info("\n⏹️  Agent stopped by user")
    except Exception as e:
        logger.error(f"❌ Fatal error in agent: {e}")
        import traceback
        traceback.print_exc()
    finally:
        self.cleanup()
```

### Success Criteria:

#### Automated Verification:
- [ ] Python script runs without syntax errors: `python twitter_agent.py --help` (add help flag support)
- [ ] Agent loop starts and can execute at least 5 iterations without crashing
- [ ] Logs show Claude's decision-making: grep "Claude:" agent.log returns multiple decision statements

#### Manual Verification:
- [ ] Run the agent and observe logs showing Claude stating "I am evaluating...", "I can see that...", etc.
- [ ] Agent takes screenshots and makes decisions based on what it sees
- [ ] Agent can successfully scroll when Claude decides it's necessary
- [ ] Claude's responses show reasoning about next actions (not just executing blindly)
- [ ] Tool results are properly returned to Claude with screenshots after actions

**Implementation Note**: After completing this phase and all automated verification passes, test manually to confirm Claude is making decisions before proceeding to the next phase.

---

## Phase 2: Enhanced Decision-Making and Error Recovery

### Overview
Add capabilities for better decision-making, error handling, and task-specific knowledge.

### Changes Required:

#### 1. Add Comment Generation Within Agent Loop
**File**: `twitter_agent.py`

**Changes**: Remove standalone `generate_comment()` method and let Claude generate comments during the agent loop

The current approach has Claude analyze screenshots in the main loop, then separately calls `generate_comment()`. Instead, Claude should generate comments as part of its agentic decision-making when it determines a comment is needed.

**Implementation approach**:
- Remove explicit comment generation calls from outside the loop
- Let Claude decide when to generate comments based on task instructions
- Claude will compose the comment and use the `type` action to enter it

**Code to remove/modify**:
```python
# Remove or deprecate this method (lines 262-301)
def generate_comment(self, post_text):
    """Generate a comment for a post."""
    # This becomes unnecessary - Claude does this in the loop
```

**Update to task prompt in run() method**:
Add more specific guidance about comment generation:

```python
task = f"""...
When you find a relevant post and click reply:
3a. Compose a thoughtful comment directly (under 280 characters)
3b. Make it genuine, conversational, and add value to the discussion
3c. Stay on topic with "{self.user_focus}"
3d. Don't use hashtags unless very relevant
3e. Be positive and constructive
..."""
```

#### 2. Add State Tracking for Commented Posts
**File**: `twitter_agent.py`

**Changes**: Enable Claude to check and update which posts have been commented on

Add a custom tool for state management:

```python
def agentic_loop(self, initial_task: str, max_iterations: int = 100):
    # ... in tool definition section, add state management tool:
    tools=[
        {
            "type": "computer_20250124",
            "name": "computer",
            "display_width_px": self.screen_width,
            "display_height_px": self.screen_height,
            "display_number": 1
        },
        {
            "type": "function",
            "function": {
                "name": "check_commented",
                "description": "Check if we've already commented on a post. Provide the post text to check.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "post_text": {
                            "type": "string",
                            "description": "The full text content of the post to check"
                        }
                    },
                    "required": ["post_text"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "mark_commented",
                "description": "Mark a post as commented on. Call this after successfully posting a comment.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "post_text": {
                            "type": "string",
                            "description": "The full text content of the post that was commented on"
                        }
                    },
                    "required": ["post_text"]
                }
            }
        }
    ]
```

Add handler in the tool execution loop:

```python
# In agentic_loop, in the tool execution section:
for block in response.content:
    if block.type == "tool_use":
        if block.name == "computer":
            result = self._execute_computer_tool(block.input)
        elif block.name == "check_commented":
            post_text = block.input.get("post_text", "")
            post_hash = self.hash_post_text(post_text)
            already_commented = post_hash in self.commented_posts
            result = [{
                "type": "text",
                "text": f"Already commented: {'Yes' if already_commented else 'No'}"
            }]
        elif block.name == "mark_commented":
            post_text = block.input.get("post_text", "")
            post_hash = self.hash_post_text(post_text)
            self.commented_posts.add(post_hash)
            self._save_commented_posts()
            result = [{
                "type": "text",
                "text": "Post marked as commented"
            }]
        else:
            result = [{"type": "text", "text": f"Unknown tool: {block.name}"}]

        tool_results.append({
            "type": "tool_result",
            "tool_use_id": block.id,
            "content": result
        })
```

#### 3. Add Error Recovery Prompting
**File**: `twitter_agent.py`

**Changes**: Enhance the initial task prompt with error recovery instructions

```python
def agentic_loop(self, initial_task: str, max_iterations: int = 100):
    messages = [
        {
            "role": "user",
            "content": f"""{initial_task}

IMPORTANT INSTRUCTIONS:
After each action you take, carefully evaluate the screenshot to verify the action succeeded.
Explicitly state your evaluation: "I have evaluated step X... I can see that [describe what you see]...
The outcome is [correct/incorrect] because [reason]..."

If an action didn't work as expected:
1. Take a screenshot to see the current state
2. Analyze what went wrong
3. Try a different approach (different coordinates, different action, etc.)
4. If you're stuck after 3 attempts, move on to a different post

Common issues and solutions:
- Can't find reply button coordinates: Look for the speech bubble icon below posts, usually at left side
- Click missed the target: Try clicking slightly different coordinates
- Text field not active: Click the text field first before typing
- Post button not found: Look for blue "Post" or "Reply" button, usually bottom-right of compose area

Work systematically and verify each step before moving on."""
        }
    ]
```

#### 4. Add Extended Thinking for Complex Decisions
**File**: `twitter_agent.py`

**Changes**: Add thinking budget for better decision-making on complex scenarios

```python
def agentic_loop(self, initial_task: str, max_iterations: int = 100, enable_thinking: bool = True):
    """
    Main agentic loop where Claude decides all actions.

    Args:
        initial_task: The high-level task description
        max_iterations: Maximum iterations before stopping
        enable_thinking: Whether to enable extended thinking for complex decisions
    """
    # ... existing code ...

    # In the API call:
    api_params = {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 4096,
        "tools": tools,
        "messages": messages,
        "betas": ["computer-use-2025-01-24"]
    }

    # Add thinking if enabled
    if enable_thinking:
        api_params["thinking"] = {
            "type": "enabled",
            "budget_tokens": 2048
        }

    response = self.client.messages.create(**api_params)

    # Log thinking blocks
    for block in response.content:
        if hasattr(block, 'type') and block.type == "thinking":
            logger.info(f"Claude thinking: {block.thinking[:200]}...")
```

### Success Criteria:

#### Automated Verification:
- [ ] Agent runs for at least 20 iterations without crashing
- [ ] State tracking works: commented_posts.json file is updated after comments
- [ ] Logs show error recovery: grep -i "try.*different\|retry\|attempt" agent.log returns results

#### Manual Verification:
- [ ] Agent successfully recovers when a click misses its target
- [ ] Agent checks if posts were already commented on and skips them
- [ ] Agent generates contextual comments during the loop (not pre-generated)
- [ ] When agent encounters errors, it tries alternative approaches instead of failing
- [ ] Extended thinking logs show Claude reasoning through complex decisions

**Implementation Note**: After completing this phase and automated checks pass, test error recovery by intentionally causing failures (e.g., move windows during execution) to verify adaptive behavior.

---

## Phase 3: Intelligent Scrolling and Navigation

### Overview
Implement smart scrolling where Claude decides when and how to scroll based on screen content analysis.

### Changes Required:

#### 1. Enhanced Scroll Action with Content Analysis
**File**: `twitter_agent.py`

**Changes**: Modify scroll tool result to encourage Claude to analyze new content

In `_execute_computer_tool()` method, enhance the scroll action response:

```python
elif action == "scroll":
    amount = tool_input.get("amount", 5)
    try:
        # Negative scrolls down, positive scrolls up
        pyautogui.scroll(-amount * 100)
        time.sleep(1.5)  # Longer wait for content to load

        # Take screenshot to show new content
        screenshot_b64 = self.take_screenshot()

        return [
            {"type": "text", "text": f"Scrolled {'down' if amount > 0 else 'up'} by {abs(amount)} units. Analyze the new content visible in the screenshot."},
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
        return [{"type": "text", "text": f"Scroll failed: {e}"}]
```

#### 2. Add Scroll Decision Guidance to Task Prompt
**File**: `twitter_agent.py`

**Changes**: Update task prompt to guide scrolling decisions

```python
task = f"""You are controlling a macOS computer to browse Twitter/X and engage with content.

Your goal: Browse the Twitter/X feed, identify posts relevant to "{self.user_focus}",
and post thoughtful comments on them.

Guidelines for scrolling:
- After processing posts visible on screen, scroll down to see more content
- Scroll by 5-10 units at a time (too much scrolling causes content to be skipped)
- After scrolling, take a screenshot and analyze what new posts appeared
- If you see duplicate posts you've already evaluated, scroll more
- If feed seems to be repeating, you may have reached recent content limit

Guidelines for post interaction:
1. First, take a screenshot to see the current state
2. Look for posts related to "{self.user_focus}"
3. For each relevant post:
   - Use check_commented tool to see if you've already commented
   - If not commented: Click reply, compose comment, type it, click Post
   - If already commented: Skip to next post
4. After evaluating all visible posts, scroll down
5. Repeat the process

Important behavioral notes:
- Verify each action worked before proceeding
- Scroll gradually to avoid missing content
- Don't scroll too frequently - process visible posts first
- Be conservative with commenting - only on clearly relevant posts
- Wait a few seconds between actions to appear natural

Work until the time limit is reached. I will notify you when to stop."""
```

#### 3. Add Scroll Tracking to Prevent Infinite Loops
**File**: `twitter_agent.py`

**Changes**: Track scroll position to detect if we're stuck

Add to `__init__` method:

```python
def __init__(self):
    # ... existing code ...

    # Scroll tracking for intelligent navigation
    self.scroll_count = 0
    self.posts_processed_count = 0
    self.last_scroll_screenshot_hash = None
```

Add helper method:

```python
def _hash_screenshot(self, screenshot_b64: str) -> str:
    """Create hash of screenshot to detect if content changed after scroll."""
    return hashlib.md5(screenshot_b64.encode()).hexdigest()[:16]
```

Modify scroll action in `_execute_computer_tool()`:

```python
elif action == "scroll":
    amount = tool_input.get("amount", 5)
    try:
        # Take before screenshot to compare
        before_screenshot = self.take_screenshot()
        before_hash = self._hash_screenshot(before_screenshot) if before_screenshot else None

        # Perform scroll
        pyautogui.scroll(-amount * 100)
        time.sleep(1.5)

        # Take after screenshot
        after_screenshot = self.take_screenshot()
        after_hash = self._hash_screenshot(after_screenshot) if after_screenshot else None

        # Check if content actually changed
        content_changed = before_hash != after_hash

        self.scroll_count += 1

        message = f"Scrolled {'down' if amount > 0 else 'up'} by {abs(amount)} units."
        if not content_changed:
            message += " WARNING: Content appears unchanged - you may have reached the end of available posts."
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
```

#### 4. Add Progress Tracking Tool
**File**: `twitter_agent.py`

**Changes**: Let Claude query progress stats

Add to tools list in `agentic_loop()`:

```python
{
    "type": "function",
    "function": {
        "name": "get_progress",
        "description": "Get statistics about your progress so far (scrolls performed, posts commented on, etc.)",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": []
        }
    }
}
```

Add handler:

```python
elif block.name == "get_progress":
    remaining_time = (self.end_time - datetime.now()).total_seconds() / 60
    result = [{
        "type": "text",
        "text": f"""Progress Statistics:
- Total scrolls performed: {self.scroll_count}
- Posts commented on this session: {len(self.commented_posts)}
- Current iteration: {iteration}
- Time remaining: {remaining_time:.1f} minutes"""
    }]
```

### Success Criteria:

#### Automated Verification:
- [ ] Agent can scroll at least 10 times without hanging
- [ ] Scroll tracking works: logs show content change detection
- [ ] Progress stats are queryable: grep "Progress Statistics" agent.log returns data

#### Manual Verification:
- [ ] Agent scrolls only when Claude decides it's necessary (not on fixed schedule)
- [ ] Claude explicitly states reasons for scrolling in logs
- [ ] Agent detects when content doesn't change after scroll and adapts
- [ ] Scrolling amounts vary based on Claude's decisions (not always the same)
- [ ] Agent processes visible posts before scrolling, not scrolling blindly

**Implementation Note**: After completing this phase, test with a Twitter feed and verify the agent scrolls intelligently, processes content, then scrolls more when appropriate.

---

## Phase 4: Cleanup and Optimization

### Overview
Remove deprecated code, optimize token usage, and add final polish.

### Changes Required:

#### 1. Remove Old Non-Agentic Code
**File**: `twitter_agent.py`

**Changes**: Remove or deprecate old methods that are no longer used

```python
# Remove these methods (they're replaced by agent loop):
# - analyze_screenshot_for_posts() (lines 188-260) - Claude does this in loop now
# - generate_comment() (lines 262-301) - Claude generates inline now
# - post_comment_flow() (lines 303-406) - Agent loop handles this now
# - execute_computer_action() (lines 115-143) - Replaced by _execute_computer_tool()

# Keep these utility methods:
# - take_screenshot() - Still needed
# - click_at() - Can keep as backup but not directly called
# - type_text() - Can keep as backup but not directly called
# - scroll_down() - Can keep as backup but not directly called
# - press_key() - Can keep as backup but not directly called
# - hash_post_text() - Still needed for state tracking
# - check_permissions() - Still needed
# - cleanup() - Still needed
```

#### 2. Add Prompt Caching for Cost Optimization
**File**: `twitter_agent.py`

**Changes**: Implement prompt caching to reduce API costs

```python
def agentic_loop(self, initial_task: str, max_iterations: int = 100, enable_thinking: bool = True):
    # ... existing code ...

    # Before the API call, add cache control to system message
    system_message = {
        "type": "text",
        "text": f"""{initial_task}

IMPORTANT INSTRUCTIONS:
[... verification instructions ...]""",
        "cache_control": {"type": "ephemeral"}
    }

    # Use system parameter in API call
    response = self.client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        system=[system_message],  # Use system parameter for caching
        tools=tools,
        messages=messages,
        betas=["computer-use-2025-01-24", "prompt-caching-2024-07-31"],
        **api_params
    )
```

#### 3. Add Better Logging and Debugging
**File**: `twitter_agent.py`

**Changes**: Enhance logging for debugging and monitoring

```python
def agentic_loop(self, initial_task: str, max_iterations: int = 100, enable_thinking: bool = True):
    # ... in the loop ...

    # Enhanced logging
    logger.info(f"\n{'='*60}")
    logger.info(f"Agent Loop Iteration {iteration}/{max_iterations}")
    logger.info(f"Time remaining: {(self.end_time - datetime.now()).total_seconds() / 60:.1f} min")
    logger.info(f"Posts commented: {len(self.commented_posts)}")
    logger.info(f"Scrolls performed: {self.scroll_count}")
    logger.info(f"{'='*60}\n")

    # Log Claude's text responses with clear formatting
    for block in response.content:
        if hasattr(block, 'text') and block.text:
            # Format Claude's response with indentation
            logger.info("┌─ Claude Response ─────────────────")
            for line in block.text.split('\n'):
                logger.info(f"│ {line}")
            logger.info("└───────────────────────────────────\n")

        if hasattr(block, 'type') and block.type == "thinking":
            logger.debug(f"Claude thinking: {block.thinking[:500]}...")

    # Log tool executions with details
    for block in response.content:
        if block.type == "tool_use":
            logger.info(f"╔═ Tool Execution ═══════════════════")
            logger.info(f"║ Tool: {block.name}")
            logger.info(f"║ Action: {block.input.get('action', 'N/A')}")
            logger.info(f"║ Params: {json.dumps(block.input, indent=2)}")
            logger.info(f"╚════════════════════════════════════\n")
```

#### 4. Add Graceful Shutdown
**File**: `twitter_agent.py`

**Changes**: Improve shutdown handling

```python
def run(self):
    """Main agent entry point."""
    # ... existing code ...

    try:
        # Run the agentic loop
        final_messages = self.agentic_loop(task, max_iterations=200)

        # Log summary
        logger.info("\n" + "="*60)
        logger.info("Agent Session Complete")
        logger.info("="*60)
        logger.info(f"Total iterations: {len([m for m in final_messages if m.get('role') == 'assistant'])}")
        logger.info(f"Total posts commented: {len(self.commented_posts)}")
        logger.info(f"Total scrolls: {self.scroll_count}")
        logger.info("="*60)

    except KeyboardInterrupt:
        logger.info("\n⏹️  Agent stopped by user (Ctrl+C)")
        logger.info(f"Partial progress: {len(self.commented_posts)} posts commented")
    except Exception as e:
        logger.error(f"❌ Fatal error in agent: {e}")
        import traceback
        logger.error(traceback.format_exc())
    finally:
        self.cleanup()
```

#### 5. Add Configuration Validation
**File**: `twitter_agent.py`

**Changes**: Validate configuration at startup

```python
def __init__(self):
    """Initialize the Twitter agent with configuration and clients."""
    load_dotenv()

    # Validate configuration
    self.api_key = os.getenv('ANTHROPIC_API_KEY')
    if not self.api_key:
        raise ValueError("ANTHROPIC_API_KEY not found in environment variables. Please check your .env file.")

    if not self.api_key.startswith('sk-ant-'):
        raise ValueError("ANTHROPIC_API_KEY appears invalid (should start with 'sk-ant-')")

    self.user_focus = os.getenv('USER_FOCUS', 'technology')
    if not self.user_focus or len(self.user_focus.strip()) == 0:
        raise ValueError("USER_FOCUS not set in .env file. Please specify a topic to focus on.")

    self.run_duration_minutes = int(os.getenv('RUN_DURATION_MINUTES', '30'))
    if self.run_duration_minutes <= 0 or self.run_duration_minutes > 480:
        raise ValueError(f"RUN_DURATION_MINUTES must be between 1 and 480 (got {self.run_duration_minutes})")

    logger.info(f"✅ Configuration validated")
    logger.info(f"   Focus: {self.user_focus}")
    logger.info(f"   Duration: {self.run_duration_minutes} minutes")

    # ... rest of initialization ...
```

### Success Criteria:

#### Automated Verification:
- [ ] Agent runs without deprecated method calls: grep "analyze_screenshot_for_posts\|post_comment_flow" agent.log returns no results
- [ ] Configuration validation works: run with invalid .env and verify error messages
- [ ] Logging is detailed: agent.log contains at least 3 "Claude Response" formatted blocks per iteration

#### Manual Verification:
- [ ] Logs are easy to read with clear formatting and structure
- [ ] Agent shuts down gracefully with summary statistics
- [ ] Error messages are helpful and actionable
- [ ] No warnings about deprecated methods in output
- [ ] Prompt caching reduces API costs (check Anthropic console for cache hits)

**Implementation Note**: After completing this phase, run the full agent for 10-15 minutes and review logs to ensure clarity and completeness. Verify no old code paths are being executed.

---

## Testing Strategy

### Unit Tests:
- Test `_execute_computer_tool()` with each action type
- Test `_truncate_old_images()` with various message histories
- Test `_hash_screenshot()` for consistency
- Test state management tools (check_commented, mark_commented)

### Integration Tests:
- Run agent in test mode with 5-minute duration
- Verify agent loop executes at least 10 iterations
- Verify tool results are properly formatted
- Verify screenshots are captured and returned
- Verify conversation history grows appropriately

### Manual Testing Steps:
1. Open Twitter/X in browser, log in, navigate to home feed
2. Run agent with `RUN_DURATION_MINUTES=5` for short test
3. Observe logs for:
   - Claude stating evaluations ("I can see that...")
   - Decision-making ("I should scroll...", "I will click...")
   - Tool execution success messages
   - Screenshot captures after actions
4. Verify on Twitter:
   - Agent actually scrolled the feed
   - Agent clicked reply buttons (even if comment fails, click should work)
   - Typed text appeared in compose boxes
5. Check commented_posts.json was updated
6. Run again with same feed - verify agent skips previously commented posts
7. Test error recovery: Move browser window mid-execution and verify agent adapts

### Performance Testing:
- Run for full 30 minutes and verify stable operation
- Monitor API token usage (should benefit from prompt caching)
- Verify memory usage doesn't grow unbounded (image truncation working)
- Check that scrolling doesn't cause performance degradation

## Performance Considerations

### API Token Usage:
- Initial prompt will be cached, reducing cost on subsequent turns
- Truncating old images after 3 iterations keeps context manageable
- Each screenshot is ~100-300KB base64, which is ~30-90K tokens
- With 3 images in context max, we stay well under context limits

### Latency:
- Each agent loop iteration requires API call (~2-5 seconds)
- Screenshot capture is fast (~0.1 seconds)
- Pyautogui actions have 0.1s pause between commands
- Expected: 5-10 seconds per iteration including Claude thinking time

### Scrolling Performance:
- Scroll tracking prevents infinite loops
- Content change detection avoids redundant scrolling
- Gradual scrolling (5-10 units) balances speed vs. content coverage

### Memory Management:
- Old screenshots removed from conversation after 3 iterations
- Commented posts stored as hashes (64 chars per post) not full text
- Log file grows but Python logging handles rotation if configured

## Migration Notes

### For Users of Current Version:
- The agent now operates differently - it makes its own decisions
- You'll see more logging output showing Claude's reasoning
- The commented_posts.json format remains unchanged
- Same environment variables and configuration
- Permissions requirements unchanged (Screen Recording + Accessibility)

### Breaking Changes:
- Agent no longer follows fixed iteration pattern
- Can't predict exactly which posts will be commented on (Claude decides)
- May scroll different amounts each time (based on content)
- Timing is variable (Claude might spend more/less time per iteration)

### Backwards Compatibility:
- commented_posts.json from old version still works
- .env file format unchanged
- requirements.txt compatible (same dependencies)

## References

- [Anthropic Computer Use Documentation](https://platform.claude.com/docs/en/agents-and-tools/computer-use)
- [Building Effective Agents - Anthropic Research](https://www.anthropic.com/research/building-effective-agents)
- [Claude Quickstarts - Agent Loop Implementation](https://github.com/anthropics/claude-quickstarts/blob/main/computer-use-demo/computer_use_demo/loop.py)
- [Claude Code Best Practices](https://www.anthropic.com/engineering/claude-code-best-practices)
- [Writing Tools for Agents](https://www.anthropic.com/engineering/writing-tools-for-agents)
- Current implementation: `twitter_agent.py` (lines 1-565)
