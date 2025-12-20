"""Configuration loading and validation for the Twitter agent."""

import os
import subprocess
import logging
from dotenv import load_dotenv

logger = logging.getLogger(__name__)


class AgentConfig:
    """Configuration container for the Twitter agent."""

    def __init__(self):
        """Load and validate configuration from environment variables."""
        load_dotenv()

        # API key validation
        self.api_key = os.getenv('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY not found in environment variables. "
                "Please check your .env file."
            )

        if not self.api_key.startswith('sk-ant-'):
            raise ValueError(
                "ANTHROPIC_API_KEY appears invalid (should start with 'sk-ant-')"
            )

        # User focus validation
        self.user_focus = os.getenv('USER_FOCUS', 'technology')
        if not self.user_focus or len(self.user_focus.strip()) == 0:
            raise ValueError(
                "USER_FOCUS not set in .env file. Please specify a topic to focus on."
            )

        # Run duration validation
        self.run_duration_minutes = int(os.getenv('RUN_DURATION_MINUTES', '30'))
        if self.run_duration_minutes <= 0 or self.run_duration_minutes > 480:
            raise ValueError(
                f"RUN_DURATION_MINUTES must be between 1 and 480 "
                f"(got {self.run_duration_minutes})"
            )

        # Screen dimensions
        self.screen_width = 1920
        self.screen_height = 1080
        self._detect_screen_size()

        logger.info("Configuration validated")
        logger.info(f"   Focus: {self.user_focus}")
        logger.info(f"   Duration: {self.run_duration_minutes} minutes")

    def _detect_screen_size(self):
        """Attempt to detect actual screen dimensions."""
        try:
            subprocess.run(
                ['system_profiler', 'SPDisplaysDataType'],
                capture_output=True,
                text=True
            )
            # Using defaults if detection fails
            logger.info(f"Using screen size: {self.screen_width}x{self.screen_height}")
        except Exception as e:
            logger.warning(f"Could not get screen size: {e}, using defaults")
