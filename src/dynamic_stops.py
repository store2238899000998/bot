"""
Dynamic Stop-Loss System Based on Market Structure
Replaces fixed pip stops with structure-based stops for better risk management
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from .logger import logger


class DynamicStopManager:
    """Manages dynamic stop-loss placement based on market structure"""
    
    def __init__(self):
        """Initialize Dynamic Stop Manager"""
        self.logger = logger
        
        # Stop loss settings
        self.structure_settings = {
            'swing_lookback': 10,           # Periods to look back for swing points
            'structure_buffer': 0.0001,     # Buffer above/below structure
            'min_stop_distance': 0.0005,    # Minimum stop distance
            'max_stop_distance': 0.01,      # Maximum stop distance
            'atr_multiplier': 1.5,          # ATR multiplier for volatility adjustment
            'trailing_distance': 0.0003     # Distance for trailing stops
        }
        
        self.logger.info("Dynamic Stop Manager initialized")
    
    def calculate_dynamic_stop(self, 
                              df: pd.DataFrame, 
                              symbol: str, 
                              signal: str, 
                              entry_price: float,
                              atr_value: float) -> Dict[str, Any]:
        """
        Calculate dynamic stop-loss based on market structure
        
        Args:
            df: OHLCV DataFrame
            symbol: Trading symbol
            signal: Trading signal ('BUY' or 'SELL')
            entry_price: Entry price
            atr_value: Current ATR value
            
        Returns:
            Dictionary with stop-loss details
        """
        try:
            if len(df) < 20:
                return {'error': 'Insufficient data for dynamic stop calculation'}
            
            # Find market structure
            structure = self._analyze_market_structure(df, symbol)
            
            # Calculate stop based on structure
            if signal == 'BUY':
                stop_result = self._calculate_bullish_stop(df, structure, entry_price, atr_value)
            else:  # SELL
                stop_result = self._calculate_bearish_stop(df, structure, entry_price, atr_value)
            
            # Add structure information
            stop_result['structure'] = structure
            stop_result['symbol'] = symbol
            stop_result['signal'] = signal
            stop_result['entry_price'] = entry_price
            
            return stop_result
            
        except Exception as e:
            self.logger.error(f"Error calculating dynamic stop: {e}")
            return {'error': str(e)}
    
    def _analyze_market_structure(self, df: pd.DataFrame, symbol: str) -> Dict[str, Any]:
        """Analyze current market structure"""
        try:
            structure = {
                'swing_highs': [],
                'swing_lows': [],
                'recent_swing_high': None,
                'recent_swing_low': None,
                'structure_bias': 'NEUTRAL',
                'key_levels': []
            }
            
            # Find swing points
            swing_highs = self._find_swing_highs(df)
            swing_lows = self._find_swing_lows(df)
            
            structure['swing_highs'] = swing_highs
            structure['swing_lows'] = swing_lows
            
            # Get recent swing points
            if swing_highs:
                structure['recent_swing_high'] = max(swing_highs[-3:])  # Last 3 swing highs
            
            if swing_lows:
                structure['recent_swing_low'] = min(swing_lows[-3:])   # Last 3 swing lows
            
            # Determine structure bias
            structure['structure_bias'] = self._determine_structure_bias(df, swing_highs, swing_lows)
            
            # Identify key levels
            structure['key_levels'] = self._identify_key_levels(df, swing_highs, swing_lows)
            
            return structure
            
        except Exception as e:
            self.logger.error(f"Error analyzing market structure: {e}")
            return {'error': str(e)}
    
    def _find_swing_highs(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Find swing high points"""
        try:
            swing_highs = []
            lookback = self.structure_settings['swing_lookback']
            
            for i in range(lookback, len(df) - lookback):
                current_high = df['high'].iloc[i]
                is_swing_high = True
                
                # Check if current high is higher than surrounding highs
                for j in range(i - lookback, i + lookback + 1):
                    if j != i and df['high'].iloc[j] >= current_high:
                        is_swing_high = False
                        break
                
                if is_swing_high:
                    swing_highs.append({
                        'price': current_high,
                        'index': i,
                        'time': df.index[i],
                        'strength': self._calculate_swing_strength(df, i, 'high')
                    })
            
            return swing_highs
            
        except Exception as e:
            self.logger.error(f"Error finding swing highs: {e}")
            return []
    
    def _find_swing_lows(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Find swing low points"""
        try:
            swing_lows = []
            lookback = self.structure_settings['swing_lookback']
            
            for i in range(lookback, len(df) - lookback):
                current_low = df['low'].iloc[i]
                is_swing_low = True
                
                # Check if current low is lower than surrounding lows
                for j in range(i - lookback, i + lookback + 1):
                    if j != i and df['low'].iloc[j] <= current_low:
                        is_swing_low = False
                        break
                
                if is_swing_low:
                    swing_lows.append({
                        'price': current_low,
                        'index': i,
                        'time': df.index[i],
                        'strength': self._calculate_swing_strength(df, i, 'low')
                    })
            
            return swing_lows
            
        except Exception as e:
            self.logger.error(f"Error finding swing lows: {e}")
            return []
    
    def _calculate_swing_strength(self, df: pd.DataFrame, index: int, swing_type: str) -> float:
        """Calculate strength of a swing point"""
        try:
            strength = 50  # Base strength
            
            # Volume factor (if available)
            if 'volume' in df.columns:
                current_volume = df['volume'].iloc[index]
                avg_volume = df['volume'].rolling(20).mean().iloc[index]
                volume_factor = current_volume / avg_volume if avg_volume > 0 else 1
                strength += min((volume_factor - 1) * 20, 20)
            
            # Time factor (recent swings are stronger)
            time_factor = max(0, 30 - (len(df) - index) * 2)
            strength += time_factor
            
            # Magnitude factor
            if swing_type == 'high':
                recent_highs = df['high'].rolling(20).max().iloc[index]
                magnitude = df['high'].iloc[index] / recent_highs - 1
            else:
                recent_lows = df['low'].rolling(20).min().iloc[index]
                magnitude = 1 - df['low'].iloc[index] / recent_lows
            
            strength += min(magnitude * 1000, 20)
            
            return min(strength, 100)
            
        except Exception as e:
            self.logger.error(f"Error calculating swing strength: {e}")
            return 50
    
    def _determine_structure_bias(self, df: pd.DataFrame, swing_highs: List[Dict], swing_lows: List[Dict]) -> str:
        """Determine overall market structure bias"""
        try:
            if len(swing_highs) < 2 or len(swing_lows) < 2:
                return 'NEUTRAL'
            
            # Analyze higher highs and higher lows (bullish)
            recent_highs = [swing['price'] for swing in swing_highs[-3:]]
            recent_lows = [swing['price'] for swing in swing_lows[-3:]]
            
            # Check for higher highs
            higher_highs = sum(1 for i in range(1, len(recent_highs)) if recent_highs[i] > recent_highs[i-1])
            higher_lows = sum(1 for i in range(1, len(recent_lows)) if recent_lows[i] > recent_lows[i-1])
            
            # Check for lower highs and lower lows (bearish)
            lower_highs = sum(1 for i in range(1, len(recent_highs)) if recent_highs[i] < recent_highs[i-1])
            lower_lows = sum(1 for i in range(1, len(recent_lows)) if recent_lows[i] < recent_lows[i-1])
            
            # Determine bias
            bullish_signals = higher_highs + higher_lows
            bearish_signals = lower_highs + lower_lows
            
            if bullish_signals > bearish_signals + 1:
                return 'BULLISH'
            elif bearish_signals > bullish_signals + 1:
                return 'BEARISH'
            else:
                return 'NEUTRAL'
                
        except Exception as e:
            self.logger.error(f"Error determining structure bias: {e}")
            return 'NEUTRAL'
    
    def _identify_key_levels(self, df: pd.DataFrame, swing_highs: List[Dict], swing_lows: List[Dict]) -> List[Dict[str, Any]]:
        """Identify key support/resistance levels"""
        try:
            key_levels = []
            
            # Add recent swing points as key levels
            for swing in swing_highs[-5:]:  # Last 5 swing highs
                key_levels.append({
                    'price': swing['price'],
                    'type': 'RESISTANCE',
                    'strength': swing['strength'],
                    'source': 'swing_high'
                })
            
            for swing in swing_lows[-5:]:  # Last 5 swing lows
                key_levels.append({
                    'price': swing['price'],
                    'type': 'SUPPORT',
                    'strength': swing['strength'],
                    'source': 'swing_low'
                })
            
            # Add psychological levels (round numbers)
            current_price = df['close'].iloc[-1]
            psychological_levels = self._find_psychological_levels(current_price)
            
            for level in psychological_levels:
                key_levels.append({
                    'price': level,
                    'type': 'PSYCHOLOGICAL',
                    'strength': 60,
                    'source': 'psychological'
                })
            
            # Sort by strength
            key_levels.sort(key=lambda x: x['strength'], reverse=True)
            
            return key_levels[:10]  # Return top 10 key levels
            
        except Exception as e:
            self.logger.error(f"Error identifying key levels: {e}")
            return []
    
    def _find_psychological_levels(self, price: float) -> List[float]:
        """Find nearby psychological levels"""
        try:
            levels = []
            
            # Round number levels
            price_int = int(price)
            
            # Add levels around current price
            for i in range(-5, 6):
                level = price_int + (i * 0.001)  # 10 pip levels
                if abs(level - price) < 0.01:  # Within 100 pips
                    levels.append(level)
            
            # Add major psychological levels
            major_levels = [price_int, price_int + 0.005, price_int - 0.005]
            for level in major_levels:
                if abs(level - price) < 0.01:
                    levels.append(level)
            
            return levels
            
        except Exception as e:
            self.logger.error(f"Error finding psychological levels: {e}")
            return []
    
    def _calculate_bullish_stop(self, df: pd.DataFrame, structure: Dict, entry_price: float, atr_value: float) -> Dict[str, Any]:
        """Calculate stop-loss for bullish positions"""
        try:
            stop_options = []
            
            # Option 1: Recent swing low
            if structure.get('recent_swing_low'):
                swing_low_stop = structure['recent_swing_low'] - self.structure_settings['structure_buffer']
                stop_options.append({
                    'type': 'SWING_LOW',
                    'price': swing_low_stop,
                    'distance': entry_price - swing_low_stop,
                    'strength': 90,
                    'description': 'Below recent swing low'
                })
            
            # Option 2: ATR-based stop
            atr_stop = entry_price - (atr_value * self.structure_settings['atr_multiplier'])
            stop_options.append({
                'type': 'ATR_BASED',
                'price': atr_stop,
                'distance': entry_price - atr_stop,
                'strength': 70,
                'description': 'ATR-based stop'
            })
            
            # Option 3: Key support level
            key_support = self._find_nearest_key_level(structure.get('key_levels', []), entry_price, 'SUPPORT')
            if key_support:
                support_stop = key_support['price'] - self.structure_settings['structure_buffer']
                stop_options.append({
                    'type': 'KEY_SUPPORT',
                    'price': support_stop,
                    'distance': entry_price - support_stop,
                    'strength': key_support['strength'],
                    'description': f'Below key support ({key_support["source"]})'
                })
            
            # Select best stop option
            best_stop = self._select_best_stop(stop_options, entry_price)
            
            return {
                'stop_price': best_stop['price'],
                'stop_type': best_stop['type'],
                'distance_pips': best_stop['distance'] * 10000,  # Convert to pips
                'strength': best_stop['strength'],
                'description': best_stop['description'],
                'options_considered': len(stop_options)
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating bullish stop: {e}")
            return {'error': str(e)}
    
    def _calculate_bearish_stop(self, df: pd.DataFrame, structure: Dict, entry_price: float, atr_value: float) -> Dict[str, Any]:
        """Calculate stop-loss for bearish positions"""
        try:
            stop_options = []
            
            # Option 1: Recent swing high
            if structure.get('recent_swing_high'):
                swing_high_stop = structure['recent_swing_high'] + self.structure_settings['structure_buffer']
                stop_options.append({
                    'type': 'SWING_HIGH',
                    'price': swing_high_stop,
                    'distance': swing_high_stop - entry_price,
                    'strength': 90,
                    'description': 'Above recent swing high'
                })
            
            # Option 2: ATR-based stop
            atr_stop = entry_price + (atr_value * self.structure_settings['atr_multiplier'])
            stop_options.append({
                'type': 'ATR_BASED',
                'price': atr_stop,
                'distance': atr_stop - entry_price,
                'strength': 70,
                'description': 'ATR-based stop'
            })
            
            # Option 3: Key resistance level
            key_resistance = self._find_nearest_key_level(structure.get('key_levels', []), entry_price, 'RESISTANCE')
            if key_resistance:
                resistance_stop = key_resistance['price'] + self.structure_settings['structure_buffer']
                stop_options.append({
                    'type': 'KEY_RESISTANCE',
                    'price': resistance_stop,
                    'distance': resistance_stop - entry_price,
                    'strength': key_resistance['strength'],
                    'description': f'Above key resistance ({key_resistance["source"]})'
                })
            
            # Select best stop option
            best_stop = self._select_best_stop(stop_options, entry_price)
            
            return {
                'stop_price': best_stop['price'],
                'stop_type': best_stop['type'],
                'distance_pips': best_stop['distance'] * 10000,  # Convert to pips
                'strength': best_stop['strength'],
                'description': best_stop['description'],
                'options_considered': len(stop_options)
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating bearish stop: {e}")
            return {'error': str(e)}
    
    def _find_nearest_key_level(self, key_levels: List[Dict], entry_price: float, level_type: str) -> Optional[Dict]:
        """Find nearest key level of specified type"""
        try:
            relevant_levels = [level for level in key_levels if level['type'] == level_type]
            
            if not relevant_levels:
                return None
            
            # Find closest level
            closest_level = min(relevant_levels, key=lambda x: abs(x['price'] - entry_price))
            
            # Only return if within reasonable distance
            distance = abs(closest_level['price'] - entry_price)
            if distance < 0.01:  # Within 100 pips
                return closest_level
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error finding nearest key level: {e}")
            return None
    
    def _select_best_stop(self, stop_options: List[Dict], entry_price: float) -> Dict[str, Any]:
        """Select the best stop-loss option"""
        try:
            if not stop_options:
                # Fallback to minimum distance stop
                min_distance = self.structure_settings['min_stop_distance']
                return {
                    'type': 'FALLBACK',
                    'price': entry_price - min_distance,
                    'distance': min_distance,
                    'strength': 30,
                    'description': 'Fallback minimum distance stop'
                }
            
            # Filter stops within reasonable distance
            max_distance = self.structure_settings['max_stop_distance']
            valid_stops = [stop for stop in stop_options if stop['distance'] <= max_distance]
            
            if not valid_stops:
                valid_stops = stop_options  # Use all if none are valid
            
            # Select based on strength and distance (prefer closer, stronger stops)
            def stop_score(stop):
                strength_score = stop['strength']
                distance_penalty = min(stop['distance'] * 10000, 50)  # Penalty for distance
                return strength_score - distance_penalty
            
            best_stop = max(valid_stops, key=stop_score)
            
            return best_stop
            
        except Exception as e:
            self.logger.error(f"Error selecting best stop: {e}")
            return stop_options[0] if stop_options else {}
    
    def calculate_trailing_stop(self, 
                               df: pd.DataFrame, 
                               current_stop: float, 
                               signal: str,
                               atr_value: float) -> Dict[str, Any]:
        """
        Calculate trailing stop adjustment
        
        Args:
            df: OHLCV DataFrame
            current_stop: Current stop-loss price
            signal: Original signal ('BUY' or 'SELL')
            atr_value: Current ATR value
            
        Returns:
            Dictionary with trailing stop details
        """
        try:
            current_price = df['close'].iloc[-1]
            trailing_distance = atr_value * 1.5  # 1.5 ATR trailing distance
            
            if signal == 'BUY':
                # For long positions, trail up
                new_stop = current_price - trailing_distance
                if new_stop > current_stop:
                    return {
                        'new_stop': new_stop,
                        'trail_distance': trailing_distance,
                        'adjustment': new_stop - current_stop,
                        'action': 'TRAIL_UP'
                    }
            
            else:  # SELL
                # For short positions, trail down
                new_stop = current_price + trailing_distance
                if new_stop < current_stop:
                    return {
                        'new_stop': new_stop,
                        'trail_distance': trailing_distance,
                        'adjustment': current_stop - new_stop,
                        'action': 'TRAIL_DOWN'
                    }
            
            return {
                'new_stop': current_stop,
                'adjustment': 0,
                'action': 'NO_CHANGE'
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating trailing stop: {e}")
            return {'error': str(e)}
