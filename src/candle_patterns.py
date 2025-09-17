"""
Smart Candle Pattern Detection System
Identifies high-probability reversal and continuation patterns
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from .logger import logger


class CandlePatternDetector:
    """Detects various candle patterns for trade confirmation"""
    
    def __init__(self):
        """Initialize Candle Pattern Detector"""
        self.logger = logger
        
        # Pattern definitions
        self.patterns = {
            'bullish': [
                'hammer', 'inverted_hammer', 'bullish_engulfing', 'morning_star',
                'three_white_soldiers', 'piercing_line', 'bullish_harami',
                'bullish_belt_hold', 'bullish_doji_star', 'bullish_kicking'
            ],
            'bearish': [
                'shooting_star', 'hanging_man', 'bearish_engulfing', 'evening_star',
                'three_black_crows', 'dark_cloud_cover', 'bearish_harami',
                'bearish_belt_hold', 'bearish_doji_star', 'bearish_kicking'
            ],
            'neutral': [
                'doji', 'spinning_top', 'dragonfly_doji', 'gravestone_doji',
                'long_legged_doji', 'marubozu', 'belt_hold'
            ]
        }
        
        self.logger.info("Candle Pattern Detector initialized")
    
    def detect_patterns(self, df: pd.DataFrame, lookback: int = 5) -> Dict[str, Any]:
        """
        Detect candle patterns in the given data
        
        Args:
            df: OHLCV DataFrame
            lookback: Number of recent candles to analyze
            
        Returns:
            Dictionary with detected patterns
        """
        try:
            if len(df) < 10:
                return {'error': 'Insufficient data for pattern detection'}
            
            # Analyze recent candles
            recent_df = df.tail(lookback).copy()
            
            patterns_detected = {
                'current_patterns': [],
                'pattern_strength': 0,
                'signal_bias': 'NEUTRAL',
                'confirmation_level': 'NONE',
                'reversal_probability': 0
            }
            
            # Detect single candle patterns
            for i in range(len(recent_df)):
                candle_patterns = self._analyze_single_candle(recent_df, i)
                if candle_patterns:
                    patterns_detected['current_patterns'].extend(candle_patterns)
            
            # Detect multi-candle patterns
            multi_patterns = self._detect_multi_candle_patterns(recent_df)
            patterns_detected['current_patterns'].extend(multi_patterns)
            
            # Calculate overall pattern strength and bias
            if patterns_detected['current_patterns']:
                patterns_detected['pattern_strength'] = self._calculate_pattern_strength(patterns_detected['current_patterns'])
                patterns_detected['signal_bias'] = self._determine_signal_bias(patterns_detected['current_patterns'])
                patterns_detected['confirmation_level'] = self._get_confirmation_level(patterns_detected['pattern_strength'])
                patterns_detected['reversal_probability'] = self._calculate_reversal_probability(patterns_detected['current_patterns'])
            
            return patterns_detected
            
        except Exception as e:
            self.logger.error(f"Error detecting candle patterns: {e}")
            return {'error': str(e)}
    
    def _analyze_single_candle(self, df: pd.DataFrame, index: int) -> List[Dict[str, Any]]:
        """Analyze a single candle for patterns"""
        try:
            patterns = []
            
            if index >= len(df):
                return patterns
            
            candle = df.iloc[index]
            open_price = candle['open']
            close_price = candle['close']
            high_price = candle['high']
            low_price = candle['low']
            
            # Calculate candle components
            body_size = abs(close_price - open_price)
            upper_shadow = high_price - max(open_price, close_price)
            lower_shadow = min(open_price, close_price) - low_price
            total_range = high_price - low_price
            
            # Avoid division by zero
            if total_range == 0:
                return patterns
            
            body_ratio = body_size / total_range
            upper_shadow_ratio = upper_shadow / total_range
            lower_shadow_ratio = lower_shadow / total_range
            
            # Hammer pattern
            if (lower_shadow_ratio > 0.6 and body_ratio < 0.3 and upper_shadow_ratio < 0.1):
                patterns.append({
                    'name': 'hammer',
                    'type': 'bullish',
                    'strength': 75,
                    'description': 'Bullish reversal at support'
                })
            
            # Inverted Hammer
            elif (upper_shadow_ratio > 0.6 and body_ratio < 0.3 and lower_shadow_ratio < 0.1):
                patterns.append({
                    'name': 'inverted_hammer',
                    'type': 'bullish',
                    'strength': 70,
                    'description': 'Bullish reversal signal'
                })
            
            # Shooting Star
            elif (upper_shadow_ratio > 0.6 and body_ratio < 0.3 and lower_shadow_ratio < 0.1 and close_price < open_price):
                patterns.append({
                    'name': 'shooting_star',
                    'type': 'bearish',
                    'strength': 75,
                    'description': 'Bearish reversal at resistance'
                })
            
            # Hanging Man
            elif (lower_shadow_ratio > 0.6 and body_ratio < 0.3 and upper_shadow_ratio < 0.1 and close_price < open_price):
                patterns.append({
                    'name': 'hanging_man',
                    'type': 'bearish',
                    'strength': 70,
                    'description': 'Bearish reversal signal'
                })
            
            # Doji patterns
            elif body_ratio < 0.05:
                if upper_shadow_ratio > 0.4 and lower_shadow_ratio > 0.4:
                    patterns.append({
                        'name': 'doji',
                        'type': 'neutral',
                        'strength': 60,
                        'description': 'Indecision in market'
                    })
                elif lower_shadow_ratio > 0.8:
                    patterns.append({
                        'name': 'dragonfly_doji',
                        'type': 'bullish',
                        'strength': 65,
                        'description': 'Bullish reversal signal'
                    })
                elif upper_shadow_ratio > 0.8:
                    patterns.append({
                        'name': 'gravestone_doji',
                        'type': 'bearish',
                        'strength': 65,
                        'description': 'Bearish reversal signal'
                    })
            
            # Marubozu patterns
            elif body_ratio > 0.9:
                if close_price > open_price:
                    patterns.append({
                        'name': 'bullish_marubozu',
                        'type': 'bullish',
                        'strength': 80,
                        'description': 'Strong bullish momentum'
                    })
                else:
                    patterns.append({
                        'name': 'bearish_marubozu',
                        'type': 'bearish',
                        'strength': 80,
                        'description': 'Strong bearish momentum'
                    })
            
            # Spinning Top
            elif (body_ratio < 0.3 and upper_shadow_ratio > 0.2 and lower_shadow_ratio > 0.2):
                patterns.append({
                    'name': 'spinning_top',
                    'type': 'neutral',
                    'strength': 50,
                    'description': 'Market indecision'
                })
            
            return patterns
            
        except Exception as e:
            self.logger.error(f"Error analyzing single candle: {e}")
            return []
    
    def _detect_multi_candle_patterns(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect multi-candle patterns"""
        try:
            patterns = []
            
            if len(df) < 3:
                return patterns
            
            # Two-candle patterns
            if len(df) >= 2:
                patterns.extend(self._detect_two_candle_patterns(df))
            
            # Three-candle patterns
            if len(df) >= 3:
                patterns.extend(self._detect_three_candle_patterns(df))
            
            return patterns
            
        except Exception as e:
            self.logger.error(f"Error detecting multi-candle patterns: {e}")
            return []
    
    def _detect_two_candle_patterns(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect two-candle patterns"""
        try:
            patterns = []
            
            if len(df) < 2:
                return patterns
            
            current = df.iloc[-1]
            previous = df.iloc[-2]
            
            # Engulfing patterns
            if (previous['close'] < previous['open'] and  # Previous bearish
                current['close'] > current['open'] and    # Current bullish
                current['open'] < previous['close'] and   # Current opens below previous close
                current['close'] > previous['open']):     # Current closes above previous open
                
                patterns.append({
                    'name': 'bullish_engulfing',
                    'type': 'bullish',
                    'strength': 85,
                    'description': 'Strong bullish reversal'
                })
            
            elif (previous['close'] > previous['open'] and  # Previous bullish
                  current['close'] < current['open'] and    # Current bearish
                  current['open'] > previous['close'] and   # Current opens above previous close
                  current['close'] < previous['open']):     # Current closes below previous open
                
                patterns.append({
                    'name': 'bearish_engulfing',
                    'type': 'bearish',
                    'strength': 85,
                    'description': 'Strong bearish reversal'
                })
            
            # Harami patterns
            elif (previous['close'] < previous['open'] and  # Previous bearish
                  abs(current['close'] - current['open']) < abs(previous['close'] - previous['open']) and  # Current smaller body
                  current['open'] > previous['close'] and   # Current opens above previous close
                  current['close'] < previous['open']):     # Current closes below previous open
                
                patterns.append({
                    'name': 'bullish_harami',
                    'type': 'bullish',
                    'strength': 70,
                    'description': 'Potential bullish reversal'
                })
            
            elif (previous['close'] > previous['open'] and  # Previous bullish
                  abs(current['close'] - current['open']) < abs(previous['close'] - previous['open']) and  # Current smaller body
                  current['open'] < previous['close'] and   # Current opens below previous close
                  current['close'] > previous['open']):     # Current closes above previous open
                
                patterns.append({
                    'name': 'bearish_harami',
                    'type': 'bearish',
                    'strength': 70,
                    'description': 'Potential bearish reversal'
                })
            
            # Piercing Line / Dark Cloud Cover
            elif (previous['close'] < previous['open'] and  # Previous bearish
                  current['close'] > current['open'] and    # Current bullish
                  current['open'] < previous['low'] and     # Current opens below previous low
                  current['close'] > (previous['open'] + previous['close']) / 2):  # Current closes above midpoint
                
                patterns.append({
                    'name': 'piercing_line',
                    'type': 'bullish',
                    'strength': 75,
                    'description': 'Bullish reversal signal'
                })
            
            elif (previous['close'] > previous['open'] and  # Previous bullish
                  current['close'] < current['open'] and    # Current bearish
                  current['open'] > previous['high'] and    # Current opens above previous high
                  current['close'] < (previous['open'] + previous['close']) / 2):  # Current closes below midpoint
                
                patterns.append({
                    'name': 'dark_cloud_cover',
                    'type': 'bearish',
                    'strength': 75,
                    'description': 'Bearish reversal signal'
                })
            
            return patterns
            
        except Exception as e:
            self.logger.error(f"Error detecting two-candle patterns: {e}")
            return []
    
    def _detect_three_candle_patterns(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect three-candle patterns"""
        try:
            patterns = []
            
            if len(df) < 3:
                return patterns
            
            first = df.iloc[-3]
            second = df.iloc[-2]
            third = df.iloc[-1]
            
            # Morning Star
            if (first['close'] < first['open'] and  # First bearish
                abs(second['close'] - second['open']) < abs(first['close'] - first['open']) * 0.5 and  # Second small body
                third['close'] > third['open'] and  # Third bullish
                third['close'] > (first['open'] + first['close']) / 2):  # Third closes above first midpoint
                
                patterns.append({
                    'name': 'morning_star',
                    'type': 'bullish',
                    'strength': 90,
                    'description': 'Strong bullish reversal pattern'
                })
            
            # Evening Star
            elif (first['close'] > first['open'] and  # First bullish
                  abs(second['close'] - second['open']) < abs(first['close'] - first['open']) * 0.5 and  # Second small body
                  third['close'] < third['open'] and  # Third bearish
                  third['close'] < (first['open'] + first['close']) / 2):  # Third closes below first midpoint
                
                patterns.append({
                    'name': 'evening_star',
                    'type': 'bearish',
                    'strength': 90,
                    'description': 'Strong bearish reversal pattern'
                })
            
            # Three White Soldiers
            elif (first['close'] > first['open'] and
                  second['close'] > second['open'] and
                  third['close'] > third['open'] and
                  second['open'] > first['close'] and
                  third['open'] > second['close']):
                
                patterns.append({
                    'name': 'three_white_soldiers',
                    'type': 'bullish',
                    'strength': 85,
                    'description': 'Strong bullish continuation'
                })
            
            # Three Black Crows
            elif (first['close'] < first['open'] and
                  second['close'] < second['open'] and
                  third['close'] < third['open'] and
                  second['open'] < first['close'] and
                  third['open'] < second['close']):
                
                patterns.append({
                    'name': 'three_black_crows',
                    'type': 'bearish',
                    'strength': 85,
                    'description': 'Strong bearish continuation'
                })
            
            return patterns
            
        except Exception as e:
            self.logger.error(f"Error detecting three-candle patterns: {e}")
            return []
    
    def _calculate_pattern_strength(self, patterns: List[Dict[str, Any]]) -> float:
        """Calculate overall pattern strength"""
        try:
            if not patterns:
                return 0
            
            total_strength = sum(pattern.get('strength', 0) for pattern in patterns)
            avg_strength = total_strength / len(patterns)
            
            # Bonus for multiple patterns
            pattern_bonus = min(len(patterns) * 5, 20)
            
            return min(avg_strength + pattern_bonus, 100)
            
        except Exception as e:
            self.logger.error(f"Error calculating pattern strength: {e}")
            return 0
    
    def _determine_signal_bias(self, patterns: List[Dict[str, Any]]) -> str:
        """Determine overall signal bias from patterns"""
        try:
            if not patterns:
                return 'NEUTRAL'
            
            bullish_count = len([p for p in patterns if p.get('type') == 'bullish'])
            bearish_count = len([p for p in patterns if p.get('type') == 'bearish'])
            
            if bullish_count > bearish_count:
                return 'BULLISH'
            elif bearish_count > bullish_count:
                return 'BEARISH'
            else:
                return 'NEUTRAL'
                
        except Exception as e:
            self.logger.error(f"Error determining signal bias: {e}")
            return 'NEUTRAL'
    
    def _get_confirmation_level(self, pattern_strength: float) -> str:
        """Get confirmation level based on pattern strength"""
        try:
            if pattern_strength >= 80:
                return 'STRONG'
            elif pattern_strength >= 60:
                return 'MODERATE'
            elif pattern_strength >= 40:
                return 'WEAK'
            else:
                return 'NONE'
                
        except Exception as e:
            self.logger.error(f"Error getting confirmation level: {e}")
            return 'NONE'
    
    def _calculate_reversal_probability(self, patterns: List[Dict[str, Any]]) -> float:
        """Calculate probability of reversal based on patterns"""
        try:
            if not patterns:
                return 0
            
            reversal_patterns = [
                'hammer', 'inverted_hammer', 'shooting_star', 'hanging_man',
                'bullish_engulfing', 'bearish_engulfing', 'morning_star', 'evening_star',
                'piercing_line', 'dark_cloud_cover', 'bullish_harami', 'bearish_harami'
            ]
            
            reversal_count = len([p for p in patterns if p.get('name') in reversal_patterns])
            total_patterns = len(patterns)
            
            if total_patterns == 0:
                return 0
            
            base_probability = (reversal_count / total_patterns) * 100
            
            # Adjust based on pattern strength
            avg_strength = np.mean([p.get('strength', 0) for p in patterns])
            strength_multiplier = avg_strength / 100
            
            return min(base_probability * strength_multiplier, 95)
            
        except Exception as e:
            self.logger.error(f"Error calculating reversal probability: {e}")
            return 0
    
    def get_pattern_confirmation(self, df: pd.DataFrame, signal: str) -> Tuple[bool, str, float]:
        """
        Get pattern confirmation for a trading signal
        
        Args:
            df: OHLCV DataFrame
            signal: Trading signal ('BUY' or 'SELL')
            
        Returns:
            Tuple of (is_confirmed, reason, confidence)
        """
        try:
            patterns_analysis = self.detect_patterns(df)
            
            if 'error' in patterns_analysis:
                return False, f"Pattern analysis error: {patterns_analysis['error']}", 0
            
            signal_bias = patterns_analysis.get('signal_bias', 'NEUTRAL')
            pattern_strength = patterns_analysis.get('pattern_strength', 0)
            confirmation_level = patterns_analysis.get('confirmation_level', 'NONE')
            
            # Check if patterns support the signal
            if signal == 'BUY':
                if signal_bias == 'BULLISH' and confirmation_level in ['STRONG', 'MODERATE']:
                    return True, f"Bullish patterns confirm BUY signal (strength: {pattern_strength:.1f})", pattern_strength
                else:
                    return False, f"No bullish pattern confirmation (bias: {signal_bias}, strength: {pattern_strength:.1f})", pattern_strength
            
            elif signal == 'SELL':
                if signal_bias == 'BEARISH' and confirmation_level in ['STRONG', 'MODERATE']:
                    return True, f"Bearish patterns confirm SELL signal (strength: {pattern_strength:.1f})", pattern_strength
                else:
                    return False, f"No bearish pattern confirmation (bias: {signal_bias}, strength: {pattern_strength:.1f})", pattern_strength
            
            return False, "No pattern confirmation available", pattern_strength
            
        except Exception as e:
            self.logger.error(f"Error getting pattern confirmation: {e}")
            return False, f"Pattern confirmation error: {e}", 0
