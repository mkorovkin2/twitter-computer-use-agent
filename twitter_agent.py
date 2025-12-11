import os
import sys
import time
import json
import logging
import base64
import subprocess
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
        
        # Load configuration
        self.api_key = os.getenv('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")
        
        self.user_focus = os.getenv('USER_FOCUS', 'technology')
        self.run_duration_minutes = int(os.getenv('RUN_DURATION_MINUTES', '30'))
        
        logger.info(f"Agent configured with focus: {self.user_focus}")
        logger.info(f"Will run for {self.run_duration_minutes} minutes")
        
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
        """Take a screenshot using macOS screencapture."""
        try:
            screenshot_path = '/tmp/twitter_agent_screenshot.png'
            subprocess.run(['screencapture', '-x', screenshot_path], check=True)
            
            with open(screenshot_path, 'rb') as f:
                screenshot_data = f.read()
            
            # Convert to base64
            screenshot_base64 = base64.b64encode(screenshot_data).decode('utf-8')
            return screenshot_base64
        except Exception as e:
            logger.error(f"Failed to take screenshot: {e}")
            return None
    
    def execute_computer_action(self, action, **params):
        """Execute a computer action using Claude's computer use tool."""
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
    
    def analyze_screenshot_for_posts(self, screenshot_base64):
        """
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
        """Generate a comment for a post."""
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
        """Complete flow to post a comment on a tweet."""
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
        """Main agent loop."""
        logger.info("\n" + "="*60)
        logger.info("Twitter Computer Use Agent Starting")
        logger.info("="*60)
        
        # Check permissions first
        if not self.check_permissions():
            logger.error("\n❌ Missing required permissions. Please enable them and try again.")
            return
        
        logger.info("\n⚠️  IMPORTANT: Make sure Chrome is open and showing X/Twitter feed!")
        logger.info("⚠️  The agent will start in 5 seconds...\n")
        
        time.sleep(5)
        
        try:
            iteration = 0
            
            while datetime.now() < self.end_time:
                iteration += 1
                remaining = (self.end_time - datetime.now()).total_seconds() / 60
                logger.info(f"\n{'='*60}")
                logger.info(f"Iteration {iteration} - {remaining:.1f} minutes remaining")
                logger.info(f"{'='*60}\n")
                
                try:
                    # Take screenshot
                    logger.info("📸 Taking screenshot...")
                    screenshot = self.take_screenshot()
                    
                    if not screenshot:
                        logger.error("Failed to take screenshot, scrolling and continuing")
                        self.scroll_down()
                        time.sleep(3)
                        continue
                    
                    # Analyze with Claude
                    logger.info("🔍 Analyzing feed with Claude...")
                    analysis = self.analyze_screenshot_for_posts(screenshot)
                    relevant_posts = analysis.get('relevant_posts', [])
                    
                    logger.info(f"Found {len(relevant_posts)} relevant posts")
                    
                    # Process relevant posts
                    for post_info in relevant_posts:
                        relevance = post_info.get('relevance_score', 0)
                        reason = post_info.get('reason', '')
                        
                        logger.info(f"\n📝 Relevant post (score: {relevance}):")
                        logger.info(f"Reason: {reason}")
                        
                        # Try to comment
                        success = self.post_comment_flow(post_info)
                        
                        if success:
                            logger.info("✅ Comment posted successfully!")
                            # Wait between comments
                            wait_time = 8
                            logger.info(f"⏳ Waiting {wait_time} seconds before next action...")
                            time.sleep(wait_time)
                        else:
                            logger.warning("⚠️  Failed to comment on post")
                        
                        # Small delay between attempts
                        time.sleep(2)
                    
                    # Scroll for next iteration
                    logger.info("\n⬇️  Scrolling feed...")
                    self.scroll_down(3)
                    
                    # Delay between iterations
                    delay = 5
                    logger.info(f"⏳ Waiting {delay} seconds before next iteration...")
                    time.sleep(delay)
                    
                except Exception as e:
                    logger.error(f"❌ Error in main loop iteration: {e}")
                    # Try to recover by scrolling
                    self.scroll_down(2)
                    time.sleep(3)
                    continue
            
            logger.info("\n" + "="*60)
            logger.info("⏰ Time limit reached. Shutting down agent.")
            logger.info(f"📊 Total posts commented on: {len(self.commented_posts)}")
            logger.info("="*60)
            
        except KeyboardInterrupt:
            logger.info("\n⏹️  Agent stopped by user")
        except Exception as e:
            logger.error(f"❌ Fatal error in agent: {e}")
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
