"""Main Twitter agent implementation."""

import logging
import time
from datetime import datetime, timedelta

from anthropic import Anthropic

from .config import AgentConfig
from .state import CommentedPostsState
from .permissions import check_permissions
from .computer import execute_computer_tool
from .tools import get_tools, BETA_FLAGS, DEFAULT_MODEL
from .reply_generator import generate_reply as generate_reply_text

logger = logging.getLogger(__name__)


class TwitterAgent:
    """Twitter automation agent using Claude Computer Use."""

    def __init__(self):
        """Initialize the Twitter agent with configuration and clients."""
        self.config = AgentConfig()

        # Initialize Anthropic client
        self.client = Anthropic(api_key=self.config.api_key)

        # Load state
        self.state = CommentedPostsState()
        self.start_time = datetime.now()
        self.end_time = self.start_time + timedelta(
            minutes=self.config.run_duration_minutes
        )

        # Scroll tracking for intelligent navigation
        self.scroll_count = 0
        self.posts_processed_count = 0
        self.last_scroll_screenshot_hash = None

        # Actions cache for storing UI element locations
        self.actions_cache = {}

        # For backwards compatibility with tests
        self.commented_posts = self.state.commented_posts

    @property
    def screen_width(self) -> int:
        """Get screen width from config."""
        return self.config.screen_width

    @property
    def screen_height(self) -> int:
        """Get screen height from config."""
        return self.config.screen_height

    @property
    def user_focus(self) -> str:
        """Get user focus from config."""
        return self.config.user_focus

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
                                        if (
                                            isinstance(item, dict)
                                            and item.get("type") == "image"
                                        ):
                                            image_count += 1
                                            if image_count > keep_recent:
                                                # Replace with text placeholder
                                                item["type"] = "text"
                                                item["text"] = (
                                                    "[Previous screenshot removed "
                                                    "to save tokens]"
                                                )
                                                if "source" in item:
                                                    del item["source"]

        return messages

    def agentic_loop(
        self,
        initial_task: str,
        max_iterations: int = 100,
        enable_thinking: bool = True
    ) -> list:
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

        # Initialize conversation with first user message
        messages = [
            {
                "role": "user",
                "content": "Begin the task. Take a screenshot first to see the current state."
            }
        ]

        # Scroll counter for computer tool
        scroll_counter = {'count': self.scroll_count}

        iteration = 0
        while iteration < max_iterations and datetime.now() < self.end_time:
            iteration += 1
            remaining = (self.end_time - datetime.now()).total_seconds() / 60
            logger.info(f"\n{'='*60}")
            logger.info(f"Agent Loop Iteration {iteration}/{max_iterations}")
            logger.info(f"Time remaining: {remaining:.1f} min")
            logger.info(f"Posts commented: {len(self.state)}")
            logger.info(f"Scrolls performed: {scroll_counter['count']}")
            logger.info(f"{'='*60}\n")

            try:
                # Build tools list
                tools = get_tools(self.screen_width, self.screen_height)

                # Prepare API parameters
                api_params = {
                    "model": DEFAULT_MODEL,
                    "max_tokens": 4096,
                    "system": [system_message],
                    "tools": tools,
                    "messages": messages,
                    "betas": BETA_FLAGS
                }

                # Add thinking if enabled
                if enable_thinking:
                    api_params["thinking"] = {
                        "type": "enabled",
                        "budget_tokens": 2048
                    }

                # Call Claude with computer use tool
                response = self.client.beta.messages.create(**api_params)

                # Log Claude's response with clear formatting
                logger.info("-" * 40)
                logger.info("CLAUDE OUTPUT:")
                logger.info("-" * 40)
                for block in response.content:
                    if hasattr(block, 'type') and block.type == "thinking":
                        logger.info("[THINKING]")
                        for line in block.thinking.split('\n'):
                            logger.info(f"  | {line}")
                    elif hasattr(block, 'type') and block.type == "tool_use":
                        logger.info(f"[TOOL_USE] {block.name}")
                        logger.info(f"  Input: {block.input}")
                    elif hasattr(block, 'text') and block.text:
                        logger.info("[TEXT RESPONSE]")
                        for line in block.text.split('\n'):
                            logger.info(f"  {line}")
                logger.info("-" * 40)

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
                        logger.info(f"Tool Execution: {block.name}")
                        if block.name == "computer":
                            logger.info(f"  Action: {block.input.get('action', 'N/A')}")
                            logger.info(f"  Params: {block.input}")
                        else:
                            logger.info(f"  Input: {block.input}")

                        # Handle different tool types
                        if block.name == "computer":
                            result = execute_computer_tool(block.input, scroll_counter, self.actions_cache)
                        elif block.name == "check_commented":
                            post_text = block.input.get("post_text", "")
                            already_commented = self.state.has_commented(post_text)
                            logger.info(
                                f"Checking if post already commented: "
                                f"{'Yes' if already_commented else 'No'}"
                            )
                            result = [{
                                "type": "text",
                                "text": (
                                    f"Already commented: "
                                    f"{'Yes' if already_commented else 'No'}"
                                )
                            }]
                        elif block.name == "mark_commented":
                            post_text = block.input.get("post_text", "")
                            self.state.mark_commented(post_text)
                            logger.info("Marked post as commented")
                            result = [{
                                "type": "text",
                                "text": "Post marked as commented"
                            }]
                        elif block.name == "get_progress":
                            remaining_time = (
                                (self.end_time - datetime.now()).total_seconds() / 60
                            )
                            logger.info("Providing progress statistics")
                            result = [{
                                "type": "text",
                                "text": f"""Progress Statistics:
- Total scrolls performed: {scroll_counter['count']}
- Posts commented on this session: {len(self.state)}
- Current iteration: {iteration}
- Time remaining: {remaining_time:.1f} minutes"""
                            }]
                        elif block.name == "cache_action":
                            action_name = block.input.get("action_name", "")
                            x = block.input.get("x", 0)
                            y = block.input.get("y", 0)
                            if action_name:
                                self.actions_cache[action_name] = (x, y)
                                logger.info(f"Cached action '{action_name}' at ({x}, {y})")
                                result = [{
                                    "type": "text",
                                    "text": f"Cached '{action_name}' at ({x}, {y}). Use use_cached_action to click it."
                                }]
                            else:
                                result = [{
                                    "type": "text",
                                    "text": "Error: action_name is required"
                                }]
                        elif block.name == "use_cached_action":
                            from .screenshot import take_screenshot
                            action_name = block.input.get("action_name", "")
                            if action_name in self.actions_cache:
                                x, y = self.actions_cache[action_name]
                                try:
                                    import pyautogui
                                    pyautogui.click(x, y)
                                    time.sleep(0.5)
                                    logger.info(f"Clicked cached '{action_name}' at ({x}, {y})")
                                    screenshot_b64 = take_screenshot()
                                    result = [
                                        {"type": "text", "text": f"Clicked cached '{action_name}' at ({x}, {y}). Verify the screenshot - if wrong location, recache with correct coordinates."},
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
                                    result = [{"type": "text", "text": f"Click cached failed: {e}"}]
                            else:
                                available = list(self.actions_cache.keys()) if self.actions_cache else []
                                result = [{
                                    "type": "text",
                                    "text": f"No cached location for '{action_name}'. Available: {available}. Use cache_action to store it first."
                                }]
                        elif block.name == "list_cached_actions":
                            if self.actions_cache:
                                cached_list = [f"  - {name}: ({x}, {y})" for name, (x, y) in self.actions_cache.items()]
                                logger.info(f"Cached actions: {self.actions_cache}")
                                result = [{
                                    "type": "text",
                                    "text": "Cached action locations:\n" + "\n".join(cached_list)
                                }]
                            else:
                                result = [{
                                    "type": "text",
                                    "text": "No cached actions yet. Use cache_action to store UI element locations."
                                }]
                        elif block.name == "generate_reply":
                            post_text = block.input.get("post_text", "")
                            try:
                                generated_reply = generate_reply_text(post_text, self.user_focus)
                                logger.info(f"Generated reply: {generated_reply}")
                                result = [{
                                    "type": "text",
                                    "text": f"Generated reply:\n{generated_reply}\n\nUse the computer tool to type this reply in the text field."
                                }]
                            except Exception as e:
                                logger.error(f"Failed to generate reply: {e}")
                                result = [{
                                    "type": "text",
                                    "text": f"Failed to generate reply: {e}. Please compose a reply manually."
                                }]
                        else:
                            logger.warning(f"Unknown tool: {block.name}")
                            result = [{
                                "type": "text",
                                "text": f"Unknown tool: {block.name}"
                            }]

                        # Log tool result
                        logger.info(f"[TOOL_RESULT] {block.name}")
                        for item in result:
                            if item.get("type") == "text":
                                logger.info(f"  Result: {item.get('text', '')[:200]}")
                            elif item.get("type") == "image":
                                logger.info("  Result: [screenshot captured]")

                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result
                        })

                # Update scroll count from counter
                self.scroll_count = scroll_counter['count']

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

    def run(self) -> None:
        """Main agent entry point."""
        logger.info("\n" + "=" * 60)
        logger.info("Agentic Twitter Computer Use Agent Starting")
        logger.info("=" * 60)

        # Check permissions first
        if not check_permissions():
            logger.error(
                "\nMissing required permissions. Please enable them and try again."
            )
            return

        logger.info("\nIMPORTANT: Make sure Chrome is open and showing X/Twitter feed!")
        logger.info("The agent will start in 5 seconds...\n")

        time.sleep(5)

        try:
            # Define the high-level task
            task = self._build_task_prompt()

            # Run the agentic loop
            final_messages = self.agentic_loop(task, max_iterations=200)

            # Log summary
            logger.info("\n" + "=" * 60)
            logger.info("Agent Session Complete")
            logger.info("=" * 60)
            logger.info(
                f"Total iterations: "
                f"{len([m for m in final_messages if m.get('role') == 'assistant'])}"
            )
            logger.info(f"Total posts commented: {len(self.state)}")
            logger.info(f"Total scrolls: {self.scroll_count}")
            logger.info("=" * 60)

        except KeyboardInterrupt:
            logger.info("\nAgent stopped by user (Ctrl+C)")
            logger.info(f"Partial progress: {len(self.state)} posts commented")
        except Exception as e:
            logger.error(f"Fatal error in agent: {e}")
            import traceback
            logger.error(traceback.format_exc())
        finally:
            self.cleanup()

    def _build_task_prompt(self) -> str:
        """Build the task prompt for the agent."""
        return f"""You are controlling a macOS computer to browse Twitter/X and engage with content.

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
   c. If not commented yet, YOU MUST proceed with these steps:
      - Click the reply icon (speech bubble) BELOW the post text
      - Call generate_reply tool with the post text to get a reply
      - Use computer type action with the generated reply
      - Call mark_commented tool to record that you commented
4. After evaluating all visible posts, scroll down to see more
5. Repeat the process

MANDATORY: After check_commented returns "No", you MUST immediately:
1. Click the reply icon
2. Call generate_reply
3. Type the reply
4. Call mark_commented
Do NOT skip these steps or move to the next iteration without completing them.

Error Recovery Guidelines:
If an action doesn't work as expected:
1. Take a screenshot to see the current state
2. Analyze what went wrong
3. Try a different approach (different coordinates, different action, etc.)
4. If you're stuck after 3 attempts, move on to a different post

CRITICAL - Clicking on posts vs profiles:
- DO NOT click on profile pictures (circular images on the left side of posts)
- DO NOT click on usernames/handles (text like "@username" near the top of posts)
- Clicking on profiles will navigate away from the feed - AVOID THIS
- To reply to a post, click the REPLY/COMMENT ICON (speech bubble) which is BELOW the post text
- The reply icon is in the row of action icons (reply, retweet, like, share) under each post
- The reply icon is typically the LEFTMOST icon in that row, looks like a speech bubble

Twitter/X post layout (top to bottom):
1. Profile picture (LEFT) + Username + Handle + Time (TOP) - DO NOT CLICK HERE
2. Post text content (MIDDLE AREA) - Safe to read, but click reply icon instead
3. Media/images if any
4. Action icons row: [Reply bubble] [Retweet] [Like heart] [Share] - CLICK REPLY BUBBLE HERE

Common issues and solutions:
- Accidentally clicking profiles: The profile pic is on the LEFT side - click MORE TO THE RIGHT and BELOW
- Can't find reply button: Look for speech bubble icon in the action row BELOW the post text
- Click missed the target: The reply icon is small - aim for its center carefully
- Text field not active: Click directly in the text field area before typing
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

RECOVERY - If you accidentally navigate to a profile page:
- You will see a profile header with large profile picture, bio, follower counts
- Use the browser back button OR click the left arrow (back arrow) at the top left
- Cache the back button location using cache_action for quick recovery next time
- After returning to feed, take a screenshot to confirm you're back
- Resume from where you left off

Coordinate calibration tips:
- Twitter/X posts have profile pics ~50px from left edge
- The reply icon is usually ~80-120px from left edge, in the action row
- Action row is typically 30-50px below the last line of post text
- When in doubt, aim for the CENTER-RIGHT of the post area, not the left side
- If clicks keep hitting profiles, shift your x-coordinate RIGHT by 50-100px

Work until the time limit is reached. I will notify you when to stop."""

    def cleanup(self) -> None:
        """Clean up resources."""
        logger.info("Cleaning up...")
        self.state.save()
        logger.info("Agent shut down successfully")

    # Backwards compatibility methods

    def hash_post_text(self, post_text: str) -> str:
        """Create a consistent identifier from post content."""
        return CommentedPostsState.hash_post_text(post_text)

    def _load_commented_posts(self) -> set:
        """Load previously commented posts from JSON file."""
        return self.state.commented_posts

    def _save_commented_posts(self) -> None:
        """Save commented posts to JSON file."""
        self.state.save()
