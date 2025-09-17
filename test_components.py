#!/usr/bin/env python3
"""
Simple component test without MT5 connection
"""

import sys
import os

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

def test_imports():
    """Test all component imports"""
    print("🧪 Testing component imports...")
    
    try:
        from src.config_manager import ConfigManager
        print("✅ ConfigManager imported successfully")
    except Exception as e:
        print(f"❌ ConfigManager import failed: {e}")
        return False
    
    try:
        from src.logger import TradingLogger
        print("✅ TradingLogger imported successfully")
    except Exception as e:
        print(f"❌ TradingLogger import failed: {e}")
        return False
    
    try:
        from src.mtf_analyzer import MTFAnalyzer
        print("✅ MTFAnalyzer imported successfully")
    except Exception as e:
        print(f"❌ MTFAnalyzer import failed: {e}")
        return False
    
    try:
        from src.liquidity_zones import LiquidityZoneDetector
        print("✅ LiquidityZoneDetector imported successfully")
    except Exception as e:
        print(f"❌ LiquidityZoneDetector import failed: {e}")
        return False
    
    try:
        from src.candle_patterns import CandlePatternDetector
        print("✅ CandlePatternDetector imported successfully")
    except Exception as e:
        print(f"❌ CandlePatternDetector import failed: {e}")
        return False
    
    try:
        from src.volatility_analyzer import VolatilityAnalyzer
        print("✅ VolatilityAnalyzer imported successfully")
    except Exception as e:
        print(f"❌ VolatilityAnalyzer import failed: {e}")
        return False
    
    try:
        from src.dynamic_stops import DynamicStopManager
        print("✅ DynamicStopManager imported successfully")
    except Exception as e:
        print(f"❌ DynamicStopManager import failed: {e}")
        return False
    
    try:
        from src.smart_filters import SmartFilters
        print("✅ SmartFilters imported successfully")
    except Exception as e:
        print(f"❌ SmartFilters import failed: {e}")
        return False
    
    try:
        from src.kill_switch import KillSwitch
        print("✅ KillSwitch imported successfully")
    except Exception as e:
        print(f"❌ KillSwitch import failed: {e}")
        return False
    
    try:
        from src.dynamic_sizing import DynamicSizing
        print("✅ DynamicSizing imported successfully")
    except Exception as e:
        print(f"❌ DynamicSizing import failed: {e}")
        return False
    
    try:
        from src.notifications import NotificationManager
        print("✅ NotificationManager imported successfully")
    except Exception as e:
        print(f"❌ NotificationManager import failed: {e}")
        return False
    
    try:
        from src.trade_journal import TradeJournal
        print("✅ TradeJournal imported successfully")
    except Exception as e:
        print(f"❌ TradeJournal import failed: {e}")
        return False
    
    return True

def test_config():
    """Test configuration loading"""
    print("\n🧪 Testing configuration...")
    
    try:
        from src.config_manager import ConfigManager
        
        # Test with enhanced config
        config_manager = ConfigManager("config/enhanced_config.json")
        symbols = config_manager.get_trading_symbols()
        
        print(f"✅ Configuration loaded successfully")
        print(f"✅ Enabled symbols: {symbols}")
        print(f"✅ Enhanced features: {config_manager.get('enhanced_features.mtf_confirmation.enabled')}")
        
        return True
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

def test_components():
    """Test component initialization"""
    print("\n🧪 Testing component initialization...")
    
    try:
        from src.config_manager import ConfigManager
        from src.logger import TradingLogger
        from src.liquidity_zones import LiquidityZoneDetector
        from src.candle_patterns import CandlePatternDetector
        from src.volatility_analyzer import VolatilityAnalyzer
        from src.dynamic_stops import DynamicStopManager
        from src.smart_filters import SmartFilters
        from src.kill_switch import KillSwitch
        from src.dynamic_sizing import DynamicSizing
        from src.notifications import NotificationManager
        from src.trade_journal import TradeJournal
        
        # Load config
        config_manager = ConfigManager("config/enhanced_config.json")
        
        # Initialize components
        logger = TradingLogger()
        liquidity_detector = LiquidityZoneDetector()
        pattern_detector = CandlePatternDetector()
        volatility_analyzer = VolatilityAnalyzer()
        stop_manager = DynamicStopManager()
        smart_filters = SmartFilters(config_manager.config)
        kill_switch = KillSwitch(config_manager.config)
        dynamic_sizing = DynamicSizing(config_manager.config)
        notification_manager = NotificationManager(config_manager.config)
        trade_journal = TradeJournal()
        
        print("✅ All components initialized successfully")
        return True
    except Exception as e:
        print(f"❌ Component initialization failed: {e}")
        return False

def main():
    """Main test function"""
    print("🚀 Enhanced Trading Bot - Component Test")
    print("=" * 50)
    
    # Test imports
    imports_ok = test_imports()
    
    if not imports_ok:
        print("\n❌ Import tests failed. Please check your Python environment.")
        return False
    
    # Test configuration
    config_ok = test_config()
    
    if not config_ok:
        print("\n❌ Configuration tests failed. Please check your config files.")
        return False
    
    # Test components
    components_ok = test_components()
    
    if not components_ok:
        print("\n❌ Component tests failed.")
        return False
    
    print("\n🎉 All tests passed! The enhanced trading bot is ready.")
    print("\n📋 Next steps:")
    print("1. Install and run MetaTrader 5 terminal")
    print("2. Login to your MT5 account")
    print("3. Enable automated trading in MT5 settings")
    print("4. Run: python main.py --demo")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
