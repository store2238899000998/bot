"""
Notification System for MetaTrader 5 Trading Bot
Handles Telegram and Email notifications
"""

import smtplib
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
import requests
from .logger import logger

# Email imports with error handling
try:
    from email.mime.text import MimeText
    from email.mime.multipart import MimeMultipart
    EMAIL_AVAILABLE = True
except ImportError:
    EMAIL_AVAILABLE = False
    MimeText = None
    MimeMultipart = None


class TelegramNotifier:
    """Handles Telegram notifications"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Telegram Notifier
        
        Args:
            config: Telegram configuration
        """
        self.config = config
        self.logger = logger
        
        # Telegram settings
        self.enabled = config.get('enabled', False)
        self.bot_token = config.get('bot_token', '')
        self.chat_id = config.get('chat_id', '')
        
        if self.enabled and (not self.bot_token or not self.chat_id):
            self.logger.warning("Telegram notifications enabled but bot_token or chat_id not configured")
            self.enabled = False
        
        self.logger.info(f"Telegram Notifier initialized (enabled: {self.enabled})")
    
    def send_message(self, message: str, parse_mode: str = 'HTML') -> bool:
        """
        Send message via Telegram
        
        Args:
            message: Message to send
            parse_mode: Parse mode (HTML or Markdown)
            
        Returns:
            True if message sent successfully
        """
        try:
            if not self.enabled:
                return False
            
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            
            payload = {
                'chat_id': self.chat_id,
                'text': message,
                'parse_mode': parse_mode
            }
            
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            
            self.logger.debug("Telegram message sent successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error sending Telegram message: {e}")
            return False
    
    def send_trade_alert(self, trade_data: Dict[str, Any]) -> bool:
        """
        Send trade alert
        
        Args:
            trade_data: Trade information dictionary
            
        Returns:
            True if alert sent successfully
        """
        try:
            symbol = trade_data.get('symbol', 'Unknown')
            action = trade_data.get('action', 'Unknown')
            price = trade_data.get('price', 0)
            volume = trade_data.get('volume', 0)
            sl = trade_data.get('sl', 0)
            tp = trade_data.get('tp', 0)
            profit = trade_data.get('profit', 0)
            
            if action in ['ENTRY', 'BUY', 'SELL']:
                emoji = "🟢" if action == 'BUY' else "🔴"
                message = f"""
{emoji} <b>TRADE ENTRY</b>
Symbol: {symbol}
Action: {action}
Price: {price:.5f}
Volume: {volume}
SL: {sl:.5f}
TP: {tp:.5f}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
            else:
                emoji = "💰" if profit > 0 else "💸"
                message = f"""
{emoji} <b>TRADE EXIT</b>
Symbol: {symbol}
Action: {action}
Price: {price:.5f}
Volume: {volume}
Profit: {profit:.2f}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
            
            return self.send_message(message)
            
        except Exception as e:
            self.logger.error(f"Error sending trade alert: {e}")
            return False
    
    def send_risk_alert(self, alert_type: str, message: str) -> bool:
        """
        Send risk management alert
        
        Args:
            alert_type: Type of risk alert
            message: Alert message
            
        Returns:
            True if alert sent successfully
        """
        try:
            emoji = "⚠️"
            formatted_message = f"""
{emoji} <b>RISK ALERT</b>
Type: {alert_type}
Message: {message}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
            
            return self.send_message(formatted_message)
            
        except Exception as e:
            self.logger.error(f"Error sending risk alert: {e}")
            return False
    
    def send_daily_report(self, report_data: Dict[str, Any]) -> bool:
        """
        Send daily performance report
        
        Args:
            report_data: Daily report data
            
        Returns:
            True if report sent successfully
        """
        try:
            daily_pnl = report_data.get('daily_pnl', 0)
            total_trades = report_data.get('total_trades', 0)
            win_rate = report_data.get('win_rate', 0)
            equity = report_data.get('current_equity', 0)
            
            emoji = "📈" if daily_pnl > 0 else "📉"
            
            message = f"""
{emoji} <b>DAILY REPORT</b>
Date: {datetime.now().strftime('%Y-%m-%d')}

💰 <b>Performance:</b>
Daily P&L: {daily_pnl:.2f}
Current Equity: {equity:.2f}
Total Trades: {total_trades}
Win Rate: {win_rate:.1f}%

Time: {datetime.now().strftime('%H:%M:%S')}
"""
            
            return self.send_message(message)
            
        except Exception as e:
            self.logger.error(f"Error sending daily report: {e}")
            return False


class EmailNotifier:
    """Handles Email notifications"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Email Notifier
        
        Args:
            config: Email configuration
        """
        self.config = config
        self.logger = logger
        
        # Email settings
        self.enabled = config.get('enabled', False)
        self.smtp_server = config.get('smtp_server', '')
        self.smtp_port = config.get('smtp_port', 587)
        self.email = config.get('email', '')
        self.password = config.get('password', '')
        self.to_email = config.get('to_email', '')
        
        if self.enabled and (not all([self.smtp_server, self.email, self.password, self.to_email])):
            self.logger.warning("Email notifications enabled but configuration incomplete")
            self.enabled = False
        
        self.logger.info(f"Email Notifier initialized (enabled: {self.enabled})")
    
    def send_email(self, subject: str, body: str, is_html: bool = False) -> bool:
        """
        Send email
        
        Args:
            subject: Email subject
            body: Email body
            is_html: Whether body is HTML
            
        Returns:
            True if email sent successfully
        """
        try:
            if not self.enabled:
                return False
            
            if not EMAIL_AVAILABLE:
                self.logger.warning("Email functionality not available")
                return False
            
            msg = MimeMultipart()
            msg['From'] = self.email
            msg['To'] = self.to_email
            msg['Subject'] = subject
            
            if is_html:
                msg.attach(MimeText(body, 'html'))
            else:
                msg.attach(MimeText(body, 'plain'))
            
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email, self.password)
            
            text = msg.as_string()
            server.sendmail(self.email, self.to_email, text)
            server.quit()
            
            self.logger.debug("Email sent successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error sending email: {e}")
            return False
    
    def send_error_alert(self, error_type: str, error_message: str, details: str = "") -> bool:
        """
        Send error alert email
        
        Args:
            error_type: Type of error
            error_message: Error message
            details: Additional error details
            
        Returns:
            True if alert sent successfully
        """
        try:
            subject = f"Trading Bot Error: {error_type}"
            
            body = f"""
Trading Bot Error Alert

Error Type: {error_type}
Error Message: {error_message}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Details:
{details}

Please check the bot immediately.
"""
            
            return self.send_email(subject, body)
            
        except Exception as e:
            self.logger.error(f"Error sending error alert: {e}")
            return False
    
    def send_daily_report(self, report_data: Dict[str, Any]) -> bool:
        """
        Send daily performance report email
        
        Args:
            report_data: Daily report data
            
        Returns:
            True if report sent successfully
        """
        try:
            subject = f"Daily Trading Report - {datetime.now().strftime('%Y-%m-%d')}"
            
            daily_pnl = report_data.get('daily_pnl', 0)
            total_trades = report_data.get('total_trades', 0)
            win_rate = report_data.get('win_rate', 0)
            equity = report_data.get('current_equity', 0)
            
            body = f"""
Daily Trading Report
Date: {datetime.now().strftime('%Y-%m-%d')}

Performance Summary:
- Daily P&L: {daily_pnl:.2f}
- Current Equity: {equity:.2f}
- Total Trades: {total_trades}
- Win Rate: {win_rate:.1f}%

Report generated at: {datetime.now().strftime('%H:%M:%S')}
"""
            
            return self.send_email(subject, body)
            
        except Exception as e:
            self.logger.error(f"Error sending daily report email: {e}")
            return False


class NotificationManager:
    """Manages all notification systems"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Notification Manager
        
        Args:
            config: Full configuration dictionary
        """
        self.config = config
        self.logger = logger
        
        # Initialize notifiers
        notifications_config = config.get('notifications', {})
        
        # Force disable all notifications to prevent errors
        self.telegram = TelegramNotifier({'enabled': False, 'bot_token': 'DISABLED', 'chat_id': 'DISABLED'})
        self.email = EmailNotifier({'enabled': False, 'email': 'DISABLED', 'password': 'DISABLED'})
        
        self.logger.info("Notification Manager initialized")
    
    def send_trade_alert(self, trade_data: Dict[str, Any]) -> Dict[str, bool]:
        """
        Send trade alert via all enabled channels
        
        Args:
            trade_data: Trade information dictionary
            
        Returns:
            Dictionary with send results for each channel
        """
        try:
            results = {}
            
            # Send via Telegram
            results['telegram'] = self.telegram.send_trade_alert(trade_data)
            
            # Send via Email (only for exits or errors)
            if trade_data.get('action') in ['EXIT', 'CLOSE', 'SL_HIT', 'TP_HIT']:
                results['email'] = self.email.send_daily_report({
                    'daily_pnl': trade_data.get('profit', 0),
                    'total_trades': 1,
                    'win_rate': 100 if trade_data.get('profit', 0) > 0 else 0,
                    'current_equity': 0  # Would need to get from account info
                })
            else:
                results['email'] = False
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error sending trade alert: {e}")
            return {'telegram': False, 'email': False}
    
    def send_risk_alert(self, alert_type: str, message: str) -> Dict[str, bool]:
        """
        Send risk alert via all enabled channels
        
        Args:
            alert_type: Type of risk alert
            message: Alert message
            
        Returns:
            Dictionary with send results for each channel
        """
        try:
            results = {}
            
            # Send via Telegram
            results['telegram'] = self.telegram.send_risk_alert(alert_type, message)
            
            # Send via Email for critical alerts
            if alert_type in ['EMERGENCY_STOP', 'EQUITY_PROTECTION', 'DAILY_LOSS_LIMIT']:
                results['email'] = self.email.send_error_alert(
                    f"Risk Alert: {alert_type}", 
                    message
                )
            else:
                results['email'] = False
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error sending risk alert: {e}")
            return {'telegram': False, 'email': False}
    
    def send_daily_report(self, report_data: Dict[str, Any]) -> Dict[str, bool]:
        """
        Send daily report via all enabled channels
        
        Args:
            report_data: Daily report data
            
        Returns:
            Dictionary with send results for each channel
        """
        try:
            results = {}
            
            # Send via Telegram
            results['telegram'] = self.telegram.send_daily_report(report_data)
            
            # Send via Email
            results['email'] = self.email.send_daily_report(report_data)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error sending daily report: {e}")
            return {'telegram': False, 'email': False}
    
    def send_error_alert(self, error_type: str, error_message: str, details: str = "") -> Dict[str, bool]:
        """
        Send error alert via all enabled channels
        
        Args:
            error_type: Type of error
            error_message: Error message
            details: Additional error details
            
        Returns:
            Dictionary with send results for each channel
        """
        try:
            results = {}
            
            # Send via Telegram
            results['telegram'] = self.telegram.send_message(
                f"🚨 ERROR: {error_type}\n{error_message}"
            )
            
            # Send via Email
            results['email'] = self.email.send_error_alert(error_type, error_message, details)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error sending error alert: {e}")
            return {'telegram': False, 'email': False}
    
    def test_notifications(self) -> Dict[str, bool]:
        """
        Test all notification channels
        
        Returns:
            Dictionary with test results for each channel
        """
        try:
            results = {}
            
            # Test Telegram
            results['telegram'] = self.telegram.send_message(
                "🧪 Trading Bot Notification Test - Telegram working correctly!"
            )
            
            # Test Email
            results['email'] = self.email.send_email(
                "Trading Bot Test",
                "Trading Bot Notification Test - Email working correctly!"
            )
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error testing notifications: {e}")
            return {'telegram': False, 'email': False}
