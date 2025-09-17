"""
Logging system for MetaTrader 5 Trading Bot
Handles console and file logging with rotation
"""

import logging
import logging.handlers
import os
from datetime import datetime
from typing import Optional


class TradingLogger:
    """Enhanced logging system for trading bot"""
    
    def __init__(self, 
                 name: str = "TradingBot",
                 log_level: str = "INFO",
                 file_path: Optional[str] = None,
                 console_enabled: bool = True,
                 max_file_size_mb: int = 10,
                 backup_count: int = 5):
        """
        Initialize TradingLogger
        
        Args:
            name: Logger name
            log_level: Logging level
            file_path: Path to log file
            console_enabled: Enable console logging
            max_file_size_mb: Maximum log file size in MB
            backup_count: Number of backup files to keep
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, log_level.upper()))
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # Create formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s:%(lineno)d | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        simple_formatter = logging.Formatter(
            '%(asctime)s | %(levelname)s | %(message)s',
            datefmt='%H:%M:%S'
        )
        
        # Console handler
        if console_enabled:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            console_handler.setFormatter(simple_formatter)
            self.logger.addHandler(console_handler)
        
        # File handler with rotation
        if file_path:
            # Create logs directory if it doesn't exist
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            file_handler = logging.handlers.RotatingFileHandler(
                file_path,
                maxBytes=max_file_size_mb * 1024 * 1024,
                backupCount=backup_count
            )
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(detailed_formatter)
            self.logger.addHandler(file_handler)
    
    def info(self, message: str) -> None:
        """Log info message"""
        self.logger.info(message)
    
    def debug(self, message: str) -> None:
        """Log debug message"""
        self.logger.debug(message)
    
    def warning(self, message: str) -> None:
        """Log warning message"""
        self.logger.warning(message)
    
    def error(self, message: str) -> None:
        """Log error message"""
        self.logger.error(message)
    
    def critical(self, message: str) -> None:
        """Log critical message"""
        self.logger.critical(message)
    
    def trade_entry(self, symbol: str, side: str, price: float, volume: float, sl: float, tp: float) -> None:
        """Log trade entry"""
        self.info(f"TRADE ENTRY | {symbol} | {side} | Price: {price} | Volume: {volume} | SL: {sl} | TP: {tp}")
    
    def trade_exit(self, symbol: str, side: str, price: float, volume: float, pnl: float) -> None:
        """Log trade exit"""
        self.info(f"TRADE EXIT | {symbol} | {side} | Price: {price} | Volume: {volume} | PnL: {pnl:.2f}")
    
    def strategy_signal(self, symbol: str, strategy: str, signal: str, reason: str) -> None:
        """Log strategy signal"""
        self.info(f"STRATEGY SIGNAL | {symbol} | {strategy} | {signal} | Reason: {reason}")
    
    def risk_alert(self, alert_type: str, message: str) -> None:
        """Log risk management alert"""
        self.warning(f"RISK ALERT | {alert_type} | {message}")
    
    def performance_summary(self, daily_pnl: float, total_trades: int, win_rate: float) -> None:
        """Log performance summary"""
        self.info(f"PERFORMANCE | Daily PnL: {daily_pnl:.2f} | Trades: {total_trades} | Win Rate: {win_rate:.1f}%")


# Global logger instance
logger = TradingLogger()
