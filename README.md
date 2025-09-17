# MetaTrader 5 Professional Trading Bot

A comprehensive, production-grade MetaTrader 5 trading bot built with Python, featuring adaptive strategies, advanced risk management, and professional-grade monitoring systems.

## 🚀 Features

### 📊 Strategy Engine
- **Adaptive Trend/Range Strategy** for major forex pairs (EURUSD, GBPUSD, USDJPY)
- **Smart Breakout Strategy** with volatility filtering for XAUUSD
- Real-time market condition detection using ADX, RSI, EMA, and Bollinger Bands
- Configurable strategy parameters per symbol

### 🛡️ Risk Management
- Multi-level equity protection (daily loss limits, drawdown protection)
- Position sizing based on account balance and risk tolerance
- Emergency stop mechanisms
- Re-entry cooldown periods
- One position per symbol enforcement

### 🔍 Advanced Filtering
- **News Filter**: Blocks trading during high-impact news events
- **Session Filter**: Configurable trading hours per symbol
- Forex Factory calendar integration
- Real-time market session detection

### 📈 Trade Management
- Partial take profit system (TP1-TP4)
- Smart stop loss management
- Break-even and trailing stop functionality
- Automatic position monitoring and adjustment

### 📱 Notifications & Reporting
- **Telegram Integration**: Real-time trade alerts and daily reports
- **Email Notifications**: Critical alerts and performance summaries
- Comprehensive trade journal with CSV/JSON export
- Daily performance tracking and analytics

### 🔧 Technical Features
- Object-oriented, modular architecture
- Comprehensive error handling and logging
- Configuration-driven setup
- Production-ready code with extensive documentation

## 📋 Requirements

### System Requirements
- Windows 10/11 (MetaTrader 5 requirement)
- Python 3.8 or higher
- MetaTrader 5 terminal installed and configured
- Active MetaTrader 5 account (demo or live)

### Python Dependencies
```bash
pip install -r requirements.txt
```

Key packages:
- `MetaTrader5==5.0.45` - MT5 Python API
- `pandas==2.1.4` - Data analysis
- `numpy==1.24.3` - Numerical computations
- `requests==2.31.0` - HTTP requests
- `schedule==1.2.0` - Task scheduling
- `python-telegram-bot==20.7` - Telegram integration

## 🛠️ Installation & Setup

### 1. Clone the Repository
```bash
git clone <repository-url>
cd mt5-trading-bot
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure MetaTrader 5
1. Install MetaTrader 5 terminal
2. Login to your account
3. Enable automated trading in MT5 settings
4. Allow DLL imports in MT5 settings

### 4. Configure the Bot

#### Main Configuration (`config/trading_config.json`)
```json
{
    "general": {
        "timeframe": "H1",
        "run_interval_minutes": 60,
        "max_positions_per_symbol": 1,
        "demo_mode": true
    },
    "symbols": {
        "EURUSD": {
            "enabled": true,
            "lot_size": 0.2,
            "strategy": "adaptive_trend_range",
            "trading_hours": {
                "london": true,
                "new_york": true,
                "tokyo": false,
                "sydney": false
            }
        }
    }
}
```

#### Telegram Configuration
1. Create a Telegram bot via [@BotFather](https://t.me/BotFather)
2. Get your bot token and chat ID
3. Update the configuration:
```json
{
    "notifications": {
        "telegram": {
            "enabled": true,
            "bot_token": "YOUR_BOT_TOKEN",
            "chat_id": "YOUR_CHAT_ID"
        }
    }
}
```

### 5. Test the Setup
```bash
python main.py --test
```

## 🚀 Usage

### Basic Usage
```bash
# Run with default configuration
python main.py

# Run with custom MT5 credentials
python main.py --login 123456 --password your_password --server YourBroker

# Run in demo mode
python main.py --demo

# Check bot status
python main.py --status
```

### Command Line Options
- `--config`: Path to configuration file (default: `config/trading_config.json`)
- `--login`: MT5 account login number
- `--password`: MT5 account password
- `--server`: MT5 server name
- `--demo`: Run in demo mode
- `--test`: Test mode - run once and exit
- `--status`: Show bot status and exit

### Running as a Service (Windows)
1. Create a batch file (`start_bot.bat`):
```batch
@echo off
cd /d "C:\path\to\mt5-trading-bot"
python main.py --login 123456 --password your_password --server YourBroker
pause
```

2. Use Windows Task Scheduler to run the batch file at startup

## 📊 Strategy Details

### Adaptive Trend/Range Strategy (EURUSD, GBPUSD, USDJPY)
- **Market Condition Detection**: Uses ADX(14) to determine trending vs ranging markets
- **Trending Strategy**: 
  - Buy when price > EMA(50) and ADX > 25
  - Sell when price < EMA(50) and ADX > 25
- **Ranging Strategy**:
  - Buy when RSI(14) < 30 and ADX < 20
  - Sell when RSI(14) > 70 and ADX < 20

### Breakout Strategy (XAUUSD)
- **Consolidation Detection**: Uses Bollinger Band width and ATR for range detection
- **Breakout Execution**: Places pending orders above/below range levels
- **Smart Management**: Dynamic SL/TP based on range width
- **Session Filtering**: Only trades during London and New York sessions

## 🛡️ Risk Management

### Equity Protection
- Daily equity drawdown limit: 15% (configurable)
- Emergency stop loss: 20% (configurable)
- Per-symbol daily loss limits

### Position Sizing
- Configurable lot sizes per symbol
- Risk-based position sizing (2% risk per trade)
- Maximum positions per symbol enforcement

### Trade Management
- Partial take profits at 1x, 2x, 3x, 4x range width
- Break-even after first TP
- Trailing stop after third TP

## 📱 Notifications

### Telegram Alerts
- Trade entry/exit notifications
- Risk management alerts
- Daily performance reports
- Error notifications

### Email Notifications
- Critical error alerts
- Daily performance summaries
- Risk management warnings

## 📈 Monitoring & Analytics

### Trade Journal
- Complete trade history in CSV and JSON formats
- Performance analytics and statistics
- Win rate, average profit, and drawdown tracking

### Logging
- Comprehensive logging system with rotation
- Multiple log levels (DEBUG, INFO, WARNING, ERROR)
- Separate files for different log types

## 🔧 Configuration Reference

### Symbol Configuration
```json
{
    "symbol": {
        "enabled": true,
        "lot_size": 0.2,
        "strategy": "adaptive_trend_range",
        "trading_hours": {
            "london": true,
            "new_york": true,
            "tokyo": false,
            "sydney": false
        },
        "risk_limits": {
            "max_daily_loss_percent": 5.0,
            "max_drawdown_percent": 15.0,
            "stop_loss_pips": 50,
            "take_profit_pips": [100, 200, 300, 400]
        }
    }
}
```

### Strategy Parameters
```json
{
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
    }
}
```

## 🚨 Safety Features

### Emergency Stops
- Automatic shutdown on excessive drawdown
- Manual emergency stop capability
- Account protection mechanisms

### Error Handling
- Comprehensive exception handling
- Automatic recovery from temporary errors
- Detailed error logging and reporting

### Demo Mode
- Safe testing environment
- No real money at risk
- Full functionality testing

## 📁 Project Structure

```
mt5-trading-bot/
├── config/
│   └── trading_config.json      # Main configuration file
├── src/
│   ├── __init__.py
│   ├── config_manager.py        # Configuration management
│   ├── logger.py                # Logging system
│   ├── mt5_connection.py        # MT5 API wrapper
│   ├── strategy_engine.py       # Trading strategies
│   ├── risk_manager.py          # Risk management
│   ├── filters.py               # News and session filters
│   ├── notifications.py         # Telegram/Email notifications
│   ├── trade_journal.py         # Trade logging and analytics
│   └── trading_bot.py           # Main bot orchestrator
├── logs/
│   ├── trading_bot.log          # Main log file
│   └── trades/                  # Trade journal directory
├── main.py                      # Entry point
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## ⚠️ Disclaimer

This trading bot is for educational and research purposes. Trading involves substantial risk of loss and is not suitable for all investors. Past performance is not indicative of future results. Always test thoroughly on demo accounts before using with real money.

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
1. Check the logs in `logs/trading_bot.log`
2. Review the configuration file
3. Test with `--test` mode first
4. Check MT5 terminal connection

## 🔄 Updates

The bot is designed to be easily extensible. You can:
- Add new strategies by extending the `BaseStrategy` class
- Implement additional filters
- Add new notification channels
- Customize risk management rules

---

**Happy Trading! 🚀**
