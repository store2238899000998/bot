"""
Kill Switch and Pause Logic System
Advanced risk management with automatic trading suspension
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from .logger import logger


class KillSwitch:
    """Advanced kill switch and pause logic system"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Kill Switch
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.logger = logger
        
        # Kill switch settings
        self.kill_switch_settings = {
            'consecutive_loss_limit': 3,           # Max consecutive losses
            'daily_loss_percent': 5.0,             # Daily loss percentage limit
            'equity_drawdown_percent': 15.0,       # Equity drawdown limit
            'max_trades_per_hour': 5,              # Max trades per hour
            'max_trades_per_day': 20,              # Max trades per day
            'win_rate_threshold': 30.0,            # Minimum win rate %
            'pause_after_loss_minutes': 60,        # Pause after loss
            'emergency_stop_loss_percent': 20.0,   # Emergency stop limit
            'recovery_period_hours': 24,           # Recovery period after kill switch
            'max_spread_threshold': 0.0005,        # Max spread threshold
            'min_volume_threshold': 0.3,           # Min volume threshold
            'volatility_spike_threshold': 3.0      # Volatility spike threshold
        }
        
        # State tracking
        self.kill_switch_active = False
        self.pause_active = False
        self.emergency_stop_active = False
        self.recovery_mode = False
        
        # Performance tracking
        self.trading_stats = {
            'consecutive_losses': 0,
            'consecutive_wins': 0,
            'daily_trades': 0,
            'hourly_trades': 0,
            'daily_pnl': 0.0,
            'session_start_equity': 0.0,
            'max_equity': 0.0,
            'current_drawdown': 0.0,
            'last_loss_time': None,
            'last_trade_time': None,
            'trades_today': [],
            'trades_this_hour': []
        }
        
        self.logger.info("Kill Switch initialized")
    
    def check_kill_switch_conditions(self, 
                                   account_info: Dict[str, Any],
                                   market_conditions: Dict[str, Any],
                                   current_time: Optional[datetime] = None) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Check all kill switch conditions
        
        Args:
            account_info: Account information
            market_conditions: Current market conditions
            current_time: Current time (defaults to now)
            
        Returns:
            Tuple of (should_activate, reason, details)
        """
        try:
            if current_time is None:
                current_time = datetime.now()
            
            # Reset hourly/daily counters if needed
            self._reset_counters_if_needed(current_time)
            
            # Update trading stats
            self._update_trading_stats(account_info, current_time)
            
            kill_switch_details = {
                'timestamp': current_time.isoformat(),
                'conditions_checked': [],
                'risk_level': 'LOW',
                'recommendation': 'CONTINUE_TRADING'
            }
            
            # Check consecutive losses
            consecutive_loss_trigger, consecutive_reason = self._check_consecutive_losses()
            kill_switch_details['conditions_checked'].append({
                'condition': 'consecutive_losses',
                'triggered': consecutive_loss_trigger,
                'reason': consecutive_reason
            })
            
            # Check daily loss limit
            daily_loss_trigger, daily_loss_reason = self._check_daily_loss_limit(account_info)
            kill_switch_details['conditions_checked'].append({
                'condition': 'daily_loss_limit',
                'triggered': daily_loss_trigger,
                'reason': daily_loss_reason
            })
            
            # Check equity drawdown
            drawdown_trigger, drawdown_reason = self._check_equity_drawdown(account_info)
            kill_switch_details['conditions_checked'].append({
                'condition': 'equity_drawdown',
                'triggered': drawdown_trigger,
                'reason': drawdown_reason
            })
            
            # Check trade frequency limits
            frequency_trigger, frequency_reason = self._check_trade_frequency()
            kill_switch_details['conditions_checked'].append({
                'condition': 'trade_frequency',
                'triggered': frequency_trigger,
                'reason': frequency_reason
            })
            
            # Check win rate
            win_rate_trigger, win_rate_reason = self._check_win_rate()
            kill_switch_details['conditions_checked'].append({
                'condition': 'win_rate',
                'triggered': win_rate_trigger,
                'reason': win_rate_reason
            })
            
            # Check market conditions
            market_trigger, market_reason = self._check_market_conditions(market_conditions)
            kill_switch_details['conditions_checked'].append({
                'condition': 'market_conditions',
                'triggered': market_trigger,
                'reason': market_reason
            })
            
            # Check emergency stop conditions
            emergency_trigger, emergency_reason = self._check_emergency_conditions(account_info)
            kill_switch_details['conditions_checked'].append({
                'condition': 'emergency_stop',
                'triggered': emergency_trigger,
                'reason': emergency_reason
            })
            
            # Determine overall recommendation
            triggered_conditions = [condition for condition in kill_switch_details['conditions_checked'] 
                                  if condition['triggered']]
            
            if emergency_trigger:
                kill_switch_details['risk_level'] = 'CRITICAL'
                kill_switch_details['recommendation'] = 'EMERGENCY_STOP'
                return True, f"EMERGENCY STOP: {emergency_reason}", kill_switch_details
            
            elif len(triggered_conditions) >= 2:
                kill_switch_details['risk_level'] = 'HIGH'
                kill_switch_details['recommendation'] = 'ACTIVATE_KILL_SWITCH'
                reasons = [condition['reason'] for condition in triggered_conditions]
                return True, f"KILL SWITCH: {', '.join(reasons)}", kill_switch_details
            
            elif len(triggered_conditions) == 1:
                kill_switch_details['risk_level'] = 'MEDIUM'
                kill_switch_details['recommendation'] = 'PAUSE_TRADING'
                return False, f"PAUSE RECOMMENDED: {triggered_conditions[0]['reason']}", kill_switch_details
            
            else:
                kill_switch_details['risk_level'] = 'LOW'
                kill_switch_details['recommendation'] = 'CONTINUE_TRADING'
                return False, "All conditions normal", kill_switch_details
            
        except Exception as e:
            self.logger.error(f"Error checking kill switch conditions: {e}")
            return True, f"Kill switch check error: {e}", {}
    
    def _reset_counters_if_needed(self, current_time: datetime) -> None:
        """Reset hourly and daily counters if needed"""
        try:
            # Reset hourly counter
            if (self.trading_stats['last_trade_time'] is None or 
                current_time - self.trading_stats['last_trade_time'] > timedelta(hours=1)):
                self.trading_stats['hourly_trades'] = 0
                self.trading_stats['trades_this_hour'] = []
            
            # Reset daily counter
            if (self.trading_stats['last_trade_time'] is None or 
                current_time.date() != self.trading_stats['last_trade_time'].date()):
                self.trading_stats['daily_trades'] = 0
                self.trading_stats['trades_today'] = []
                self.trading_stats['daily_pnl'] = 0.0
                self.trading_stats['session_start_equity'] = 0.0
            
        except Exception as e:
            self.logger.error(f"Error resetting counters: {e}")
    
    def _update_trading_stats(self, account_info: Dict[str, Any], current_time: datetime) -> None:
        """Update trading statistics"""
        try:
            current_equity = account_info.get('equity', 0)
            current_balance = account_info.get('balance', current_equity)
            
            # Update session start equity if not set
            if self.trading_stats['session_start_equity'] == 0:
                self.trading_stats['session_start_equity'] = current_equity
                self.trading_stats['max_equity'] = current_equity
            
            # Update max equity
            if current_equity > self.trading_stats['max_equity']:
                self.trading_stats['max_equity'] = current_equity
            
            # Calculate current drawdown
            if self.trading_stats['max_equity'] > 0:
                self.trading_stats['current_drawdown'] = (
                    (self.trading_stats['max_equity'] - current_equity) / 
                    self.trading_stats['max_equity']
                ) * 100
            
        except Exception as e:
            self.logger.error(f"Error updating trading stats: {e}")
    
    def _check_consecutive_losses(self) -> Tuple[bool, str]:
        """Check consecutive loss condition"""
        try:
            limit = self.kill_switch_settings['consecutive_loss_limit']
            current_losses = self.trading_stats['consecutive_losses']
            
            if current_losses >= limit:
                return True, f"Consecutive losses: {current_losses}/{limit}"
            else:
                return False, f"Consecutive losses: {current_losses}/{limit}"
                
        except Exception as e:
            self.logger.error(f"Error checking consecutive losses: {e}")
            return False, "Error checking consecutive losses"
    
    def _check_daily_loss_limit(self, account_info: Dict[str, Any]) -> Tuple[bool, str]:
        """Check daily loss limit"""
        try:
            current_equity = account_info.get('equity', 0)
            session_start = self.trading_stats['session_start_equity']
            
            if session_start > 0:
                daily_loss_percent = ((session_start - current_equity) / session_start) * 100
                limit = self.kill_switch_settings['daily_loss_percent']
                
                if daily_loss_percent >= limit:
                    return True, f"Daily loss: {daily_loss_percent:.2f}% (limit: {limit}%)"
                else:
                    return False, f"Daily loss: {daily_loss_percent:.2f}% (limit: {limit}%)"
            
            return False, "No session data available"
            
        except Exception as e:
            self.logger.error(f"Error checking daily loss limit: {e}")
            return False, "Error checking daily loss limit"
    
    def _check_equity_drawdown(self, account_info: Dict[str, Any]) -> Tuple[bool, str]:
        """Check equity drawdown"""
        try:
            current_drawdown = self.trading_stats['current_drawdown']
            limit = self.kill_switch_settings['equity_drawdown_percent']
            
            if current_drawdown >= limit:
                return True, f"Equity drawdown: {current_drawdown:.2f}% (limit: {limit}%)"
            else:
                return False, f"Equity drawdown: {current_drawdown:.2f}% (limit: {limit}%)"
                
        except Exception as e:
            self.logger.error(f"Error checking equity drawdown: {e}")
            return False, "Error checking equity drawdown"
    
    def _check_trade_frequency(self) -> Tuple[bool, str]:
        """Check trade frequency limits"""
        try:
            hourly_trades = self.trading_stats['hourly_trades']
            daily_trades = self.trading_stats['daily_trades']
            
            max_hourly = self.kill_switch_settings['max_trades_per_hour']
            max_daily = self.kill_switch_settings['max_trades_per_day']
            
            if hourly_trades >= max_hourly:
                return True, f"Hourly trades: {hourly_trades}/{max_hourly}"
            elif daily_trades >= max_daily:
                return True, f"Daily trades: {daily_trades}/{max_daily}"
            else:
                return False, f"Trades: {hourly_trades}/{max_hourly} hourly, {daily_trades}/{max_daily} daily"
                
        except Exception as e:
            self.logger.error(f"Error checking trade frequency: {e}")
            return False, "Error checking trade frequency"
    
    def _check_win_rate(self) -> Tuple[bool, str]:
        """Check win rate condition"""
        try:
            trades_today = self.trading_stats['trades_today']
            
            if len(trades_today) < 5:  # Need minimum trades for reliable win rate
                return False, f"Insufficient trades for win rate: {len(trades_today)}"
            
            winning_trades = sum(1 for trade in trades_today if trade.get('profit', 0) > 0)
            win_rate = (winning_trades / len(trades_today)) * 100
            threshold = self.kill_switch_settings['win_rate_threshold']
            
            if win_rate < threshold:
                return True, f"Win rate: {win_rate:.1f}% (threshold: {threshold}%)"
            else:
                return False, f"Win rate: {win_rate:.1f}% (threshold: {threshold}%)"
                
        except Exception as e:
            self.logger.error(f"Error checking win rate: {e}")
            return False, "Error checking win rate"
    
    def _check_market_conditions(self, market_conditions: Dict[str, Any]) -> Tuple[bool, str]:
        """Check market condition filters"""
        try:
            issues = []
            
            # Check spread
            current_spread = market_conditions.get('spread', 0)
            max_spread = self.kill_switch_settings['max_spread_threshold']
            if current_spread > max_spread:
                issues.append(f"High spread: {current_spread:.5f}")
            
            # Check volume
            volume_ratio = market_conditions.get('volume_ratio', 1.0)
            min_volume = self.kill_switch_settings['min_volume_threshold']
            if volume_ratio < min_volume:
                issues.append(f"Low volume: {volume_ratio:.2f}")
            
            # Check volatility
            volatility_ratio = market_conditions.get('volatility_ratio', 1.0)
            max_volatility = self.kill_switch_settings['volatility_spike_threshold']
            if volatility_ratio > max_volatility:
                issues.append(f"High volatility: {volatility_ratio:.2f}")
            
            if issues:
                return True, f"Market conditions: {', '.join(issues)}"
            else:
                return False, "Market conditions acceptable"
                
        except Exception as e:
            self.logger.error(f"Error checking market conditions: {e}")
            return False, "Error checking market conditions"
    
    def _check_emergency_conditions(self, account_info: Dict[str, Any]) -> Tuple[bool, str]:
        """Check emergency stop conditions"""
        try:
            current_equity = account_info.get('equity', 0)
            session_start = self.trading_stats['session_start_equity']
            
            if session_start > 0:
                loss_percent = ((session_start - current_equity) / session_start) * 100
                emergency_limit = self.kill_switch_settings['emergency_stop_loss_percent']
                
                if loss_percent >= emergency_limit:
                    return True, f"EMERGENCY: {loss_percent:.2f}% loss (limit: {emergency_limit}%)"
            
            return False, "No emergency conditions"
            
        except Exception as e:
            self.logger.error(f"Error checking emergency conditions: {e}")
            return False, "Error checking emergency conditions"
    
    def record_trade_result(self, trade_data: Dict[str, Any]) -> None:
        """Record trade result for statistics"""
        try:
            current_time = datetime.now()
            profit = trade_data.get('profit', 0)
            
            # Update consecutive counters
            if profit > 0:
                self.trading_stats['consecutive_wins'] += 1
                self.trading_stats['consecutive_losses'] = 0
            else:
                self.trading_stats['consecutive_losses'] += 1
                self.trading_stats['consecutive_wins'] = 0
                self.trading_stats['last_loss_time'] = current_time
            
            # Update trade counts
            self.trading_stats['hourly_trades'] += 1
            self.trading_stats['daily_trades'] += 1
            
            # Update trade lists
            self.trading_stats['trades_today'].append(trade_data)
            self.trading_stats['trades_this_hour'].append(trade_data)
            
            # Update daily PnL
            self.trading_stats['daily_pnl'] += profit
            
            # Update last trade time
            self.trading_stats['last_trade_time'] = current_time
            
            self.logger.info(f"Trade result recorded: {profit:.2f} profit, consecutive losses: {self.trading_stats['consecutive_losses']}")
            
        except Exception as e:
            self.logger.error(f"Error recording trade result: {e}")
    
    def activate_kill_switch(self, reason: str) -> None:
        """Activate kill switch"""
        try:
            self.kill_switch_active = True
            self.kill_switch_activation_time = datetime.now()
            self.kill_switch_reason = reason
            
            self.logger.critical(f"KILL SWITCH ACTIVATED: {reason}")
            
        except Exception as e:
            self.logger.error(f"Error activating kill switch: {e}")
    
    def activate_pause(self, reason: str, duration_minutes: int = 60) -> None:
        """Activate trading pause"""
        try:
            self.pause_active = True
            self.pause_start_time = datetime.now()
            self.pause_duration = timedelta(minutes=duration_minutes)
            self.pause_reason = reason
            
            self.logger.warning(f"TRADING PAUSED: {reason} (duration: {duration_minutes} minutes)")
            
        except Exception as e:
            self.logger.error(f"Error activating pause: {e}")
    
    def check_pause_expiry(self) -> bool:
        """Check if pause has expired"""
        try:
            if not self.pause_active:
                return False
            
            if datetime.now() - self.pause_start_time >= self.pause_duration:
                self.pause_active = False
                self.logger.info("Trading pause expired - resuming normal operation")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error checking pause expiry: {e}")
            return False
    
    def check_kill_switch_recovery(self) -> bool:
        """Check if kill switch can be deactivated after recovery period"""
        try:
            if not self.kill_switch_active:
                return False
            
            recovery_hours = self.kill_switch_settings['recovery_period_hours']
            recovery_time = self.kill_switch_activation_time + timedelta(hours=recovery_hours)
            
            if datetime.now() >= recovery_time:
                # Additional recovery checks
                if self.trading_stats['consecutive_losses'] == 0:
                    self.kill_switch_active = False
                    self.logger.info("Kill switch deactivated after recovery period")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error checking kill switch recovery: {e}")
            return False
    
    def get_kill_switch_status(self) -> Dict[str, Any]:
        """Get current kill switch status"""
        try:
            return {
                'kill_switch_active': self.kill_switch_active,
                'pause_active': self.pause_active,
                'emergency_stop_active': self.emergency_stop_active,
                'recovery_mode': self.recovery_mode,
                'trading_stats': self.trading_stats.copy(),
                'kill_switch_reason': getattr(self, 'kill_switch_reason', None),
                'pause_reason': getattr(self, 'pause_reason', None),
                'activation_time': getattr(self, 'kill_switch_activation_time', None).isoformat() if hasattr(self, 'kill_switch_activation_time') else None
            }
            
        except Exception as e:
            self.logger.error(f"Error getting kill switch status: {e}")
            return {'error': str(e)}
    
    def is_trading_allowed(self) -> Tuple[bool, str]:
        """Check if trading is currently allowed"""
        try:
            # Check kill switch
            if self.kill_switch_active:
                return False, f"Kill switch active: {getattr(self, 'kill_switch_reason', 'Unknown')}"
            
            # Check pause
            if self.pause_active:
                remaining_time = self.pause_duration - (datetime.now() - self.pause_start_time)
                return False, f"Trading paused: {getattr(self, 'pause_reason', 'Unknown')} (remaining: {remaining_time})"
            
            # Check emergency stop
            if self.emergency_stop_active:
                return False, "Emergency stop active"
            
            return True, "Trading allowed"
            
        except Exception as e:
            self.logger.error(f"Error checking if trading allowed: {e}")
            return False, f"Error checking trading status: {e}"
    
    def manual_override(self, action: str, reason: str = "Manual override") -> None:
        """Manual override of kill switch/pause"""
        try:
            if action.upper() == 'ACTIVATE_KILL_SWITCH':
                self.activate_kill_switch(f"Manual: {reason}")
            elif action.upper() == 'ACTIVATE_PAUSE':
                self.activate_pause(f"Manual: {reason}")
            elif action.upper() == 'DEACTIVATE_KILL_SWITCH':
                self.kill_switch_active = False
                self.logger.info(f"Kill switch manually deactivated: {reason}")
            elif action.upper() == 'DEACTIVATE_PAUSE':
                self.pause_active = False
                self.logger.info(f"Pause manually deactivated: {reason}")
            else:
                self.logger.warning(f"Unknown manual override action: {action}")
                
        except Exception as e:
            self.logger.error(f"Error in manual override: {e}")
