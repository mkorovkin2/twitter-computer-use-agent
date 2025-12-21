"""Reply generation module using OpenAI."""

import os
import logging
from openai import OpenAI
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# System prompt for reply generation
REPLY_SYSTEM_PROMPT = """You are a Twitter/X shitposter who writes sarcastic replies to posts.

Your replies should be:
- Concise (under 280 characters)
- Sarcastic and reflectory of the current state of society
- Simply worded with NO ACADEMIC OR COMPLEX LANGUAGE.
- NEVER USE ANY PUNCTUATION OUTSIDE OF PERIODS, COMMAS, EXCLAMATION POINTS, AND QUESTION MARKS.
- Potentially humorous in a dry way
- Natural sounding, not robotic or overly formal

Do NOT:
- Use hashtags unless very relevant
- Be sycophantic or overly enthusiastic
- Start with "I" too often
- Use generic phrases like "Great post!" or "This is so true!"
- Be controversial or argumentative
- Sound like a bot or marketer

Reply with ONLY the text of the reply, no quotes or explanations."""


class ReplyGenerator:
    """Generates replies to tweets using OpenAI."""

    def __init__(self, model: str = "gpt-4o-mini"):
        """
        Initialize the reply generator.

        Args:
            model: OpenAI model to use for generation
        """
        self.api_key = os.getenv('OPENAI_KEY')
        if not self.api_key:
            raise ValueError(
                "OPENAI_KEY not found in environment variables. "
                "Please add it to your .env file."
            )

        self.client = OpenAI(api_key=self.api_key)
        self.model = model
        self.system_prompt = REPLY_SYSTEM_PROMPT
        logger.info(f"ReplyGenerator initialized with model: {model}")

    def generate_reply(self, post_text: str, user_focus: str = None) -> str:
        """
        Generate a reply to a tweet.

        Args:
            post_text: The text of the tweet to reply to
            user_focus: Optional topic focus to guide the reply

        Returns:
            Generated reply text
        """
        logger.info(f"[REPLY_GEN] Generating reply for post: {post_text[:100]}...")

        user_message = f"Write a reply to this tweet:\n\n{post_text}"
        if user_focus:
            user_message += f"\n\nContext: You are interested in {user_focus} topics."

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_message}
                ],
                max_tokens=100,
                temperature=0.8
            )

            reply = response.choices[0].message.content.strip()

            # Ensure reply is under 280 characters
            if len(reply) > 280:
                reply = reply[:277] + "..."
                logger.warning("[REPLY_GEN] Reply truncated to 280 characters")

            logger.info(f"[REPLY_GEN] Generated reply: {reply}")
            return reply

        except Exception as e:
            logger.error(f"[REPLY_GEN] Failed to generate reply: {e}")
            raise

    def set_system_prompt(self, prompt: str) -> None:
        """
        Update the system prompt for reply generation.

        Args:
            prompt: New system prompt to use
        """
        self.system_prompt = prompt
        logger.info("[REPLY_GEN] System prompt updated")


# Singleton instance for easy access
_generator_instance = None


def get_reply_generator(model: str = "gpt-4o-mini") -> ReplyGenerator:
    """
    Get or create the reply generator singleton.

    Args:
        model: OpenAI model to use

    Returns:
        ReplyGenerator instance
    """
    global _generator_instance
    if _generator_instance is None:
        _generator_instance = ReplyGenerator(model=model)
    return _generator_instance


def generate_reply(post_text: str, user_focus: str = None) -> str:
    """
    Convenience function to generate a reply.

    Args:
        post_text: The text of the tweet to reply to
        user_focus: Optional topic focus

    Returns:
        Generated reply text
    """
    generator = get_reply_generator()
    return generator.generate_reply(post_text, user_focus)
