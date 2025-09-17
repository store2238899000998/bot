"""
Dynamic Lot Sizing System
ATR-based and risk percentage-based position sizing
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from .logger import logger


class DynamicSizing:
    """Dynamic lot sizing based on ATR and risk management"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Dynamic Sizing
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.logger = logger
        
        # Sizing settings
        self.sizing_settings = {
            'risk_per_trade_percent': 1.0,        # Risk 1% per trade
            'max_risk_per_trade_percent': 2.0,    # Max 2% risk per trade
            'min_lot_size': 0.01,                 # Minimum lot size
            'max_lot_size': 10.0,                 # Maximum lot size
            'atr_multiplier': 1.5,                # ATR multiplier for stop distance
            'volatility_adjustment': True,        # Adjust for volatility
            'correlation_adjustment': True,       # Adjust for correlated positions
            'equity_based_sizing': True,          # Use equity-based sizing
            'balance_based_sizing': False,        # Use balance-based sizing
            'kelly_criterion': False,             # Use Kelly criterion
            'fixed_fractional': True,             # Use fixed fractional sizing
            'volatility_scaling': 0.5             # Volatility scaling factor
        }
        
        self.logger.info("Dynamic Sizing initialized")
    
    def calculate_position_size(self, 
                               df: pd.DataFrame,
                               symbol: str,
                               signal: str,
                               entry_price: float,
                               stop_loss: float,
                               account_info: Dict[str, Any],
                               symbol_config: Dict[str, Any],
                               risk_percent: Optional[float] = None) -> Dict[str, Any]:
        """
        Calculate dynamic position size
        
        Args:
            df: OHLCV DataFrame
            symbol: Trading symbol
            signal: Trading signal
            entry_price: Entry price
            stop_loss: Stop loss price
            account_info: Account information
            symbol_config: Symbol configuration
            risk_percent: Risk percentage (optional)
            
        Returns:
            Dictionary with position sizing details
        """
        try:
            sizing_result = {
                'symbol': symbol,
                'signal': signal,
                'entry_price': entry_price,
                'stop_loss': stop_loss,
                'calculated_lot_size': 0,
                'risk_amount': 0,
                'risk_percent': 0,
                'methods_used': [],
                'adjustments': {},
                'final_recommendation': 'NO_TRADE'
            }
            
            # Get risk percentage
            if risk_percent is None:
                risk_percent = self.sizing_settings['risk_per_trade_percent']
            
            # Calculate base position size
            base_size = self._calculate_base_position_size(
                entry_price, stop_loss, account_info, risk_percent, symbol
            )
            
            if base_size <= 0:
                sizing_result['final_recommendation'] = 'INVALID_SIZE'
                return sizing_result
            
            # Apply adjustments
            adjusted_size = base_size
            adjustments = {}
            
            # Volatility adjustment
            if self.sizing_settings['volatility_adjustment']:
                vol_adjustment = self._calculate_volatility_adjustment(df, symbol)
                adjusted_size *= vol_adjustment
                adjustments['volatility'] = vol_adjustment
            
            # Correlation adjustment
            if self.sizing_settings['correlation_adjustment']:
                corr_adjustment = self._calculate_correlation_adjustment(symbol, account_info)
                adjusted_size *= corr_adjustment
                adjustments['correlation'] = corr_adjustment
            
            # Symbol-specific adjustments
            symbol_adjustment = self._calculate_symbol_adjustment(symbol, symbol_config)
            adjusted_size *= symbol_adjustment
            adjustments['symbol'] = symbol_adjustment
            
            # Apply limits
            final_size = self._apply_size_limits(adjusted_size, symbol_config)
            
            # Calculate risk amounts
            risk_amount = self._calculate_risk_amount(entry_price, stop_loss, final_size, symbol)
            actual_risk_percent = (risk_amount / account_info.get('equity', 1)) * 100
            
            sizing_result.update({
                'calculated_lot_size': final_size,
                'risk_amount': risk_amount,
                'risk_percent': actual_risk_percent,
                'methods_used': ['base_calculation', 'volatility_adjustment', 'correlation_adjustment', 'symbol_adjustment'],
                'adjustments': adjustments,
                'base_size': base_size,
                'final_recommendation': 'TRADE' if final_size >= self.sizing_settings['min_lot_size'] else 'SIZE_TOO_SMALL'
            })
            
            return sizing_result
            
        except Exception as e:
            self.logger.error(f"Error calculating position size: {e}")
            return {'error': str(e)}
    
    def _calculate_base_position_size(self, 
                                     entry_price: float, 
                                     stop_loss: float, 
                                     account_info: Dict[str, Any], 
                                     risk_percent: float,
                                     symbol: str) -> float:
        """Calculate base position size"""
        try:
            # Get account equity/balance
            if self.sizing_settings['equity_based_sizing']:
                account_value = account_info.get('equity', 0)
            else:
                account_value = account_info.get('balance', 0)
            
            if account_value <= 0:
                return 0
            
            # Calculate risk amount
            risk_amount = account_value * (risk_percent / 100)
            
            # Calculate stop distance
            stop_distance = abs(entry_price - stop_loss)
            
            if stop_distance <= 0:
                return 0
            
            # Get pip value for symbol
            pip_value = self._get_pip_value(symbol)
            
            # Calculate lot size
            # Risk = Lot Size * Stop Distance (in pips) * Pip Value
            # Lot Size = Risk / (Stop Distance * Pip Value)
            stop_distance_pips = stop_distance / pip_value
            lot_size = risk_amount / (stop_distance_pips * pip_value)
            
            return lot_size
            
        except Exception as e:
            self.logger.error(f"Error calculating base position size: {e}")
            return 0
    
    def _calculate_volatility_adjustment(self, df: pd.DataFrame, symbol: str) -> float:
        """Calculate volatility adjustment factor"""
        try:
            if len(df) < 20:
                return 1.0
            
            # Calculate ATR
            atr = self._calculate_atr(df, 14)
            current_atr = atr.iloc[-1]
            avg_atr = atr.tail(50).mean()
            
            if avg_atr <= 0:
                return 1.0
            
            # Volatility ratio
            vol_ratio = current_atr / avg_atr
            
            # Adjustment factor (higher volatility = smaller size)
            # Use scaling factor to moderate the adjustment
            scaling = self.sizing_settings['volatility_scaling']
            adjustment = 1.0 / (1.0 + (vol_ratio - 1.0) * scaling)
            
            # Limit adjustment to reasonable range
            adjustment = max(0.5, min(1.5, adjustment))
            
            return adjustment
            
        except Exception as e:
            self.logger.error(f"Error calculating volatility adjustment: {e}")
            return 1.0
    
    def _calculate_correlation_adjustment(self, symbol: str, account_info: Dict[str, Any]) -> float:
        """Calculate correlation adjustment for portfolio risk"""
        try:
            # This is a simplified correlation adjustment
            # In a real implementation, you would calculate actual correlations
            
            # Get current positions (simplified)
            current_positions = account_info.get('positions', [])
            
            if not current_positions:
                return 1.0
            
            # Count positions in similar currency pairs
            base_currency = symbol[:3]
            quote_currency = symbol[3:6]
            
            similar_positions = 0
            for position in current_positions:
                pos_symbol = position.get('symbol', '')
                if (pos_symbol[:3] == base_currency or 
                    pos_symbol[:3] == quote_currency or
                    pos_symbol[3:6] == base_currency or 
                    pos_symbol[3:6] == quote_currency):
                    similar_positions += 1
            
            # Reduce size if many similar positions
            if similar_positions >= 3:
                return 0.7  # 30% reduction
            elif similar_positions >= 2:
                return 0.85  # 15% reduction
            else:
                return 1.0
                
        except Exception as e:
            self.logger.error(f"Error calculating correlation adjustment: {e}")
            return 1.0
    
    def _calculate_symbol_adjustment(self, symbol: str, symbol_config: Dict[str, Any]) -> float:
        """Calculate symbol-specific adjustment"""
        try:
            # Get configured lot size
            configured_lot = symbol_config.get('lot_size', 0.1)
            
            # Get risk limits
            risk_limits = symbol_config.get('risk_limits', {})
            max_daily_loss_percent = risk_limits.get('max_daily_loss_percent', 5.0)
            
            # Adjust based on risk tolerance
            if max_daily_loss_percent <= 3.0:
                # Conservative symbol
                return 0.8
            elif max_daily_loss_percent <= 5.0:
                # Normal symbol
                return 1.0
            else:
                # Aggressive symbol
                return 1.2
                
        except Exception as e:
            self.logger.error(f"Error calculating symbol adjustment: {e}")
            return 1.0
    
    def _apply_size_limits(self, lot_size: float, symbol_config: Dict[str, Any]) -> float:
        """Apply position size limits"""
        try:
            # Get symbol-specific limits
            symbol_max_lot = symbol_config.get('max_lot_size', self.sizing_settings['max_lot_size'])
            symbol_min_lot = symbol_config.get('min_lot_size', self.sizing_settings['min_lot_size'])
            
            # Apply limits
            limited_size = max(symbol_min_lot, min(symbol_max_lot, lot_size))
            
            # Round to appropriate precision
            if limited_size < 1.0:
                # Micro lots
                limited_size = round(limited_size, 2)
            else:
                # Standard lots
                limited_size = round(limited_size, 1)
            
            return limited_size
            
        except Exception as e:
            self.logger.error(f"Error applying size limits: {e}")
            return 0
    
    def _calculate_risk_amount(self, entry_price: float, stop_loss: float, lot_size: float, symbol: str) -> float:
        """Calculate actual risk amount"""
        try:
            pip_value = self._get_pip_value(symbol)
            stop_distance_pips = abs(entry_price - stop_loss) / pip_value
            risk_amount = lot_size * stop_distance_pips * pip_value
            
            return risk_amount
            
        except Exception as e:
            self.logger.error(f"Error calculating risk amount: {e}")
            return 0
    
    def _get_pip_value(self, symbol: str) -> float:
        """Get pip value for symbol"""
        try:
            # Simplified pip value calculation
            if 'JPY' in symbol:
                return 0.01  # 1 pip = 0.01 for JPY pairs
            else:
                return 0.0001  # 1 pip = 0.0001 for other pairs
                
        except Exception as e:
            self.logger.error(f"Error getting pip value: {e}")
            return 0.0001
    
    def _calculate_atr(self, df: pd.DataFrame, period: int) -> pd.Series:
        """Calculate ATR indicator"""
        try:
            high = df['high']
            low = df['low']
            close = df['close']
            
            tr1 = high - low
            tr2 = abs(high - close.shift(1))
            tr3 = abs(low - close.shift(1))
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            
            atr = tr.rolling(window=period).mean()
            return atr
            
        except Exception as e:
            self.logger.error(f"Error calculating ATR: {e}")
            return pd.Series([0] * len(df))
    
    def calculate_kelly_criterion_size(self, 
                                      win_rate: float, 
                                      avg_win: float, 
                                      avg_loss: float, 
                                      account_value: float) -> float:
        """
        Calculate position size using Kelly Criterion
        
        Args:
            win_rate: Win rate (0-1)
            avg_win: Average winning trade
            avg_loss: Average losing trade
            account_value: Account value
            
        Returns:
            Kelly criterion position size
        """
        try:
            if avg_loss == 0 or win_rate <= 0 or win_rate >= 1:
                return 0
            
            # Kelly percentage
            kelly_percent = win_rate - ((1 - win_rate) / (avg_win / avg_loss))
            
            # Conservative Kelly (use fraction of Kelly)
            conservative_kelly = kelly_percent * 0.25  # 25% of Kelly
            
            # Calculate position size
            position_size = account_value * conservative_kelly
            
            return max(0, position_size)
            
        except Exception as e:
            self.logger.error(f"Error calculating Kelly criterion size: {e}")
            return 0
    
    def get_portfolio_risk_assessment(self, account_info: Dict[str, Any]) -> Dict[str, Any]:
        """Get portfolio risk assessment"""
        try:
            current_equity = account_info.get('equity', 0)
            current_balance = account_info.get('balance', 0)
            margin = account_info.get('margin', 0)
            
            # Calculate margin level
            margin_level = (current_equity / margin) * 100 if margin > 0 else 0
            
            # Calculate free margin
            free_margin = account_info.get('margin_free', 0)
            
            # Risk assessment
            risk_level = 'LOW'
            if margin_level < 200:
                risk_level = 'HIGH'
            elif margin_level < 400:
                risk_level = 'MEDIUM'
            
            return {
                'margin_level': margin_level,
                'free_margin': free_margin,
                'risk_level': risk_level,
                'recommended_max_risk': self._get_recommended_max_risk(margin_level)
            }
            
        except Exception as e:
            self.logger.error(f"Error getting portfolio risk assessment: {e}")
            return {'error': str(e)}
    
    def _get_recommended_max_risk(self, margin_level: float) -> float:
        """Get recommended maximum risk based on margin level"""
        try:
            if margin_level < 200:
                return 0.5  # 0.5% max risk
            elif margin_level < 400:
                return 1.0  # 1% max risk
            elif margin_level < 600:
                return 1.5  # 1.5% max risk
            else:
                return 2.0  # 2% max risk
                
        except Exception as e:
            self.logger.error(f"Error getting recommended max risk: {e}")
            return 1.0
    
    def validate_position_size(self, 
                              lot_size: float, 
                              symbol: str, 
                              account_info: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate position size before execution"""
        try:
            # Check minimum size
            if lot_size < self.sizing_settings['min_lot_size']:
                return False, f"Lot size too small: {lot_size}"
            
            # Check maximum size
            if lot_size > self.sizing_settings['max_lot_size']:
                return False, f"Lot size too large: {lot_size}"
            
            # Check margin requirements (simplified)
            free_margin = account_info.get('margin_free', 0)
            required_margin = lot_size * 100000 * 0.01  # Simplified margin calculation
            
            if required_margin > free_margin:
                return False, f"Insufficient margin: required {required_margin}, available {free_margin}"
            
            return True, "Position size valid"
            
        except Exception as e:
            self.logger.error(f"Error validating position size: {e}")
            return False, f"Validation error: {e}"
