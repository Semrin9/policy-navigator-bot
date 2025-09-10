#!/usr/bin/env python3
import logging
from bot.main import PolicyBot

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

if __name__ == "__main__":
    bot = PolicyBot()
    bot.run_bot()