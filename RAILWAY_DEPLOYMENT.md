# 🚂 Railway Deployment Guide

## Enhanced MetaTrader 5 Trading Bot - Production Deployment

### 📋 Prerequisites

1. **Railway Account**: Sign up at [railway.app](https://railway.app)
2. **MT5 Account**: Active trading account with broker
3. **GitHub Repository**: Your bot code uploaded to GitHub

### 🚀 Step-by-Step Deployment

#### **Step 1: Prepare Your Repository**

1. **Upload to GitHub**:
   ```bash
   git init
   git add .
   git commit -m "Enhanced Trading Bot v2.0"
   git branch -M main
   git remote add origin https://github.com/yourusername/enhanced-trading-bot.git
   git push -u origin main
   ```

#### **Step 2: Deploy to Railway**

1. **Connect to Railway**:
   - Go to [railway.app](https://railway.app)
   - Click "New Project"
   - Select "Deploy from GitHub repo"
   - Choose your repository

2. **Configure Environment Variables**:
   ```
   MT5_LOGIN=your_account_login
   MT5_PASSWORD=your_account_password
   MT5_SERVER=your_broker_server
   BOT_MODE=live
   ```

3. **Railway will automatically**:
   - Install Python 3.9+
   - Install dependencies from `requirements.txt`
   - Start the bot with `python main.py --live`

#### **Step 3: Monitor Your Bot**

1. **Railway Dashboard**:
   - View logs in real-time
   - Monitor resource usage
   - Check deployment status

2. **Trading Logs**:
   - Access logs in Railway console
   - Download log files if needed
   - Monitor trade execution

### 🔧 Configuration Options

#### **Environment Variables**:

| Variable | Description | Required |
|----------|-------------|----------|
| `MT5_LOGIN` | Your MT5 account number | ✅ Yes |
| `MT5_PASSWORD` | Your MT5 password | ✅ Yes |
| `MT5_SERVER` | Your broker's server name | ✅ Yes |
| `BOT_MODE` | `live` or `demo` | ✅ Yes |
| `LOG_LEVEL` | `INFO`, `DEBUG`, `WARNING` | ❌ No |
| `MAX_DAILY_LOSS_PERCENT` | Daily loss limit (default: 5%) | ❌ No |

#### **Optional Notifications**:
```
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
EMAIL_USER=your_email@gmail.com
EMAIL_PASSWORD=your_app_password
```

### 📊 Production Features

#### **Enhanced Trading Features**:
- ✅ **Multi-timeframe confirmation**
- ✅ **Liquidity zone detection**
- ✅ **Candle pattern recognition**
- ✅ **Volatility compression analysis**
- ✅ **Smart trade filtering**
- ✅ **Dynamic position sizing**
- ✅ **Kill switch protection**

#### **Risk Management**:
- ✅ **Daily loss limits**
- ✅ **Drawdown protection**
- ✅ **Position sizing controls**
- ✅ **Emergency stop conditions**

#### **Monitoring**:
- ✅ **Real-time logs**
- ✅ **Trade journal (CSV)**
- ✅ **Performance tracking**
- ✅ **Error handling**

### 🛡️ Security & Safety

#### **Account Protection**:
- 🔒 **Environment variables** for sensitive data
- 🔒 **No hardcoded credentials**
- 🔒 **Kill switch** for emergency stops
- 🔒 **Risk limits** automatically enforced

#### **Trading Safety**:
- ⚠️ **Demo mode testing** recommended first
- ⚠️ **Small position sizes** initially
- ⚠️ **Monitor closely** during first trades
- ⚠️ **Set appropriate risk limits**

### 📈 Performance Monitoring

#### **Key Metrics to Watch**:
- **Trades Taken**: Number of executed trades
- **Win Rate**: Percentage of profitable trades
- **Daily P&L**: Profit/loss for the day
- **Drawdown**: Maximum equity decline
- **Error Rate**: System errors or failures

#### **Log Analysis**:
```bash
# View recent trades
tail -f logs/trades/trades.csv

# Check for errors
grep "ERROR" logs/trading_bot.log

# Monitor performance
grep "STRATEGY SIGNAL" logs/trading_bot.log
```

### 🔄 Updates & Maintenance

#### **Deploying Updates**:
1. **Push changes** to GitHub
2. **Railway auto-deploys** from main branch
3. **Monitor logs** for successful deployment

#### **Scaling**:
- **Railway Pro**: $5/month for better performance
- **Custom domains**: For web monitoring interfaces
- **Multiple environments**: Dev, staging, production

### 🆘 Troubleshooting

#### **Common Issues**:

1. **MT5 Connection Failed**:
   - Check login credentials
   - Verify server name
   - Ensure MT5 terminal is running

2. **No Trades Executed**:
   - Check market hours
   - Verify symbol availability
   - Review filter settings

3. **High Error Rate**:
   - Check internet connection
   - Verify MT5 terminal status
   - Review log files

#### **Support**:
- **Railway Docs**: [docs.railway.app](https://docs.railway.app)
- **MT5 Python**: [MetaQuotes documentation](https://www.mql5.com/en/docs/python_metatrader5)
- **Bot Logs**: Check Railway console for detailed errors

### 💰 Cost Estimation

#### **Railway Pricing**:
- **Hobby Plan**: $0/month (limited usage)
- **Pro Plan**: $5/month (recommended for trading)
- **Team Plan**: $20/month (multiple deployments)

#### **Resource Usage**:
- **CPU**: Low (trading bot is efficient)
- **Memory**: ~100MB
- **Storage**: ~1GB (logs and data)
- **Network**: Minimal (API calls only)

---

## 🎯 Ready to Deploy?

1. ✅ **Upload code** to GitHub
2. ✅ **Connect Railway** to repository  
3. ✅ **Set environment variables**
4. ✅ **Deploy and monitor**

**Your enhanced trading bot will run 24/7 on Railway with professional-grade infrastructure!** 🚀
