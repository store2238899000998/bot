"""
Risk Management System for MetaTrader 5 Trading Bot
Handles position sizing, drawdown protection, and risk limits
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from .logger import logger


class RiskManager:
    """Comprehensive risk management system"""
    
    def __init__(self, config: Dict[str, Any], mt5_connection):
        """
        Initialize Risk Manager
        
        Args:
            config: Full configuration dictionary
            mt5_connection: MT5Connection instance
        """
        self.config = config
        self.mt5 = mt5_connection
        self.logger = logger
        
        # Risk parameters
        self.risk_config = config.get('risk_management', {})
        self.max_equity_drawdown = self.risk_config.get('max_equity_drawdown_percent', 15.0)
        self.max_daily_loss = self.risk_config.get('max_daily_loss_percent', 10.0)
        self.emergency_stop_loss = self.risk_config.get('emergency_stop_loss_percent', 20.0)
        self.re_entry_cooldown = self.risk_config.get('re_entry_cooldown_minutes', 60)
        
        # Track daily performance
        self.daily_start_equity = None
        self.daily_start_time = None
        self.last_trade_time = {}
        self.symbol_daily_loss = {}
        
        # Emergency stop flags
        self.emergency_stop_active = False
        self.equity_protection_active = False
        
        self.logger.info("Risk Manager initialized")
    
    def initialize_daily_tracking(self) -> None:
        """Initialize daily tracking variables"""
        try:
            account_info = self.mt5.get_account_info()
            if account_info:
                current_time = datetime.now()
                
                # Reset daily tracking if it's a new day
                if (self.daily_start_time is None or 
                    current_time.date() != self.daily_start_time.date()):
                    
                    self.daily_start_equity = account_info['equity']
                    self.daily_start_time = current_time
                    self.symbol_daily_loss = {}
                    self.logger.info(f"Daily tracking initialized. Starting equity: {self.daily_start_equity}")
            
        except Exception as e:
            self.logger.error(f"Error initializing daily tracking: {e}")
    
    def check_risk_limits(self, symbol: str, signal: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Check if trade meets risk management criteria
        
        Args:
            symbol: Trading symbol
            signal: Trading signal dictionary
            
        Returns:
            Tuple of (is_allowed, reason)
        """
        try:
            # Initialize daily tracking if needed
            self.initialize_daily_tracking()
            
            # Check emergency stop
            if self.emergency_stop_active:
                return False, "Emergency stop is active"
            
            # Check equity protection
            if self.equity_protection_active:
                return False, "Equity protection is active"
            
            # Check daily equity drawdown
            if not self._check_daily_equity_drawdown():
                return False, "Daily equity drawdown limit exceeded"
            
            # Check symbol daily loss
            if not self._check_symbol_daily_loss(symbol):
                return False, "Symbol daily loss limit exceeded"
            
            # Check re-entry cooldown
            if not self._check_re_entry_cooldown(symbol):
                return False, "Re-entry cooldown period active"
            
            # Check existing positions
            if not self._check_max_positions_per_symbol(symbol):
                return False, "Maximum positions per symbol reached"
            
            # Check position size
            if not self._check_position_size(symbol, signal):
                return False, "Position size exceeds risk limits"
            
            return True, "Risk checks passed"
            
        except Exception as e:
            self.logger.error(f"Error checking risk limits: {e}")
            return False, f"Risk check error: {e}"
    
    def _check_daily_equity_drawdown(self) -> bool:
        """Check if daily equity drawdown is within limits"""
        try:
            if not self.daily_start_equity:
                return True
            
            account_info = self.mt5.get_account_info()
            if not account_info:
                return False
            
            current_equity = account_info['equity']
            equity_drawdown = ((self.daily_start_equity - current_equity) / self.daily_start_equity) * 100
            
            if equity_drawdown > self.max_equity_drawdown:
                self.equity_protection_active = True
                self.logger.critical(f"EQUITY PROTECTION TRIGGERED: Drawdown {equity_drawdown:.2f}% exceeds limit {self.max_equity_drawdown}%")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error checking equity drawdown: {e}")
            return False
    
    def _check_symbol_daily_loss(self, symbol: str) -> bool:
        """Check if symbol daily loss is within limits"""
        try:
            symbol_config = self.config.get('symbols', {}).get(symbol, {})
            risk_limits = symbol_config.get('risk_limits', {})
            max_daily_loss_percent = risk_limits.get('max_daily_loss_percent', 5.0)
            
            # Get current positions for symbol
            positions = self.mt5.get_current_positions(symbol)
            current_loss = sum(pos['profit'] for pos in positions if pos['profit'] < 0)
            
            # Get daily loss for symbol
            daily_loss = self.symbol_daily_loss.get(symbol, 0)
            total_symbol_loss = daily_loss + abs(current_loss)
            
            # Calculate loss as percentage of starting equity
            if self.daily_start_equity:
                loss_percent = (total_symbol_loss / self.daily_start_equity) * 100
                
                if loss_percent > max_daily_loss_percent:
                    self.logger.warning(f"Symbol {symbol} daily loss {loss_percent:.2f}% exceeds limit {max_daily_loss_percent}%")
                    return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error checking symbol daily loss: {e}")
            return True  # Allow trade if check fails
    
    def _check_re_entry_cooldown(self, symbol: str) -> bool:
        """Check if re-entry cooldown period has passed"""
        try:
            if symbol not in self.last_trade_time:
                return True
            
            last_trade = self.last_trade_time[symbol]
            time_since_last_trade = datetime.now() - last_trade
            
            if time_since_last_trade.total_seconds() < (self.re_entry_cooldown * 60):
                remaining_time = self.re_entry_cooldown - (time_since_last_trade.total_seconds() / 60)
                self.logger.info(f"Re-entry cooldown active for {symbol}. {remaining_time:.1f} minutes remaining")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error checking re-entry cooldown: {e}")
            return True
    
    def _check_max_positions_per_symbol(self, symbol: str) -> bool:
        """Check if maximum positions per symbol is not exceeded"""
        try:
            positions = self.mt5.get_current_positions(symbol)
            max_positions = self.config.get('general', {}).get('max_positions_per_symbol', 1)
            
            if len(positions) >= max_positions:
                self.logger.info(f"Maximum positions ({max_positions}) reached for {symbol}")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error checking max positions: {e}")
            return False
    
    def _check_position_size(self, symbol: str, signal: Dict[str, Any]) -> bool:
        """Check if position size is within risk limits"""
        try:
            symbol_config = self.config.get('symbols', {}).get(symbol, {})
            configured_lot_size = symbol_config.get('lot_size', 0.1)
            
            # Get account info for position sizing
            account_info = self.mt5.get_account_info()
            if not account_info:
                return False
            
            balance = account_info['balance']
            equity = account_info['equity']
            
            # Calculate maximum allowed position size based on risk
            risk_percent = 2.0  # 2% risk per trade
            max_risk_amount = balance * (risk_percent / 100)
            
            # Calculate stop loss distance
            entry_price = signal.get('entry_price', 0)
            sl = signal.get('sl', 0)
            
            if entry_price == 0 or sl == 0:
                return True  # Skip if SL not calculated
            
            # Get symbol info for pip value calculation
            symbol_info = self.mt5.get_symbol_info(symbol)
            if not symbol_info:
                return True  # Skip if symbol info not available
            
            pip_value = 0.0001 if 'JPY' not in symbol else 0.01
            sl_distance = abs(entry_price - sl)
            sl_pips = sl_distance / pip_value
            
            if sl_pips == 0:
                return True  # Skip if SL distance is zero
            
            # Calculate maximum lot size based on risk
            tick_value = symbol_info['trade_tick_value']
            max_lot_size = max_risk_amount / (sl_pips * tick_value)
            
            # Use the smaller of configured lot size and calculated max lot size
            final_lot_size = min(configured_lot_size, max_lot_size)
            
            if final_lot_size < 0.01:  # Minimum lot size
                self.logger.warning(f"Calculated lot size {final_lot_size} too small for {symbol}")
                return False
            
            # Update signal with calculated lot size
            signal['calculated_lot_size'] = final_lot_size
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error checking position size: {e}")
            return True  # Allow trade if check fails
    
    def update_trade_tracking(self, symbol: str, trade_result: Dict[str, Any]) -> None:
        """
        Update trade tracking after trade execution
        
        Args:
            symbol: Trading symbol
            trade_result: Trade execution result
        """
        try:
            # Update last trade time
            self.last_trade_time[symbol] = datetime.now()
            
            # Update daily loss tracking if trade resulted in loss
            if 'profit' in trade_result and trade_result['profit'] < 0:
                if symbol not in self.symbol_daily_loss:
                    self.symbol_daily_loss[symbol] = 0
                self.symbol_daily_loss[symbol] += abs(trade_result['profit'])
            
            self.logger.debug(f"Trade tracking updated for {symbol}")
            
        except Exception as e:
            self.logger.error(f"Error updating trade tracking: {e}")
    
    def check_emergency_conditions(self) -> bool:
        """
        Check for emergency stop conditions
        
        Returns:
            True if emergency stop should be activated
        """
        try:
            account_info = self.mt5.get_account_info()
            if not account_info:
                return False
            
            current_equity = account_info['equity']
            current_balance = account_info['balance']
            
            # Check for emergency drawdown
            if self.daily_start_equity:
                equity_drawdown = ((self.daily_start_equity - current_equity) / self.daily_start_equity) * 100
                
                if equity_drawdown > self.emergency_stop_loss:
                    self.emergency_stop_active = True
                    self.logger.critical(f"EMERGENCY STOP ACTIVATED: Equity drawdown {equity_drawdown:.2f}% exceeds emergency limit {self.emergency_stop_loss}%")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error checking emergency conditions: {e}")
            return False
    
    def get_risk_status(self) -> Dict[str, Any]:
        """
        Get current risk management status
        
        Returns:
            Dictionary with risk status information
        """
        try:
            account_info = self.mt5.get_account_info()
            if not account_info:
                return {'error': 'Unable to get account info'}
            
            current_equity = account_info['equity']
            current_balance = account_info['balance']
            
            # Calculate daily performance
            daily_pnl = 0
            daily_drawdown = 0
            
            if self.daily_start_equity:
                daily_pnl = current_equity - self.daily_start_equity
                daily_drawdown = ((self.daily_start_equity - current_equity) / self.daily_start_equity) * 100
            
            return {
                'current_equity': current_equity,
                'current_balance': current_balance,
                'daily_start_equity': self.daily_start_equity,
                'daily_pnl': daily_pnl,
                'daily_drawdown_percent': daily_drawdown,
                'emergency_stop_active': self.emergency_stop_active,
                'equity_protection_active': self.equity_protection_active,
                'symbol_daily_loss': self.symbol_daily_loss.copy(),
                'last_trade_times': {symbol: time.isoformat() for symbol, time in self.last_trade_time.items()}
            }
            
        except Exception as e:
            self.logger.error(f"Error getting risk status: {e}")
            return {'error': str(e)}
    
    def reset_daily_tracking(self) -> None:
        """Reset daily tracking (for manual reset or new day)"""
        try:
            self.symbol_daily_loss = {}
            self.daily_start_equity = None
            self.daily_start_time = None
            self.equity_protection_active = False
            self.emergency_stop_active = False
            
            self.logger.info("Daily tracking reset")
            
        except Exception as e:
            self.logger.error(f"Error resetting daily tracking: {e}")
    
    def force_emergency_stop(self) -> None:
        """Force emergency stop (for manual intervention)"""
        self.emergency_stop_active = True
        self.logger.critical("EMERGENCY STOP ACTIVATED MANUALLY")
    
    def clear_emergency_stop(self) -> None:
        """Clear emergency stop (for manual intervention)"""
        self.emergency_stop_active = False
        self.equity_protection_active = False
        self.logger.info("Emergency stop cleared manually")
