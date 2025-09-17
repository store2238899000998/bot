#!/usr/bin/env python3
"""
Test script for MetaTrader 5 Trading Bot
Comprehensive testing of all bot components
"""

import sys
import os
import time
from datetime import datetime

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.trading_bot import TradingBot
from src.logger import logger


def test_config_loading():
    """Test configuration loading"""
    print("🧪 Testing configuration loading...")
    
    try:
        from src.config_manager import ConfigManager
        
        config_manager = ConfigManager("config/trading_config.json")
        symbols = config_manager.get_trading_symbols()
        
        print(f"✓ Configuration loaded successfully")
        print(f"✓ Enabled symbols: {symbols}")
        
        return True
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False


def test_mt5_connection():
    """Test MT5 connection"""
    print("\n🧪 Testing MT5 connection...")
    
    try:
        import MetaTrader5 as mt5
        
        if not mt5.initialize():
            print("❌ MT5 initialization failed")
            return False
        
        account_info = mt5.account_info()
        if account_info is None:
            print("❌ Failed to get account info")
            return False
        
        print(f"✓ MT5 connected successfully")
        print(f"  Account: {account_info.login}")
        print(f"  Server: {account_info.server}")
        print(f"  Balance: {account_info.balance}")
        
        # Test getting rates
        rates = mt5.copy_rates_from_pos("EURUSD", mt5.TIMEFRAME_H1, 0, 10)
        if rates is None:
            print("❌ Failed to get market data")
            return False
        
        print(f"✓ Market data retrieved: {len(rates)} bars")
        
        mt5.shutdown()
        return True
        
    except Exception as e:
        print(f"❌ MT5 connection test failed: {e}")
        return False


def test_strategy_engine():
    """Test strategy engine"""
    print("\n🧪 Testing strategy engine...")
    
    try:
        from src.config_manager import ConfigManager
        from src.strategy_engine import StrategyManager
        from src.mt5_connection import MT5Connection
        import pandas as pd
        
        # Initialize components
        config_manager = ConfigManager("config/trading_config.json")
        strategy_manager = StrategyManager(config_manager.config)
        
        # Test strategy availability
        strategies = strategy_manager.get_available_strategies()
        print(f"✓ Available strategies: {strategies}")
        
        # Create sample data
        sample_data = pd.DataFrame({
            'close': [1.1000, 1.1010, 1.1020, 1.1015, 1.1025],
            'high': [1.1010, 1.1020, 1.1030, 1.1025, 1.1035],
            'low': [1.0995, 1.1005, 1.1015, 1.1010, 1.1020],
            'volume': [100, 120, 110, 130, 140]
        })
        
        # Add technical indicators (simplified)
        sample_data['EMA_50'] = sample_data['close'].rolling(3).mean()
        sample_data['RSI_14'] = 50  # Neutral RSI
        sample_data['ADX_14'] = 30  # Trending market
        sample_data['ATR_14'] = 0.0010
        
        symbol_config = config_manager.get_symbol_config("EURUSD")
        result = strategy_manager.analyze_symbol(sample_data, "EURUSD", symbol_config)
        
        print(f"✓ Strategy analysis completed")
        print(f"  Signal: {result.get('signal', 'N/A')}")
        print(f"  Reason: {result.get('reason', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Strategy engine test failed: {e}")
        return False


def test_notifications():
    """Test notification system"""
    print("\n🧪 Testing notification system...")
    
    try:
        from src.config_manager import ConfigManager
        from src.notifications import NotificationManager
        
        config_manager = ConfigManager("config/trading_config.json")
        notification_manager = NotificationManager(config_manager.config)
        
        # Test notification channels
        results = notification_manager.test_notifications()
        
        for channel, success in results.items():
            if success:
                print(f"✓ {channel.capitalize()} notifications working")
            else:
                print(f"⚠️ {channel.capitalize()} notifications not configured")
        
        return True
        
    except Exception as e:
        print(f"❌ Notification test failed: {e}")
        return False


def test_risk_management():
    """Test risk management system"""
    print("\n🧪 Testing risk management...")
    
    try:
        from src.config_manager import ConfigManager
        from src.mt5_connection import MT5Connection
        from src.risk_manager import RiskManager
        
        config_manager = ConfigManager("config/trading_config.json")
        mt5 = MT5Connection()
        
        if not mt5.connect():
            print("⚠️ MT5 not connected - skipping risk management test")
            return True
        
        risk_manager = RiskManager(config_manager.config, mt5)
        risk_manager.initialize_daily_tracking()
        
        # Test risk status
        status = risk_manager.get_risk_status()
        print(f"✓ Risk management initialized")
        print(f"  Current equity: {status.get('current_equity', 'N/A')}")
        print(f"  Emergency stop: {status.get('emergency_stop_active', False)}")
        
        mt5.disconnect()
        return True
        
    except Exception as e:
        print(f"❌ Risk management test failed: {e}")
        return False


def test_filters():
    """Test filtering system"""
    print("\n🧪 Testing filters...")
    
    try:
        from src.config_manager import ConfigManager
        from src.filters import FilterManager
        
        config_manager = ConfigManager("config/trading_config.json")
        filter_manager = FilterManager(config_manager.config)
        
        symbol_config = config_manager.get_symbol_config("EURUSD")
        is_allowed, reason = filter_manager.is_trading_allowed("EURUSD", symbol_config)
        
        print(f"✓ Filter system working")
        print(f"  Trading allowed: {is_allowed}")
        print(f"  Reason: {reason}")
        
        return True
        
    except Exception as e:
        print(f"❌ Filter test failed: {e}")
        return False


def test_trade_journal():
    """Test trade journal system"""
    print("\n🧪 Testing trade journal...")
    
    try:
        from src.trade_journal import TradeJournal
        
        journal = TradeJournal("logs/test_trades")
        
        # Test logging a sample trade
        sample_trade = {
            'symbol': 'EURUSD',
            'order_type': 'BUY',
            'volume': 0.1,
            'price': 1.1000,
            'sl': 1.0950,
            'tp': 1.1100,
            'strategy': 'test',
            'confidence': 75,
            'market_condition': 'TRENDING',
            'session': 'London',
            'news_blocked': False,
            'comment': 'Test trade'
        }
        
        # Log entry and exit
        journal.log_trade_entry(sample_trade)
        
        sample_trade['profit'] = 100
        sample_trade['ticket'] = 'TEST123'
        journal.log_trade_exit(sample_trade)
        
        print(f"✓ Trade journal working")
        
        # Test performance summary
        summary = journal.get_performance_summary(days=1)
        print(f"  Total trades: {summary.get('total_trades', 0)}")
        print(f"  Total profit: {summary.get('total_profit', 0)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Trade journal test failed: {e}")
        return False


def run_full_bot_test():
    """Run a full bot test cycle"""
    print("\n🧪 Running full bot test cycle...")
    
    try:
        bot = TradingBot("config/trading_config.json")
        
        if not bot.initialize():
            print("❌ Bot initialization failed")
            return False
        
        print("✓ Bot initialized successfully")
        
        # Run one trading cycle
        print("Running trading cycle...")
        bot.run_trading_cycle()
        
        # Get bot status
        status = bot.get_bot_status()
        print(f"✓ Trading cycle completed")
        print(f"  Signals generated: {status.get('session_stats', {}).get('signals_generated', 0)}")
        print(f"  Trades taken: {status.get('session_stats', {}).get('trades_taken', 0)}")
        print(f"  Filters blocked: {status.get('session_stats', {}).get('filters_blocked', 0)}")
        
        bot.stop()
        return True
        
    except Exception as e:
        print(f"❌ Full bot test failed: {e}")
        return False


def main():
    """Main test function"""
    print("🧪 MetaTrader 5 Trading Bot - Comprehensive Test Suite")
    print("=" * 60)
    
    tests = [
        ("Configuration Loading", test_config_loading),
        ("MT5 Connection", test_mt5_connection),
        ("Strategy Engine", test_strategy_engine),
        ("Notifications", test_notifications),
        ("Risk Management", test_risk_management),
        ("Filters", test_filters),
        ("Trade Journal", test_trade_journal),
        ("Full Bot Test", run_full_bot_test)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} PASSED")
            else:
                print(f"❌ {test_name} FAILED")
        except Exception as e:
            print(f"❌ {test_name} ERROR: {e}")
    
    print(f"\n{'='*60}")
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Bot is ready to run.")
    else:
        print("⚠️ Some tests failed. Please check the configuration and setup.")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
