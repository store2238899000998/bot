"""
Strategy Engine for MetaTrader 5 Trading Bot
Implements adaptive trend/range and breakout strategies
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from abc import ABC, abstractmethod
from .logger import logger


class BaseStrategy(ABC):
    """Base class for all trading strategies"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize base strategy
        
        Args:
            config: Strategy configuration
        """
        self.config = config
        self.logger = logger
    
    @abstractmethod
    def analyze(self, df: pd.DataFrame, symbol: str) -> Dict[str, Any]:
        """
        Analyze market data and generate trading signal
        
        Args:
            df: OHLCV DataFrame with technical indicators
            symbol: Trading symbol
            
        Returns:
            Dictionary with signal information
        """
        pass
    
    def calculate_sl_tp_levels(self, 
                              symbol: str,
                              signal: str,
                              entry_price: float,
                              symbol_config: Dict[str, Any]) -> Tuple[float, List[float]]:
        """
        Calculate stop loss and take profit levels
        
        Args:
            symbol: Trading symbol
            signal: Trading signal ('BUY' or 'SELL')
            entry_price: Entry price
            symbol_config: Symbol configuration
            
        Returns:
            Tuple of (stop_loss, [tp1, tp2, tp3, tp4])
        """
        try:
            risk_limits = symbol_config.get('risk_limits', {})
            sl_pips = risk_limits.get('stop_loss_pips', 50)
            tp_pips = risk_limits.get('take_profit_pips', [100, 200, 300, 400])
            
            # Get pip value based on symbol
            pip_value = self._get_pip_value(symbol)
            
            if signal == 'BUY':
                sl = entry_price - (sl_pips * pip_value)
                tp_levels = [entry_price + (tp * pip_value) for tp in tp_pips]
            else:  # SELL
                sl = entry_price + (sl_pips * pip_value)
                tp_levels = [entry_price - (tp * pip_value) for tp in tp_pips]
            
            return sl, tp_levels
            
        except Exception as e:
            self.logger.error(f"Error calculating SL/TP levels: {e}")
            return 0, []
    
    def _get_pip_value(self, symbol: str) -> float:
        """Get pip value for symbol"""
        if 'JPY' in symbol:
            return 0.01
        else:
            return 0.0001


class AdaptiveTrendRangeStrategy(BaseStrategy):
    """Adaptive Trend/Range Strategy for major forex pairs"""
    
    def analyze(self, df: pd.DataFrame, symbol: str) -> Dict[str, Any]:
        """
        Analyze market using adaptive trend/range strategy
        
        Args:
            df: OHLCV DataFrame with technical indicators
            symbol: Trading symbol
            
        Returns:
            Signal dictionary
        """
        try:
            if len(df) < 50:
                return {'signal': 'HOLD', 'reason': 'Insufficient data'}
            
            # Get latest values
            current_price = df['close'].iloc[-1]
            ema_50 = df['EMA_50'].iloc[-1]
            adx = df['ADX_14'].iloc[-1]
            rsi = df['RSI_14'].iloc[-1]
            
            # Get strategy parameters
            adx_trend_threshold = self.config.get('adx_trend_threshold', 25)
            adx_range_threshold = self.config.get('adx_range_threshold', 20)
            rsi_oversold = self.config.get('rsi_oversold', 30)
            rsi_overbought = self.config.get('rsi_overbought', 70)
            
            # Determine market condition
            if adx > adx_trend_threshold:
                market_condition = 'TRENDING'
                # Trending strategy
                if current_price > ema_50:
                    signal = 'BUY'
                    reason = f'Trending market (ADX: {adx:.1f}), Price above EMA50'
                elif current_price < ema_50:
                    signal = 'SELL'
                    reason = f'Trending market (ADX: {adx:.1f}), Price below EMA50'
                else:
                    signal = 'HOLD'
                    reason = f'Trending market but price at EMA50'
            
            elif adx < adx_range_threshold:
                market_condition = 'RANGING'
                # Ranging strategy
                if rsi < rsi_oversold:
                    signal = 'BUY'
                    reason = f'Ranging market (ADX: {adx:.1f}), RSI oversold ({rsi:.1f})'
                elif rsi > rsi_overbought:
                    signal = 'SELL'
                    reason = f'Ranging market (ADX: {adx:.1f}), RSI overbought ({rsi:.1f})'
                else:
                    signal = 'HOLD'
                    reason = f'Ranging market, RSI neutral ({rsi:.1f})'
            
            else:
                market_condition = 'TRANSITIONAL'
                signal = 'HOLD'
                reason = f'Transitional market (ADX: {adx:.1f})'
            
            # Calculate confidence score
            confidence = self._calculate_confidence(df, signal, market_condition)
            
            return {
                'signal': signal,
                'reason': reason,
                'market_condition': market_condition,
                'confidence': confidence,
                'entry_price': current_price,
                'indicators': {
                    'price': current_price,
                    'ema_50': ema_50,
                    'adx': adx,
                    'rsi': rsi
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error in adaptive trend/range analysis: {e}")
            return {'signal': 'HOLD', 'reason': f'Analysis error: {e}'}
    
    def _calculate_confidence(self, df: pd.DataFrame, signal: str, market_condition: str) -> float:
        """Calculate signal confidence score (0-100)"""
        try:
            confidence = 50.0  # Base confidence
            
            if market_condition == 'TRENDING':
                # Higher confidence in trending markets
                adx = df['ADX_14'].iloc[-1]
                confidence += min(adx - 25, 25)  # Up to 25 points for strong trend
                
                # Check for trend consistency
                ema_50 = df['EMA_50'].iloc[-1]
                price = df['close'].iloc[-1]
                
                if signal == 'BUY' and price > ema_50:
                    confidence += 10
                elif signal == 'SELL' and price < ema_50:
                    confidence += 10
            
            elif market_condition == 'RANGING':
                # Moderate confidence in ranging markets
                rsi = df['RSI_14'].iloc[-1]
                
                if signal == 'BUY' and rsi < 30:
                    confidence += (30 - rsi) * 0.5
                elif signal == 'SELL' and rsi > 70:
                    confidence += (rsi - 70) * 0.5
            
            # Check for recent volatility
            atr = df['ATR_14'].iloc[-1]
            atr_avg = df['ATR_14'].tail(10).mean()
            
            if atr > atr_avg * 1.2:
                confidence -= 10  # Reduce confidence in high volatility
            
            return max(0, min(100, confidence))
            
        except Exception as e:
            self.logger.error(f"Error calculating confidence: {e}")
            return 50.0


class BreakoutVolatilityStrategy(BaseStrategy):
    """Breakout Strategy with Volatility Filtering for XAUUSD"""
    
    def analyze(self, df: pd.DataFrame, symbol: str) -> Dict[str, Any]:
        """
        Analyze market using breakout strategy
        
        Args:
            df: OHLCV DataFrame with technical indicators
            symbol: Trading symbol
            
        Returns:
            Signal dictionary
        """
        try:
            if len(df) < 30:
                return {'signal': 'HOLD', 'reason': 'Insufficient data'}
            
            # Get latest values
            current_price = df['close'].iloc[-1]
            bb_width = df['BB_Width'].iloc[-1]
            atr = df['ATR_14'].iloc[-1]
            atr_avg = df['ATR_Avg'].iloc[-1]
            range_high = df['Range_High'].iloc[-1]
            range_low = df['Range_Low'].iloc[-1]
            range_width = df['Range_Width'].iloc[-1]
            
            # Get strategy parameters
            bb_width_threshold = self.config.get('bb_width_threshold', 0.5)
            atr_threshold_multiplier = self.config.get('atr_threshold_multiplier', 0.8)
            breakout_buffer_pips = self.config.get('breakout_buffer_pips', 5)
            
            # Check for consolidation (tight range)
            is_consolidating = (
                bb_width < bb_width_threshold and 
                atr < atr_avg * atr_threshold_multiplier
            )
            
            if not is_consolidating:
                return {
                    'signal': 'HOLD',
                    'reason': f'No consolidation detected (BB Width: {bb_width:.2f}, ATR: {atr:.4f})',
                    'market_condition': 'EXPANDING'
                }
            
            # Calculate breakout levels
            pip_value = self._get_pip_value(symbol)
            breakout_buffer = breakout_buffer_pips * pip_value
            
            buy_stop_level = range_high + breakout_buffer
            sell_stop_level = range_low - breakout_buffer
            
            # Check for breakout signals
            breakout_signals = []
            
            if current_price >= buy_stop_level:
                breakout_signals.append({
                    'signal': 'BUY_STOP',
                    'level': buy_stop_level,
                    'reason': f'Bullish breakout above range high ({range_high:.5f})'
                })
            
            if current_price <= sell_stop_level:
                breakout_signals.append({
                    'signal': 'SELL_STOP',
                    'level': sell_stop_level,
                    'reason': f'Bearish breakout below range low ({range_low:.5f})'
                })
            
            # Calculate confidence
            confidence = self._calculate_breakout_confidence(df, range_width, atr)
            
            return {
                'signal': 'BREAKOUT_SETUP',
                'reason': f'Consolidation detected, range width: {range_width:.5f}',
                'market_condition': 'CONSOLIDATING',
                'confidence': confidence,
                'consolidation_data': {
                    'range_high': range_high,
                    'range_low': range_low,
                    'range_width': range_width,
                    'buy_stop_level': buy_stop_level,
                    'sell_stop_level': sell_stop_level
                },
                'breakout_signals': breakout_signals,
                'indicators': {
                    'price': current_price,
                    'bb_width': bb_width,
                    'atr': atr,
                    'atr_avg': atr_avg
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error in breakout analysis: {e}")
            return {'signal': 'HOLD', 'reason': f'Analysis error: {e}'}
    
    def _calculate_breakout_confidence(self, df: pd.DataFrame, range_width: float, atr: float) -> float:
        """Calculate breakout confidence score"""
        try:
            confidence = 60.0  # Base confidence for consolidation
            
            # Lower volatility = higher confidence
            atr_avg = df['ATR_Avg'].iloc[-1]
            volatility_ratio = atr / atr_avg if atr_avg > 0 else 1
            
            if volatility_ratio < 0.8:
                confidence += 20
            elif volatility_ratio < 0.9:
                confidence += 10
            
            # Check range width relative to recent price
            current_price = df['close'].iloc[-1]
            range_percentage = (range_width / current_price) * 100
            
            if range_percentage < 0.5:  # Very tight range
                confidence += 15
            elif range_percentage < 1.0:  # Tight range
                confidence += 10
            
            # Check for volume/volatility patterns (simplified)
            recent_volatility = df['ATR_14'].tail(5).std()
            historical_volatility = df['ATR_14'].std()
            
            if recent_volatility < historical_volatility * 0.7:
                confidence += 5
            
            return max(0, min(100, confidence))
            
        except Exception as e:
            self.logger.error(f"Error calculating breakout confidence: {e}")
            return 60.0
    
    def calculate_breakout_sl_tp(self, 
                                symbol: str,
                                signal: str,
                                entry_price: float,
                                range_width: float,
                                symbol_config: Dict[str, Any]) -> Tuple[float, List[float]]:
        """
        Calculate SL and TP levels for breakout strategy
        
        Args:
            symbol: Trading symbol
            signal: Trading signal
            entry_price: Entry price
            range_width: Width of the consolidation range
            symbol_config: Symbol configuration
            
        Returns:
            Tuple of (stop_loss, [tp1, tp2, tp3, tp4])
        """
        try:
            breakout_settings = symbol_config.get('breakout_settings', {})
            range_multipliers = breakout_settings.get('range_width_multiplier', [1.0, 2.0, 3.0, 4.0])
            
            if signal == 'BUY_STOP':
                sl = entry_price - range_width
                tp_levels = [entry_price + (range_width * mult) for mult in range_multipliers]
            else:  # SELL_STOP
                sl = entry_price + range_width
                tp_levels = [entry_price - (range_width * mult) for mult in range_multipliers]
            
            return sl, tp_levels
            
        except Exception as e:
            self.logger.error(f"Error calculating breakout SL/TP: {e}")
            return 0, []


class StrategyManager:
    """Manages all trading strategies"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Strategy Manager
        
        Args:
            config: Full configuration dictionary
        """
        self.config = config
        self.strategies = {}
        self.logger = logger
        
        # Initialize strategies
        self._initialize_strategies()
    
    def _initialize_strategies(self) -> None:
        """Initialize all available strategies"""
        try:
            strategies_config = self.config.get('strategies', {})
            
            # Adaptive Trend/Range Strategy
            if 'adaptive_trend_range' in strategies_config:
                self.strategies['adaptive_trend_range'] = AdaptiveTrendRangeStrategy(
                    strategies_config['adaptive_trend_range']
                )
            
            # Breakout Volatility Strategy
            if 'breakout_volatility' in strategies_config:
                self.strategies['breakout_volatility'] = BreakoutVolatilityStrategy(
                    strategies_config['breakout_volatility']
                )
            
            self.logger.info(f"Initialized {len(self.strategies)} strategies")
            
        except Exception as e:
            self.logger.error(f"Error initializing strategies: {e}")
    
    def analyze_symbol(self, df: pd.DataFrame, symbol: str, symbol_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze symbol using its configured strategy
        
        Args:
            df: OHLCV DataFrame with technical indicators
            symbol: Trading symbol
            symbol_config: Symbol configuration
            
        Returns:
            Analysis result dictionary
        """
        try:
            strategy_name = symbol_config.get('strategy')
            
            if not strategy_name:
                return {'signal': 'HOLD', 'reason': 'No strategy configured'}
            
            if strategy_name not in self.strategies:
                return {'signal': 'HOLD', 'reason': f'Strategy {strategy_name} not found'}
            
            strategy = self.strategies[strategy_name]
            result = strategy.analyze(df, symbol)
            
            # Add strategy name to result
            result['strategy'] = strategy_name
            result['symbol'] = symbol
            
            # Calculate SL/TP levels
            if result['signal'] in ['BUY', 'SELL']:
                sl, tp_levels = strategy.calculate_sl_tp_levels(
                    symbol, result['signal'], result['entry_price'], symbol_config
                )
                result['sl'] = sl
                result['tp_levels'] = tp_levels
            
            elif result['signal'] == 'BREAKOUT_SETUP':
                # For breakout strategy, calculate levels for potential breakouts
                breakout_data = result.get('consolidation_data', {})
                if breakout_data:
                    range_width = breakout_data.get('range_width', 0)
                    buy_stop = breakout_data.get('buy_stop_level', 0)
                    sell_stop = breakout_data.get('sell_stop_level', 0)
                    
                    if buy_stop > 0:
                        sl_buy, tp_buy = strategy.calculate_breakout_sl_tp(
                            symbol, 'BUY_STOP', buy_stop, range_width, symbol_config
                        )
                        result['buy_stop_levels'] = {'sl': sl_buy, 'tp': tp_buy}
                    
                    if sell_stop > 0:
                        sl_sell, tp_sell = strategy.calculate_breakout_sl_tp(
                            symbol, 'SELL_STOP', sell_stop, range_width, symbol_config
                        )
                        result['sell_stop_levels'] = {'sl': sl_sell, 'tp': tp_sell}
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error analyzing {symbol}: {e}")
            return {'signal': 'HOLD', 'reason': f'Analysis error: {e}'}
    
    def get_available_strategies(self) -> List[str]:
        """Get list of available strategy names"""
        return list(self.strategies.keys())
