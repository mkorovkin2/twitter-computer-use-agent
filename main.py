#!/usr/bin/env python3
"""Entry point for the Twitter agent."""

from twitter_agent import TwitterAgent


def main():
    """Run the Twitter agent."""
    agent = TwitterAgent()
    agent.run()


if __name__ == '__main__':
    main()
