"""Twitter agent package for automated Twitter/X engagement using Claude Computer Use."""

import logging
import sys

# Configure logging for the package
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('agent.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

from .agent import TwitterAgent

__all__ = ['TwitterAgent']
