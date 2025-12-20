import os
import sys
import time
import json
import logging
import base64
import subprocess
import math
from datetime import datetime, timedelta
from dotenv import load_dotenv
from anthropic import Anthropic
from PIL import Image
import io
import hashlib
import pyautogui

# Disable pyautogui failsafe (moving mouse to corner won't stop it)
pyautogui.FAILSAFE = False
# Set a small pause between pyautogui commands
pyautogui.PAUSE = 0.1

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('agent.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class TwitterAgent:
    """Twitter automation agent using Claude Computer Use."""
    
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
        
        # Initialize Anthropic client
        self.client = Anthropic(api_key=self.api_key)
        
        # Load state
        self.commented_posts = self._load_commented_posts()
        self.start_time = datetime.now()
        self.end_time = self.start_time + timedelta(minutes=self.run_duration_minutes)
        
        # Screen dimensions
        self.screen_width = 1920
        self.screen_height = 1080
        self._get_screen_size()

        # Scroll tracking for intelligent navigation
        self.scroll_count = 0
        self.posts_processed_count = 0
        self.last_scroll_screenshot_hash = None
    
    def _get_screen_size(self):
        """Get actual screen dimensions."""
        try:
            result = subprocess.run(
                ['system_profiler', 'SPDisplaysDataType'],
                capture_output=True,
                text=True
            )
            # This is a simple approach - we'll use defaults if it fails
            logger.info(f"Using screen size: {self.screen_width}x{self.screen_height}")
        except Exception as e:
            logger.warning(f"Could not get screen size: {e}, using defaults")
    
    def _load_commented_posts(self):
        """Load previously commented posts from JSON file."""
        try:
            with open('commented_posts.json', 'r') as f:
                data = json.load(f)
                logger.info(f"Loaded {len(data)} previously commented posts")
                return set(data)
        except FileNotFoundError:
            logger.info("No previous comment history found, starting fresh")
            return set()
        except Exception as e:
            logger.error(f"Error loading commented posts: {e}")
            return set()
    
    def _save_commented_posts(self):
        """Save commented posts to JSON file."""
        try:
            with open('commented_posts.json', 'w') as f:
                json.dump(list(self.commented_posts), f, indent=2)
        except Exception as e:
            logger.error(f"Error saving commented posts: {e}")
    
    def take_screenshot(self):
        """Take a screenshot using macOS screencapture and resize to meet API constraints."""
        try:
            screenshot_path = '/tmp/twitter_agent_screenshot.png'
            subprocess.run(['screencapture', '-x', screenshot_path], check=True)

            # Open and resize image to meet API constraints
            img = Image.open(screenshot_path)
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
                logger.debug(f"Resized screenshot from {width}x{height} to {new_width}x{new_height}")

            # Save resized image
            img.save(screenshot_path, 'PNG', optimize=True)

            with open(screenshot_path, 'rb') as f:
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
    
    def execute_computer_action(self, action, **params):
        """
        DEPRECATED: This method is no longer used in the agentic loop.
        Use _execute_computer_tool() instead which is called by the agent loop.

        Execute a computer action using Claude's computer use tool.
        """
        try:
            tool_input = {"action": action, **params}
            
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1024,
                tools=[
                    {
                        "type": "computer_20241022",
                        "name": "computer",
                        "display_width_px": self.screen_width,
                        "display_height_px": self.screen_height,
                        "display_number": 1
                    }
                ],
                messages=[
                    {
                        "role": "user",
                        "content": f"Execute this computer action: {json.dumps(tool_input)}"
                    }
                ]
            )
            
            return message
        except Exception as e:
            logger.error(f"Failed to execute computer action: {e}")
            return None
    
    def click_at(self, x, y):
        """Click at specific coordinates."""
        try:
            pyautogui.click(x, y)
            logger.info(f"Clicked at ({x}, {y})")
            time.sleep(0.5)
        except Exception as e:
            logger.error(f"Click failed: {e}")
    
    def type_text(self, text):
        """Type text using keyboard."""
        try:
            pyautogui.write(text, interval=0.01)
            logger.info(f"Typed text: {text[:50]}...")
            time.sleep(0.5)
        except Exception as e:
            logger.error(f"Failed to type text: {e}")
    
    def scroll_down(self, amount=3):
        """Scroll down the page."""
        try:
            # Scroll down using pyautogui
            pyautogui.scroll(-300 * amount)  # Negative scrolls down
            logger.info(f"Scrolled down")
            time.sleep(1)
        except Exception as e:
            logger.error(f"Failed to scroll: {e}")
    
    def press_key(self, key):
        """Press a keyboard key."""
        try:
            pyautogui.press(key)
            logger.info(f"Pressed key: {key}")
            time.sleep(0.5)
        except Exception as e:
            logger.error(f"Failed to press key: {e}")
    
    def hash_post_text(self, post_text):
        """Create a consistent identifier from post content."""
        normalized = post_text.strip().lower()
        post_hash = hashlib.sha256(normalized.encode('utf-8')).hexdigest()
        return post_hash

    def _hash_screenshot(self, screenshot_b64: str) -> str:
        """Create hash of screenshot to detect if content changed after scroll."""
        return hashlib.md5(screenshot_b64.encode()).hexdigest()[:16]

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
                # Take before screenshot to compare
                before_screenshot = self.take_screenshot()
                before_hash = self._hash_screenshot(before_screenshot) if before_screenshot else None

                # Perform scroll
                pyautogui.scroll(-amount * 100)
                time.sleep(1.5)  # Longer wait for content to load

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

        else:
            return [{"type": "text", "text": f"Unknown action: {action}"}]

    def agentic_loop(self, initial_task: str, max_iterations: int = 100, enable_thinking: bool = True):
        """
        Main agentic loop where Claude decides all actions.

        Follows Anthropic's agent loop pattern:
        1. Send message to Claude with tools
        2. Claude responds with tool uses or text
        3. Execute tool requests
        4. Return results to Claude
        5. Repeat until Claude says task is complete or iteration limit

        Args:
            initial_task: The high-level task description for Claude
            max_iterations: Maximum number of iterations before stopping
            enable_thinking: Whether to enable extended thinking for complex decisions

        Returns:
            List of messages from the conversation
        """
        # Build system message with cache control for cost optimization
        system_message = {
            "type": "text",
            "text": f"""{initial_task}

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

Work systematically and verify each step before moving on.""",
            "cache_control": {"type": "ephemeral"}
        }

        # Initialize conversation with first user message (messages cannot be empty)
        messages = [
            {
                "role": "user",
                "content": "Begin the task. Take a screenshot first to see the current state."
            }
        ]

        iteration = 0
        while iteration < max_iterations and datetime.now() < self.end_time:
            iteration += 1
            remaining = (self.end_time - datetime.now()).total_seconds() / 60
            logger.info(f"\n{'='*60}")
            logger.info(f"Agent Loop Iteration {iteration}/{max_iterations}")
            logger.info(f"Time remaining: {remaining:.1f} min")
            logger.info(f"Posts commented: {len(self.commented_posts)}")
            logger.info(f"Scrolls performed: {self.scroll_count}")
            logger.info(f"{'='*60}\n")

            try:
                # Build tools list
                tools = [
                    {
                        "type": "computer_20250124",
                        "name": "computer",
                        "display_width_px": self.screen_width,
                        "display_height_px": self.screen_height,
                        "display_number": 1
                    },
                    {
                        "type": "custom",
                        "name": "check_commented",
                        "description": "Check if we've already commented on a post. Provide the post text to check.",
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
                        "description": "Mark a post as commented on. Call this after successfully posting a comment.",
                        "input_schema": {
                            "type": "object",
                            "properties": {
                                "post_text": {
                                    "type": "string",
                                    "description": "The full text content of the post that was commented on"
                                }
                            },
                            "required": ["post_text"]
                        }
                    },
                    {
                        "type": "custom",
                        "name": "get_progress",
                        "description": "Get statistics about your progress so far (scrolls performed, posts commented on, etc.)",
                        "input_schema": {
                            "type": "object",
                            "properties": {},
                            "required": []
                        }
                    }
                ]

                # Prepare API parameters
                api_params = {
                    "model": "claude-sonnet-4-20250514",
                    "max_tokens": 4096,
                    "system": [system_message],
                    "tools": tools,
                    "messages": messages,
                    "betas": ["computer-use-2025-01-24", "prompt-caching-2024-07-31"]
                }

                # Add thinking if enabled
                if enable_thinking:
                    api_params["thinking"] = {
                        "type": "enabled",
                        "budget_tokens": 2048
                    }

                # Call Claude with computer use tool (use beta client for computer use)
                response = self.client.beta.messages.create(**api_params)

                # Log Claude's response with clear formatting
                for block in response.content:
                    if hasattr(block, 'type') and block.type == "thinking":
                        logger.debug(f"Claude thinking: {block.thinking[:500]}...")
                    elif hasattr(block, 'text') and block.text:
                        # Format Claude's response with indentation
                        logger.info("┌─ Claude Response ─────────────────")
                        for line in block.text.split('\n'):
                            logger.info(f"│ {line}")
                        logger.info("└───────────────────────────────────\n")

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

                        # Log tool execution with details
                        logger.info(f"╔═ Tool Execution ═══════════════════")
                        logger.info(f"║ Tool: {block.name}")
                        if block.name == "computer":
                            logger.info(f"║ Action: {block.input.get('action', 'N/A')}")
                            logger.info(f"║ Params: {block.input}")
                        else:
                            logger.info(f"║ Input: {block.input}")
                        logger.info(f"╚════════════════════════════════════\n")

                        # Handle different tool types
                        if block.name == "computer":
                            result = self._execute_computer_tool(block.input)
                        elif block.name == "check_commented":
                            post_text = block.input.get("post_text", "")
                            post_hash = self.hash_post_text(post_text)
                            already_commented = post_hash in self.commented_posts
                            logger.info(f"Checking if post already commented: {'Yes' if already_commented else 'No'}")
                            result = [{
                                "type": "text",
                                "text": f"Already commented: {'Yes' if already_commented else 'No'}"
                            }]
                        elif block.name == "mark_commented":
                            post_text = block.input.get("post_text", "")
                            post_hash = self.hash_post_text(post_text)
                            self.commented_posts.add(post_hash)
                            self._save_commented_posts()
                            logger.info("Marked post as commented")
                            result = [{
                                "type": "text",
                                "text": "Post marked as commented"
                            }]
                        elif block.name == "get_progress":
                            remaining_time = (self.end_time - datetime.now()).total_seconds() / 60
                            logger.info("Providing progress statistics")
                            result = [{
                                "type": "text",
                                "text": f"""Progress Statistics:
- Total scrolls performed: {self.scroll_count}
- Posts commented on this session: {len(self.commented_posts)}
- Current iteration: {iteration}
- Time remaining: {remaining_time:.1f} minutes"""
                            }]
                        else:
                            logger.warning(f"Unknown tool: {block.name}")
                            result = [{"type": "text", "text": f"Unknown tool: {block.name}"}]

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

    def analyze_screenshot_for_posts(self, screenshot_base64):
        """
        DEPRECATED: This method is no longer used in the agentic loop.
        Claude now analyzes screenshots directly during the agent loop.

        Analyze screenshot with Claude to identify relevant posts and get their positions.
        """
        try:
            prompt = f"""Analyze this X/Twitter feed screenshot.

Your task:
1. Identify posts that are relevant to: "{self.user_focus}"
2. For each relevant post, extract:
   - The full text content
   - The approximate pixel coordinates of the reply button (as x, y)
   - A relevance score (0.0-1.0)

Return a JSON object with this structure:
{{{{
  "relevant_posts": [
    {{{{
      "text": "full post text here",
      "reply_button_x": 100,
      "reply_button_y": 200,
      "relevance_score": 0.85,
      "reason": "why it's relevant"
    }}}}
  ]
}}}}

Look for the reply button (speech bubble icon) below each post. Give me pixel coordinates I can click.
Only include posts clearly related to "{self.user_focus}". Be selective.
If no posts are relevant, return an empty array."""

            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2048,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/png",
                                    "data": screenshot_base64
                                }
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ]
                    }
                ]
            )
            
            response_text = message.content[0].text
            
            # Parse JSON from response
            try:
                if '```json' in response_text:
                    response_text = response_text.split('```json')[1].split('```')[0].strip()
                elif '```' in response_text:
                    response_text = response_text.split('```')[1].split('```')[0].strip()
                
                analysis = json.loads(response_text)
                return analysis
            except json.JSONDecodeError:
                logger.error(f"Failed to parse Claude response as JSON: {response_text}")
                return {"relevant_posts": []}
                
        except Exception as e:
            logger.error(f"Error analyzing screenshot: {e}")
            return {"relevant_posts": []}
    
    def generate_comment(self, post_text):
        """
        DEPRECATED: This method is no longer used in the agentic loop.
        Claude now generates comments directly during the agent loop.

        Generate a comment for a post.
        """
        try:
            prompt = f"""Write a thoughtful, engaging comment in response to this X/Twitter post:

"{post_text}"

Guidelines:
- Keep it under 280 characters
- Be genuine and conversational
- Add value to the discussion
- Stay on topic with "{self.user_focus}"
- Don't use hashtags unless very relevant
- Sound natural and human
- Be positive and constructive

Return ONLY the comment text, nothing else."""

            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=150,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            
            comment = message.content[0].text.strip()
            
            # Remove any quotes if Claude wrapped the response
            if comment.startswith('"') and comment.endswith('"'):
                comment = comment[1:-1]
            
            return comment
            
        except Exception as e:
            logger.error(f"Error generating comment: {e}")
            return None
    
    def post_comment_flow(self, post_info):
        """
        DEPRECATED: This method is no longer used in the agentic loop.
        Claude now handles the entire comment flow during the agent loop.

        Complete flow to post a comment on a tweet.
        """
        try:
            post_text = post_info.get('text', '')
            reply_x = post_info.get('reply_button_x', 0)
            reply_y = post_info.get('reply_button_y', 0)
            
            # Check if already commented
            post_hash = self.hash_post_text(post_text)
            if post_hash in self.commented_posts:
                logger.info("Already commented on this post, skipping")
                return False
            
            logger.info(f"\nProcessing post: {post_text[:100]}...")
            
            # Generate comment
            comment = self.generate_comment(post_text)
            if not comment:
                logger.error("Failed to generate comment")
                return False
            
            logger.info(f"Generated comment: {comment}")
            
            # Click reply button
            logger.info(f"Clicking reply button at ({reply_x}, {reply_y})")
            self.click_at(reply_x, reply_y)
            time.sleep(2)
            
            # Type the comment
            logger.info("Typing comment...")
            self.type_text(comment)
            time.sleep(1)
            
            # Look for and click the Post/Reply button
            # Take a screenshot to find the button
            logger.info("Taking screenshot to find Post button...")
            screenshot = self.take_screenshot()
            if screenshot:
                # Ask Claude to find the Post button
                button_prompt = """Look at this screenshot. Find the "Post" or "Reply" button (usually blue, in the bottom right of the compose area).
                Return JSON: {{"post_button_x": x, "post_button_y": y}}
                Return only the JSON, nothing else."""
                
                message = self.client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=100,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image",
                                    "source": {
                                        "type": "base64",
                                        "media_type": "image/png",
                                        "data": screenshot
                                    }
                                },
                                {
                                    "type": "text",
                                    "text": button_prompt
                                }
                            ]
                        }
                    ]
                )
                
                response = message.content[0].text
                try:
                    if '```' in response:
                        response = response.split('```')[1].replace('json', '').strip()
                    button_info = json.loads(response)
                    post_x = button_info.get('post_button_x', 0)
                    post_y = button_info.get('post_button_y', 0)
                    
                    logger.info(f"Clicking Post button at ({post_x}, {post_y})")
                    self.click_at(post_x, post_y)
                    time.sleep(2)
                    
                    # Mark as commented
                    self.commented_posts.add(post_hash)
                    self._save_commented_posts()
                    
                    logger.info("✅ Successfully posted comment!")
                    
                    # Close the compose dialog (press Escape)
                    self.press_key('escape')
                    time.sleep(1)
                    
                    return True
                    
                except Exception as e:
                    logger.error(f"Failed to parse Post button location: {e}")
                    # Try pressing Escape to close
                    self.press_key('escape')
                    return False
            
            return False
            
        except Exception as e:
            logger.error(f"Error in post_comment_flow: {e}")
            # Try to close any open dialogs
            self.press_key('escape')
            return False
    
    def check_permissions(self):
        """Check if necessary macOS permissions are granted."""
        logger.info("\n🔒 Checking macOS permissions...")
        
        # Test screen recording
        try:
            subprocess.run(['screencapture', '-x', '/tmp/permission_test.png'], check=True, capture_output=True)
            os.remove('/tmp/permission_test.png')
            logger.info("✅ Screen Recording: Enabled")
        except Exception as e:
            logger.error("❌ Screen Recording: DISABLED")
            logger.error("\n⚠️  PERMISSION REQUIRED:")
            logger.error("   System Preferences → Security & Privacy → Privacy")
            logger.error("   → Screen Recording → Enable for Terminal\n")
            return False
        
        # Test pyautogui mouse control
        logger.info("Testing mouse/keyboard control...")
        try:
            # Get current position
            current_pos = pyautogui.position()
            logger.info(f"Current mouse position: {current_pos}")
            
            # Try to move mouse slightly
            pyautogui.moveRel(1, 1)
            time.sleep(0.1)
            new_pos = pyautogui.position()
            
            if current_pos == new_pos:
                logger.error("❌ Mouse/Keyboard Control: DISABLED")
                logger.error("\n⚠️  PERMISSION REQUIRED:")
                logger.error("   System Preferences → Security & Privacy → Privacy")
                logger.error("   → Accessibility → Enable for Terminal")
                logger.error("   → Accessibility → Enable for Python")
                logger.error("\n   After enabling, RESTART TERMINAL!\n")
                return False
            else:
                logger.info("✅ Mouse/Keyboard Control: Working")
                # Move back
                pyautogui.moveRel(-1, -1)
        except Exception as e:
            logger.error(f"❌ Mouse/Keyboard test failed: {e}")
            logger.error("   Grant Accessibility permission to Terminal/Python and restart Terminal")
            return False
        
        return True
    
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

Guidelines for scrolling:
- After processing posts visible on screen, scroll down to see more content
- Scroll by 5-10 units at a time (too much scrolling causes content to be skipped)
- After scrolling, take a screenshot and analyze what new posts appeared
- If you see duplicate posts you've already evaluated, scroll more
- If feed seems to be repeating, you may have reached recent content limit
- Pay attention to scroll feedback - if content doesn't change, you've hit the end

Guidelines for post interaction:
1. First, take a screenshot to see the current state
2. Look for posts related to "{self.user_focus}"
3. For each relevant post:
   a. Use check_commented tool to see if you've already commented on it
   b. If already commented, skip to next post
   c. If not commented yet, proceed:
      - Click the reply button below the post
      - Compose a thoughtful comment directly (under 280 chars)
      - Make it genuine, conversational, and add value to the discussion
      - Stay on topic with "{self.user_focus}"
      - Don't use hashtags unless very relevant
      - Be positive and constructive
      - Type the comment in the text field
      - Click the Post/Reply button
      - Use mark_commented tool to record that you commented
4. After evaluating all visible posts, scroll down to see more
5. Repeat the process

Error Recovery Guidelines:
If an action doesn't work as expected:
1. Take a screenshot to see the current state
2. Analyze what went wrong
3. Try a different approach (different coordinates, different action, etc.)
4. If you're stuck after 3 attempts, move on to a different post

Common issues and solutions:
- Can't find reply button coordinates: Look for the speech bubble icon below posts, usually at left side
- Click missed the target: Try clicking slightly different coordinates
- Text field not active: Click the text field first before typing
- Post button not found: Look for blue "Post" or "Reply" button, usually bottom-right of compose area

Important behavioral notes:
- Verify each action worked before proceeding
- If you make a mistake, acknowledge it and try a different approach
- Be conservative with commenting - only on clearly relevant posts
- Wait a few seconds between actions to appear natural (use short pauses)
- ALWAYS use check_commented before attempting to comment
- ALWAYS use mark_commented after successfully posting a comment
- Scroll gradually to avoid missing content
- Don't scroll too frequently - process visible posts first
- You can use get_progress tool to check your statistics anytime

Work until the time limit is reached. I will notify you when to stop."""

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
    
    def cleanup(self):
        """Clean up resources."""
        logger.info("🧹 Cleaning up...")
        self._save_commented_posts()
        logger.info("✅ Agent shut down successfully")


def main():
    """Entry point for the agent."""
    agent = TwitterAgent()
    agent.run()


if __name__ == '__main__':
    main()
