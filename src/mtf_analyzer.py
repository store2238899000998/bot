"""
Multi-Timeframe (MTF) Analysis System
Provides higher timeframe confirmation for trading signals
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import MetaTrader5 as mt5
from .logger import logger


class MTFAnalyzer:
    """Multi-timeframe analysis for enhanced signal confirmation"""
    
    def __init__(self, mt5_connection):
        """
        Initialize MTF Analyzer
        
        Args:
            mt5_connection: MT5Connection instance
        """
        self.mt5 = mt5_connection
        self.logger = logger
        
        # Timeframe mapping
        self.timeframes = {
            'M15': mt5.TIMEFRAME_M15,
            'M30': mt5.TIMEFRAME_M30,
            'H1': mt5.TIMEFRAME_H1,
            'H4': mt5.TIMEFRAME_H4,
            'D1': mt5.TIMEFRAME_D1
        }
        
        self.logger.info("MTF Analyzer initialized")
    
    def get_mtf_trend_alignment(self, symbol: str, entry_timeframe: str = 'H1') -> Dict[str, Any]:
        """
        Get multi-timeframe trend alignment
        
        Args:
            symbol: Trading symbol
            entry_timeframe: Entry timeframe (e.g., 'H1')
            
        Returns:
            Dictionary with MTF trend analysis
        """
        try:
            # Define higher timeframes for confirmation
            higher_timeframes = ['H4', 'D1']
            
            mtf_analysis = {
                'symbol': symbol,
                'entry_timeframe': entry_timeframe,
                'trend_alignment': 'NEUTRAL',
                'alignment_score': 0,
                'timeframe_analysis': {},
                'overall_bias': 'NEUTRAL'
            }
            
            alignment_scores = []
            
            for tf in higher_timeframes:
                tf_analysis = self._analyze_timeframe_trend(symbol, tf)
                mtf_analysis['timeframe_analysis'][tf] = tf_analysis
                
                if tf_analysis['trend'] in ['BULLISH', 'BEARISH']:
                    alignment_scores.append(tf_analysis['strength_score'])
            
            # Calculate overall alignment
            if alignment_scores:
                avg_score = np.mean(alignment_scores)
                mtf_analysis['alignment_score'] = avg_score
                
                if avg_score >= 70:
                    mtf_analysis['trend_alignment'] = 'STRONG'
                    mtf_analysis['overall_bias'] = 'BULLISH' if avg_score > 0 else 'BEARISH'
                elif avg_score >= 40:
                    mtf_analysis['trend_alignment'] = 'MODERATE'
                    mtf_analysis['overall_bias'] = 'BULLISH' if avg_score > 0 else 'BEARISH'
                else:
                    mtf_analysis['trend_alignment'] = 'WEAK'
            
            return mtf_analysis
            
        except Exception as e:
            self.logger.error(f"Error in MTF analysis: {e}")
            return {'error': str(e)}
    
    def _analyze_timeframe_trend(self, symbol: str, timeframe: str) -> Dict[str, Any]:
        """
        Analyze trend for specific timeframe
        
        Args:
            symbol: Trading symbol
            timeframe: Timeframe string
            
        Returns:
            Timeframe trend analysis
        """
        try:
            tf_constant = self.timeframes.get(timeframe, mt5.TIMEFRAME_H4)
            
            # Get more data for higher timeframes
            periods = 50 if timeframe in ['H4', 'D1'] else 100
            df = self.mt5.get_rates(symbol, tf_constant, periods)
            
            if df is None or len(df) < 20:
                return {'trend': 'NEUTRAL', 'strength_score': 0, 'error': 'Insufficient data'}
            
            # Calculate indicators
            df = self._calculate_mtf_indicators(df)
            
            # Analyze trend
            current_price = df['close'].iloc[-1]
            ema_50 = df['EMA_50'].iloc[-1]
            ema_200 = df['EMA_200'].iloc[-1]
            
            # Trend strength calculation
            trend_score = 0
            
            # EMA alignment
            if ema_50 > ema_200:
                trend_score += 30  # Bullish EMA alignment
            else:
                trend_score -= 30  # Bearish EMA alignment
            
            # Price vs EMA relationship
            if current_price > ema_50:
                trend_score += 25  # Price above EMA
            else:
                trend_score -= 25  # Price below EMA
            
            # EMA slope
            ema_slope = self._calculate_ema_slope(df, 'EMA_50')
            if ema_slope > 0:
                trend_score += 20  # Rising EMA
            else:
                trend_score -= 20  # Falling EMA
            
            # Higher timeframe momentum
            momentum = self._calculate_momentum(df)
            trend_score += momentum * 25  # Add momentum component
            
            # Determine trend
            if trend_score >= 40:
                trend = 'BULLISH'
            elif trend_score <= -40:
                trend = 'BEARISH'
            else:
                trend = 'NEUTRAL'
            
            return {
                'trend': trend,
                'strength_score': trend_score,
                'ema_50': ema_50,
                'ema_200': ema_200,
                'ema_slope': ema_slope,
                'momentum': momentum,
                'price_vs_ema': current_price / ema_50 - 1
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing timeframe {timeframe}: {e}")
            return {'trend': 'NEUTRAL', 'strength_score': 0, 'error': str(e)}
    
    def _calculate_mtf_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate indicators for MTF analysis"""
        try:
            # EMAs
            df['EMA_50'] = df['close'].ewm(span=50).mean()
            df['EMA_200'] = df['close'].ewm(span=200).mean()
            
            # ADX for trend strength
            df['ADX'] = self._calculate_adx(df, 14)
            
            # ATR for volatility
            df['ATR'] = self._calculate_atr(df, 14)
            
            # RSI for momentum
            df['RSI'] = self._calculate_rsi(df['close'], 14)
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error calculating MTF indicators: {e}")
            return df
    
    def _calculate_ema_slope(self, df: pd.DataFrame, ema_column: str) -> float:
        """Calculate EMA slope for trend direction"""
        try:
            if len(df) < 10:
                return 0
            
            # Calculate slope over last 10 periods
            recent_values = df[ema_column].tail(10).values
            x = np.arange(len(recent_values))
            
            # Linear regression to get slope
            slope = np.polyfit(x, recent_values, 1)[0]
            
            # Normalize slope relative to current EMA value
            current_ema = df[ema_column].iloc[-1]
            normalized_slope = slope / current_ema
            
            return normalized_slope * 100  # Convert to percentage
            
        except Exception as e:
            self.logger.error(f"Error calculating EMA slope: {e}")
            return 0
    
    def _calculate_momentum(self, df: pd.DataFrame) -> float:
        """Calculate momentum indicator"""
        try:
            if len(df) < 20:
                return 0
            
            # Price momentum over 20 periods
            current_price = df['close'].iloc[-1]
            past_price = df['close'].iloc[-20]
            
            momentum = (current_price - past_price) / past_price
            
            return momentum * 100  # Convert to percentage
            
        except Exception as e:
            self.logger.error(f"Error calculating momentum: {e}")
            return 0
    
    def _calculate_adx(self, df: pd.DataFrame, period: int) -> pd.Series:
        """Calculate ADX indicator"""
        try:
            high = df['high']
            low = df['low']
            close = df['close']
            
            # True Range
            tr1 = high - low
            tr2 = abs(high - close.shift(1))
            tr3 = abs(low - close.shift(1))
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            
            # Directional Movement
            dm_plus = high - high.shift(1)
            dm_minus = low.shift(1) - low
            
            dm_plus = dm_plus.where((dm_plus > dm_minus) & (dm_plus > 0), 0)
            dm_minus = dm_minus.where((dm_minus > dm_plus) & (dm_minus > 0), 0)
            
            # Smoothed values
            tr_smooth = tr.rolling(window=period).mean()
            dm_plus_smooth = dm_plus.rolling(window=period).mean()
            dm_minus_smooth = dm_minus.rolling(window=period).mean()
            
            # Directional Indicators
            di_plus = 100 * (dm_plus_smooth / tr_smooth)
            di_minus = 100 * (dm_minus_smooth / tr_smooth)
            
            # ADX
            dx = 100 * abs(di_plus - di_minus) / (di_plus + di_minus)
            adx = dx.rolling(window=period).mean()
            
            return adx
            
        except Exception as e:
            self.logger.error(f"Error calculating ADX: {e}")
            return pd.Series([0] * len(df))
    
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
    
    def _calculate_rsi(self, prices: pd.Series, period: int) -> pd.Series:
        """Calculate RSI indicator"""
        try:
            delta = prices.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return rsi
            
        except Exception as e:
            self.logger.error(f"Error calculating RSI: {e}")
            return pd.Series([50] * len(prices))
    
    def is_mtf_aligned_for_entry(self, symbol: str, entry_signal: str, entry_timeframe: str = 'H1') -> Tuple[bool, str]:
        """
        Check if MTF alignment supports the entry signal
        
        Args:
            symbol: Trading symbol
            entry_signal: Entry signal ('BUY' or 'SELL')
            entry_timeframe: Entry timeframe
            
        Returns:
            Tuple of (is_aligned, reason)
        """
        try:
            mtf_analysis = self.get_mtf_trend_alignment(symbol, entry_timeframe)
            
            if 'error' in mtf_analysis:
                return False, f"MTF analysis error: {mtf_analysis['error']}"
            
            trend_alignment = mtf_analysis['trend_alignment']
            overall_bias = mtf_analysis['overall_bias']
            alignment_score = mtf_analysis['alignment_score']
            
            # Check alignment with entry signal
            if entry_signal == 'BUY':
                if overall_bias == 'BULLISH' and trend_alignment in ['STRONG', 'MODERATE']:
                    return True, f"Strong bullish MTF alignment (score: {alignment_score:.1f})"
                elif overall_bias == 'BEARISH':
                    return False, f"Bearish MTF bias conflicts with BUY signal (score: {alignment_score:.1f})"
                else:
                    return False, f"Weak MTF alignment for BUY signal (score: {alignment_score:.1f})"
            
            elif entry_signal == 'SELL':
                if overall_bias == 'BEARISH' and trend_alignment in ['STRONG', 'MODERATE']:
                    return True, f"Strong bearish MTF alignment (score: {alignment_score:.1f})"
                elif overall_bias == 'BULLISH':
                    return False, f"Bullish MTF bias conflicts with SELL signal (score: {alignment_score:.1f})"
                else:
                    return False, f"Weak MTF alignment for SELL signal (score: {alignment_score:.1f})"
            
            return False, f"Neutral MTF alignment (score: {alignment_score:.1f})"
            
        except Exception as e:
            self.logger.error(f"Error checking MTF alignment: {e}")
            return False, f"MTF alignment check error: {e}"
