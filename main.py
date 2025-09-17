#!/usr/bin/env python3
"""
MetaTrader 5 Trading Bot - Main Entry Point
Professional trading bot with adaptive strategies and risk management
"""

import sys
import os
import argparse
import signal
from datetime import datetime

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.trading_bot import TradingBot
from src.logger import logger


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully"""
    logger.info(f"Received signal {signum}, shutting down gracefully...")
    if 'bot' in globals():
        bot.stop()
    sys.exit(0)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='MetaTrader 5 Trading Bot')
    parser.add_argument('--config', default='config/trading_config.json',
                       help='Path to configuration file')
    parser.add_argument('--login', type=int, help='MT5 account login')
    parser.add_argument('--password', help='MT5 account password')
    parser.add_argument('--server', help='MT5 server name')
    parser.add_argument('--demo', action='store_true', help='Run in demo mode')
    parser.add_argument('--live', action='store_true', help='Run in live trading mode')
    parser.add_argument('--test', action='store_true', help='Test mode - run once and exit')
    parser.add_argument('--status', action='store_true', help='Show bot status and exit')
    
    args = parser.parse_args()
    
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Determine config file based on mode
        if args.live:
            config_file = 'config/production_config.json'
            logger.info("Starting MetaTrader 5 Trading Bot - LIVE MODE...")
        elif args.demo:
            config_file = 'config/enhanced_config.json'
            logger.info("Starting MetaTrader 5 Trading Bot - DEMO MODE...")
        else:
            config_file = args.config
            logger.info("Starting MetaTrader 5 Trading Bot...")
        
        # Initialize bot
        bot = TradingBot(config_file)
        
        # Check if status requested
        if args.status:
            if bot.initialize(args.login, args.password, args.server):
                status = bot.get_bot_status()
                print("\n=== BOT STATUS ===")
                print(f"Running: {status.get('running', False)}")
                print(f"Last Run: {status.get('last_run_time', 'Never')}")
                print(f"Account: {status.get('account_info', {}).get('login', 'N/A')}")
                print(f"Equity: {status.get('account_info', {}).get('equity', 'N/A')}")
                print(f"Enabled Symbols: {', '.join(status.get('enabled_symbols', []))}")
                print(f"Available Strategies: {', '.join(status.get('available_strategies', []))}")
                print("==================")
            else:
                print("Failed to initialize bot")
            return
        
        # Initialize bot
        if not bot.initialize(args.login, args.password, args.server):
            logger.error("Failed to initialize trading bot")
            return 1
        
        # Test mode
        if args.test:
            logger.info("Running in test mode...")
            bot.run_trading_cycle()
            logger.info("Test completed")
            return 0
        
        # Demo mode notification
        if args.demo:
            logger.info("Running in DEMO mode - no real trades will be executed")
        
        # Start scheduler
        logger.info("Starting trading scheduler...")
        bot.start_scheduler()
        
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return 1
    finally:
        if 'bot' in locals():
            bot.stop()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
