"""State management for tracking commented posts."""

import hashlib
import json
import logging
from typing import Set

logger = logging.getLogger(__name__)

STATE_FILE = 'commented_posts.json'


class CommentedPostsState:
    """Manages the set of posts that have been commented on."""

    def __init__(self):
        """Initialize state by loading from disk."""
        self.commented_posts: Set[str] = self._load()

    def _load(self) -> Set[str]:
        """Load previously commented posts from JSON file."""
        try:
            with open(STATE_FILE, 'r') as f:
                data = json.load(f)
                logger.info(f"Loaded {len(data)} previously commented posts")
                return set(data)
        except FileNotFoundError:
            logger.info("No previous comment history found, starting fresh")
            return set()
        except Exception as e:
            logger.error(f"Error loading commented posts: {e}")
            return set()

    def save(self) -> None:
        """Save commented posts to JSON file."""
        try:
            with open(STATE_FILE, 'w') as f:
                json.dump(list(self.commented_posts), f, indent=2)
        except Exception as e:
            logger.error(f"Error saving commented posts: {e}")

    def has_commented(self, post_text: str) -> bool:
        """Check if a post has already been commented on."""
        post_hash = self.hash_post_text(post_text)
        return post_hash in self.commented_posts

    def mark_commented(self, post_text: str) -> None:
        """Mark a post as commented on."""
        post_hash = self.hash_post_text(post_text)
        self.commented_posts.add(post_hash)
        self.save()

    @staticmethod
    def hash_post_text(post_text: str) -> str:
        """Create a consistent identifier from post content."""
        normalized = post_text.strip().lower()
        post_hash = hashlib.sha256(normalized.encode('utf-8')).hexdigest()
        return post_hash

    def __len__(self) -> int:
        """Return number of commented posts."""
        return len(self.commented_posts)
