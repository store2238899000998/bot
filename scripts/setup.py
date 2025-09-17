#!/usr/bin/env python3
"""
Setup script for MetaTrader 5 Trading Bot
Helps with initial configuration and testing
"""

import os
import sys
import json
import shutil
from datetime import datetime

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))


def create_directories():
    """Create necessary directories"""
    directories = [
        'logs',
        'logs/trades',
        'config',
        'scripts'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✓ Created directory: {directory}")


def create_sample_config():
    """Create sample configuration file"""
    config_path = "config/trading_config_sample.json"
    
    if os.path.exists(config_path):
        print(f"✓ Sample config already exists: {config_path}")
        return
    
    sample_config = {
        "general": {
            "timeframe": "H1",
            "run_interval_minutes": 60,
            "max_positions_per_symbol": 1,
            "demo_mode": True
        },
        "symbols": {
            "EURUSD": {
                "enabled": True,
                "lot_size": 0.1,
                "strategy": "adaptive_trend_range",
                "trading_hours": {
                    "london": True,
                    "new_york": True,
                    "tokyo": False,
                    "sydney": False
                },
                "risk_limits": {
                    "max_daily_loss_percent": 3.0,
                    "max_drawdown_percent": 10.0,
                    "stop_loss_pips": 30,
                    "take_profit_pips": [60, 120, 180, 240]
                }
            }
        },
        "strategies": {
            "adaptive_trend_range": {
                "adx_period": 14,
                "adx_trend_threshold": 25,
                "adx_range_threshold": 20,
                "ema_period": 50,
                "rsi_period": 14,
                "rsi_oversold": 30,
                "rsi_overbought": 70
            }
        },
        "risk_management": {
            "max_equity_drawdown_percent": 10.0,
            "max_daily_loss_percent": 5.0,
            "emergency_stop_loss_percent": 15.0,
            "re_entry_cooldown_minutes": 30
        },
        "notifications": {
            "telegram": {
                "enabled": False,
                "bot_token": "YOUR_BOT_TOKEN_HERE",
                "chat_id": "YOUR_CHAT_ID_HERE"
            },
            "email": {
                "enabled": False,
                "smtp_server": "smtp.gmail.com",
                "smtp_port": 587,
                "email": "your_email@gmail.com",
                "password": "your_password",
                "to_email": "recipient@gmail.com"
            }
        },
        "news_filter": {
            "enabled": True,
            "forex_factory_api": True,
            "block_minutes_before": 15,
            "block_minutes_after": 15,
            "high_impact_only": True
        },
        "logging": {
            "level": "INFO",
            "file_enabled": True,
            "file_path": "logs/trading_bot.log",
            "console_enabled": True,
            "max_file_size_mb": 10,
            "backup_count": 5
        },
        "trading_sessions": {
            "london": {
                "start": "07:00",
                "end": "16:00",
                "timezone": "GMT"
            },
            "new_york": {
                "start": "12:00",
                "end": "21:00",
                "timezone": "GMT"
            },
            "tokyo": {
                "start": "23:00",
                "end": "08:00",
                "timezone": "GMT"
            },
            "sydney": {
                "start": "21:00",
                "end": "06:00",
                "timezone": "GMT"
            }
        }
    }
    
    with open(config_path, 'w') as f:
        json.dump(sample_config, f, indent=4)
    
    print(f"✓ Created sample config: {config_path}")


def setup_telegram():
    """Setup instructions for Telegram"""
    print("\n📱 Telegram Setup Instructions:")
    print("1. Open Telegram and search for @BotFather")
    print("2. Send /newbot command")
    print("3. Choose a name for your bot")
    print("4. Choose a username for your bot (must end in 'bot')")
    print("5. Copy the bot token")
    print("6. Send a message to your bot")
    print("7. Go to https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates")
    print("8. Find your chat_id in the response")
    print("9. Update the config file with your bot_token and chat_id")


def check_mt5_connection():
    """Check MetaTrader 5 connection"""
    try:
        import MetaTrader5 as mt5
        
        if not mt5.initialize():
            print("❌ MetaTrader 5 initialization failed")
            print("   Make sure MT5 terminal is running and logged in")
            return False
        
        account_info = mt5.account_info()
        if account_info is None:
            print("❌ Failed to get account info")
            print("   Make sure you're logged into MT5")
            return False
        
        print("✓ MetaTrader 5 connection successful")
        print(f"   Account: {account_info.login}")
        print(f"   Server: {account_info.server}")
        print(f"   Balance: {account_info.balance}")
        print(f"   Equity: {account_info.equity}")
        
        mt5.shutdown()
        return True
        
    except ImportError:
        print("❌ MetaTrader5 package not installed")
        print("   Run: pip install MetaTrader5")
        return False
    except Exception as e:
        print(f"❌ MT5 connection error: {e}")
        return False


def test_imports():
    """Test if all required packages can be imported"""
    required_packages = [
        'pandas',
        'numpy',
        'requests',
        'schedule',
        'pytz'
    ]
    
    print("\n🧪 Testing package imports:")
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✓ {package}")
        except ImportError:
            print(f"❌ {package} - not installed")


def main():
    """Main setup function"""
    print("🚀 MetaTrader 5 Trading Bot Setup")
    print("=" * 40)
    
    # Create directories
    print("\n📁 Creating directories...")
    create_directories()
    
    # Create sample config
    print("\n⚙️ Creating sample configuration...")
    create_sample_config()
    
    # Test imports
    test_imports()
    
    # Check MT5 connection
    print("\n🔌 Testing MetaTrader 5 connection...")
    check_mt5_connection()
    
    # Setup instructions
    setup_telegram()
    
    print("\n✅ Setup completed!")
    print("\nNext steps:")
    print("1. Copy config/trading_config_sample.json to config/trading_config.json")
    print("2. Update the configuration with your settings")
    print("3. Set up Telegram notifications (optional)")
    print("4. Test the bot: python main.py --test")
    print("5. Run the bot: python main.py")


if __name__ == "__main__":
    main()
