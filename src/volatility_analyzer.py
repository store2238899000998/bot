"""
Volatility Compression and Breakout Analysis System
Detects market compression phases and high-probability breakout setups
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from .logger import logger


class VolatilityAnalyzer:
    """Analyzes volatility compression and breakout patterns"""
    
    def __init__(self):
        """Initialize Volatility Analyzer"""
        self.logger = logger
        
        # Volatility thresholds
        self.compression_thresholds = {
            'bb_squeeze_percentile': 20,  # Bottom 20% of BB width
            'atr_percentile': 20,         # Bottom 20% of ATR
            'volume_percentile': 30,      # Bottom 30% of volume
            'price_range_percentile': 25  # Bottom 25% of price range
        }
        
        self.logger.info("Volatility Analyzer initialized")
    
    def analyze_volatility_compression(self, df: pd.DataFrame, symbol: str) -> Dict[str, Any]:
        """
        Analyze volatility compression patterns
        
        Args:
            df: OHLCV DataFrame
            symbol: Trading symbol
            
        Returns:
            Dictionary with volatility analysis
        """
        try:
            if len(df) < 50:
                return {'error': 'Insufficient data for volatility analysis'}
            
            # Calculate volatility indicators
            df = self._calculate_volatility_indicators(df)
            
            compression_analysis = {
                'symbol': symbol,
                'compression_detected': False,
                'compression_strength': 0,
                'breakout_probability': 0,
                'breakout_direction': 'NEUTRAL',
                'compression_duration': 0,
                'indicators': {},
                'setup_quality': 'NONE'
            }
            
            # Analyze Bollinger Band compression
            bb_compression = self._analyze_bb_compression(df)
            compression_analysis['indicators']['bollinger_bands'] = bb_compression
            
            # Analyze ATR compression
            atr_compression = self._analyze_atr_compression(df)
            compression_analysis['indicators']['atr'] = atr_compression
            
            # Analyze volume compression
            volume_compression = self._analyze_volume_compression(df)
            compression_analysis['indicators']['volume'] = volume_compression
            
            # Analyze price range compression
            range_compression = self._analyze_range_compression(df)
            compression_analysis['indicators']['price_range'] = range_compression
            
            # Determine overall compression
            compression_signals = [
                bb_compression['compression_detected'],
                atr_compression['compression_detected'],
                range_compression['compression_detected']
            ]
            
            compression_count = sum(compression_signals)
            compression_analysis['compression_detected'] = compression_count >= 2
            
            if compression_analysis['compression_detected']:
                # Calculate compression strength
                compression_analysis['compression_strength'] = self._calculate_compression_strength(df)
                
                # Calculate breakout probability
                compression_analysis['breakout_probability'] = self._calculate_breakout_probability(df)
                
                # Determine breakout direction
                compression_analysis['breakout_direction'] = self._determine_breakout_direction(df)
                
                # Calculate compression duration
                compression_analysis['compression_duration'] = self._calculate_compression_duration(df)
                
                # Assess setup quality
                compression_analysis['setup_quality'] = self._assess_setup_quality(compression_analysis)
            
            return compression_analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing volatility compression: {e}")
            return {'error': str(e)}
    
    def _calculate_volatility_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate volatility indicators"""
        try:
            # Bollinger Bands
            period = 20
            std_multiplier = 2
            df['BB_Middle'] = df['close'].rolling(window=period).mean()
            bb_std = df['close'].rolling(window=period).std()
            df['BB_Upper'] = df['BB_Middle'] + (bb_std * std_multiplier)
            df['BB_Lower'] = df['BB_Middle'] - (bb_std * std_multiplier)
            df['BB_Width'] = (df['BB_Upper'] - df['BB_Lower']) / df['BB_Middle'] * 100
            
            # ATR
            df['ATR'] = self._calculate_atr(df, 14)
            df['ATR_Percent'] = (df['ATR'] / df['close']) * 100
            
            # Price range
            df['Daily_Range'] = df['high'] - df['low']
            df['Range_Percent'] = (df['Daily_Range'] / df['close']) * 100
            
            # Volume (if available)
            if 'volume' in df.columns:
                df['Volume_MA'] = df['volume'].rolling(window=20).mean()
                df['Volume_Ratio'] = df['volume'] / df['Volume_MA']
            else:
                # Use tick volume approximation
                df['Tick_Volume'] = df['high'] - df['low']  # Approximate tick volume
                df['Volume_MA'] = df['Tick_Volume'].rolling(window=20).mean()
                df['Volume_Ratio'] = df['Tick_Volume'] / df['Volume_MA']
            
            # Volatility momentum
            df['Volatility_Momentum'] = df['ATR_Percent'].rolling(window=5).mean() - df['ATR_Percent'].rolling(window=20).mean()
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error calculating volatility indicators: {e}")
            return df
    
    def _analyze_bb_compression(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze Bollinger Band compression"""
        try:
            if len(df) < 50:
                return {'compression_detected': False, 'strength': 0}
            
            current_bb_width = df['BB_Width'].iloc[-1]
            bb_width_percentile = self._calculate_percentile(df['BB_Width'].tail(50), current_bb_width)
            
            compression_detected = bb_width_percentile <= self.compression_thresholds['bb_squeeze_percentile']
            strength = max(0, 100 - bb_width_percentile)
            
            return {
                'compression_detected': compression_detected,
                'strength': strength,
                'current_width': current_bb_width,
                'percentile': bb_width_percentile,
                'threshold': self.compression_thresholds['bb_squeeze_percentile']
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing BB compression: {e}")
            return {'compression_detected': False, 'strength': 0}
    
    def _analyze_atr_compression(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze ATR compression"""
        try:
            if len(df) < 50:
                return {'compression_detected': False, 'strength': 0}
            
            current_atr = df['ATR_Percent'].iloc[-1]
            atr_percentile = self._calculate_percentile(df['ATR_Percent'].tail(50), current_atr)
            
            compression_detected = atr_percentile <= self.compression_thresholds['atr_percentile']
            strength = max(0, 100 - atr_percentile)
            
            return {
                'compression_detected': compression_detected,
                'strength': strength,
                'current_atr': current_atr,
                'percentile': atr_percentile,
                'threshold': self.compression_thresholds['atr_percentile']
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing ATR compression: {e}")
            return {'compression_detected': False, 'strength': 0}
    
    def _analyze_volume_compression(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze volume compression"""
        try:
            if len(df) < 50:
                return {'compression_detected': False, 'strength': 0}
            
            current_volume_ratio = df['Volume_Ratio'].iloc[-1]
            volume_percentile = self._calculate_percentile(df['Volume_Ratio'].tail(50), current_volume_ratio)
            
            compression_detected = volume_percentile <= self.compression_thresholds['volume_percentile']
            strength = max(0, 100 - volume_percentile)
            
            return {
                'compression_detected': compression_detected,
                'strength': strength,
                'current_ratio': current_volume_ratio,
                'percentile': volume_percentile,
                'threshold': self.compression_thresholds['volume_percentile']
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing volume compression: {e}")
            return {'compression_detected': False, 'strength': 0}
    
    def _analyze_range_compression(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze price range compression"""
        try:
            if len(df) < 50:
                return {'compression_detected': False, 'strength': 0}
            
            current_range = df['Range_Percent'].iloc[-1]
            range_percentile = self._calculate_percentile(df['Range_Percent'].tail(50), current_range)
            
            compression_detected = range_percentile <= self.compression_thresholds['price_range_percentile']
            strength = max(0, 100 - range_percentile)
            
            return {
                'compression_detected': compression_detected,
                'strength': strength,
                'current_range': current_range,
                'percentile': range_percentile,
                'threshold': self.compression_thresholds['price_range_percentile']
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing range compression: {e}")
            return {'compression_detected': False, 'strength': 0}
    
    def _calculate_percentile(self, series: pd.Series, value: float) -> float:
        """Calculate percentile rank of a value in a series"""
        try:
            return (series <= value).sum() / len(series) * 100
        except Exception as e:
            self.logger.error(f"Error calculating percentile: {e}")
            return 50
    
    def _calculate_compression_strength(self, df: pd.DataFrame) -> float:
        """Calculate overall compression strength"""
        try:
            # Get latest values
            bb_width_percentile = self._calculate_percentile(df['BB_Width'].tail(50), df['BB_Width'].iloc[-1])
            atr_percentile = self._calculate_percentile(df['ATR_Percent'].tail(50), df['ATR_Percent'].iloc[-1])
            range_percentile = self._calculate_percentile(df['Range_Percent'].tail(50), df['Range_Percent'].iloc[-1])
            
            # Calculate strength (lower percentile = higher compression)
            bb_strength = max(0, 100 - bb_width_percentile)
            atr_strength = max(0, 100 - atr_percentile)
            range_strength = max(0, 100 - range_percentile)
            
            # Weighted average
            overall_strength = (bb_strength * 0.4 + atr_strength * 0.4 + range_strength * 0.2)
            
            return min(overall_strength, 100)
            
        except Exception as e:
            self.logger.error(f"Error calculating compression strength: {e}")
            return 0
    
    def _calculate_breakout_probability(self, df: pd.DataFrame) -> float:
        """Calculate probability of imminent breakout"""
        try:
            # Factors affecting breakout probability
            compression_duration = self._calculate_compression_duration(df)
            volatility_momentum = df['Volatility_Momentum'].iloc[-1]
            volume_trend = self._analyze_volume_trend(df)
            
            # Base probability
            base_probability = 40
            
            # Duration factor (longer compression = higher probability)
            duration_factor = min(compression_duration * 5, 30)
            
            # Volatility momentum factor
            momentum_factor = 0
            if volatility_momentum > 0:  # Volatility increasing
                momentum_factor = min(abs(volatility_momentum) * 10, 20)
            elif volatility_momentum < 0:  # Volatility decreasing
                momentum_factor = min(abs(volatility_momentum) * 5, 10)
            
            # Volume factor
            volume_factor = 0
            if volume_trend > 1.2:  # Above average volume
                volume_factor = 10
            
            # Calculate final probability
            breakout_probability = base_probability + duration_factor + momentum_factor + volume_factor
            
            return min(breakout_probability, 95)
            
        except Exception as e:
            self.logger.error(f"Error calculating breakout probability: {e}")
            return 40
    
    def _determine_breakout_direction(self, df: pd.DataFrame) -> str:
        """Determine most likely breakout direction"""
        try:
            # Analyze recent price action within compression
            recent_data = df.tail(20)
            
            # Calculate price position within Bollinger Bands
            current_price = df['close'].iloc[-1]
            bb_middle = df['BB_Middle'].iloc[-1]
            bb_upper = df['BB_Upper'].iloc[-1]
            bb_lower = df['BB_Lower'].iloc[-1]
            
            # Price position (0 = lower band, 1 = upper band)
            bb_position = (current_price - bb_lower) / (bb_upper - bb_lower)
            
            # Analyze momentum
            short_ema = df['close'].ewm(span=5).mean().iloc[-1]
            long_ema = df['close'].ewm(span=20).mean().iloc[-1]
            momentum = (short_ema - long_ema) / long_ema
            
            # Analyze volume profile
            volume_trend = self._analyze_volume_trend(df)
            
            # Determine direction based on multiple factors
            bullish_signals = 0
            bearish_signals = 0
            
            # Price position factor
            if bb_position > 0.6:
                bullish_signals += 1
            elif bb_position < 0.4:
                bearish_signals += 1
            
            # Momentum factor
            if momentum > 0.001:
                bullish_signals += 1
            elif momentum < -0.001:
                bearish_signals += 1
            
            # Volume factor
            if volume_trend > 1.1:
                if bb_position > 0.5:
                    bullish_signals += 1
                else:
                    bearish_signals += 1
            
            # Determine direction
            if bullish_signals > bearish_signals:
                return 'BULLISH'
            elif bearish_signals > bullish_signals:
                return 'BEARISH'
            else:
                return 'NEUTRAL'
                
        except Exception as e:
            self.logger.error(f"Error determining breakout direction: {e}")
            return 'NEUTRAL'
    
    def _calculate_compression_duration(self, df: pd.DataFrame) -> int:
        """Calculate duration of current compression phase"""
        try:
            # Find when compression started
            compression_start = 0
            threshold = self.compression_thresholds['bb_squeeze_percentile']
            
            for i in range(len(df) - 1, max(0, len(df) - 50), -1):
                bb_width_percentile = self._calculate_percentile(
                    df['BB_Width'].iloc[max(0, i-49):i+1], 
                    df['BB_Width'].iloc[i]
                )
                
                if bb_width_percentile > threshold:
                    compression_start = i + 1
                    break
            
            duration = len(df) - compression_start - 1
            return max(0, duration)
            
        except Exception as e:
            self.logger.error(f"Error calculating compression duration: {e}")
            return 0
    
    def _analyze_volume_trend(self, df: pd.DataFrame) -> float:
        """Analyze recent volume trend"""
        try:
            if len(df) < 10:
                return 1.0
            
            recent_volume = df['Volume_Ratio'].tail(5).mean()
            return recent_volume
            
        except Exception as e:
            self.logger.error(f"Error analyzing volume trend: {e}")
            return 1.0
    
    def _assess_setup_quality(self, compression_analysis: Dict[str, Any]) -> str:
        """Assess overall setup quality"""
        try:
            compression_strength = compression_analysis.get('compression_strength', 0)
            breakout_probability = compression_analysis.get('breakout_probability', 0)
            compression_duration = compression_analysis.get('compression_duration', 0)
            
            # Calculate quality score
            quality_score = 0
            
            # Compression strength (40% weight)
            quality_score += (compression_strength * 0.4)
            
            # Breakout probability (40% weight)
            quality_score += (breakout_probability * 0.4)
            
            # Duration factor (20% weight)
            duration_factor = min(compression_duration * 2, 20)
            quality_score += duration_factor
            
            # Determine quality level
            if quality_score >= 80:
                return 'EXCELLENT'
            elif quality_score >= 65:
                return 'GOOD'
            elif quality_score >= 50:
                return 'FAIR'
            elif quality_score >= 35:
                return 'POOR'
            else:
                return 'NONE'
                
        except Exception as e:
            self.logger.error(f"Error assessing setup quality: {e}")
            return 'NONE'
    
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
    
    def get_compression_setup(self, df: pd.DataFrame, symbol: str) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Get compression setup for trading
        
        Args:
            df: OHLCV DataFrame
            symbol: Trading symbol
            
        Returns:
            Tuple of (is_setup, reason, setup_details)
        """
        try:
            compression_analysis = self.analyze_volatility_compression(df, symbol)
            
            if 'error' in compression_analysis:
                return False, f"Compression analysis error: {compression_analysis['error']}", {}
            
            compression_detected = compression_analysis.get('compression_detected', False)
            setup_quality = compression_analysis.get('setup_quality', 'NONE')
            breakout_probability = compression_analysis.get('breakout_probability', 0)
            
            if compression_detected and setup_quality in ['EXCELLENT', 'GOOD'] and breakout_probability >= 60:
                reason = f"High-quality compression setup detected (quality: {setup_quality}, probability: {breakout_probability:.1f}%)"
                return True, reason, compression_analysis
            elif compression_detected:
                reason = f"Compression detected but setup quality is {setup_quality} (probability: {breakout_probability:.1f}%)"
                return False, reason, compression_analysis
            else:
                return False, "No compression setup detected", compression_analysis
            
        except Exception as e:
            self.logger.error(f"Error getting compression setup: {e}")
            return False, f"Compression setup error: {e}", {}
