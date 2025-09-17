"""
Enhanced Strategy Engine with Sniper Entry Logic
Integrates all advanced components for high-precision trading
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from .mtf_analyzer import MTFAnalyzer
from .liquidity_zones import LiquidityZoneDetector
from .candle_patterns import CandlePatternDetector
from .volatility_analyzer import VolatilityAnalyzer
from .dynamic_stops import DynamicStopManager
from .smart_filters import SmartFilters
from .logger import logger


class EnhancedStrategyEngine:
    """Enhanced strategy engine with sniper entry logic"""
    
    def __init__(self, config: Dict[str, Any], mt5_connection):
        """
        Initialize Enhanced Strategy Engine
        
        Args:
            config: Configuration dictionary
            mt5_connection: MT5Connection instance
        """
        self.config = config
        self.mt5 = mt5_connection
        self.logger = logger
        
        # Initialize components
        self.mtf_analyzer = MTFAnalyzer(mt5_connection)
        self.liquidity_detector = LiquidityZoneDetector()
        self.pattern_detector = CandlePatternDetector()
        self.volatility_analyzer = VolatilityAnalyzer()
        self.stop_manager = DynamicStopManager()
        self.smart_filters = SmartFilters(config)
        
        self.logger.info("Enhanced Strategy Engine initialized")
    
    def analyze_symbol_comprehensive(self, 
                                   df: pd.DataFrame, 
                                   symbol: str, 
                                   symbol_config: Dict[str, Any],
                                   account_info: Dict[str, Any],
                                   trading_stats: Dict[str, Any]) -> Dict[str, Any]:
        """
        Comprehensive symbol analysis with all enhancements
        
        Args:
            df: OHLCV DataFrame
            symbol: Trading symbol
            symbol_config: Symbol configuration
            account_info: Account information
            trading_stats: Trading statistics
            
        Returns:
            Comprehensive analysis result
        """
        try:
            analysis_result = {
                'symbol': symbol,
                'timestamp': datetime.now().isoformat(),
                'signal': 'HOLD',
                'confidence': 0,
                'entry_price': 0,
                'stop_loss': 0,
                'take_profit': [],
                'analysis_components': {},
                'filters_passed': False,
                'overall_score': 0,
                'recommendation': 'WAIT'
            }
            
            # 1. Multi-Timeframe Analysis
            mtf_analysis = self.mtf_analyzer.get_mtf_trend_alignment(symbol, 'H1')
            analysis_result['analysis_components']['mtf'] = mtf_analysis
            
            # 2. Liquidity Zone Analysis
            liquidity_analysis = self.liquidity_detector.detect_liquidity_zones(df, symbol)
            analysis_result['analysis_components']['liquidity'] = liquidity_analysis
            
            # 3. Candle Pattern Analysis
            pattern_analysis = self.pattern_detector.detect_patterns(df)
            analysis_result['analysis_components']['patterns'] = pattern_analysis
            
            # 4. Volatility Compression Analysis
            volatility_analysis = self.volatility_analyzer.analyze_volatility_compression(df, symbol)
            analysis_result['analysis_components']['volatility'] = volatility_analysis
            
            # 5. Smart Filters Check
            filters_passed, filters_reason, filters_details = self.smart_filters.check_all_filters(
                df, symbol, 'BUY', symbol_config, account_info, trading_stats
            )
            analysis_result['analysis_components']['filters'] = filters_details
            analysis_result['filters_passed'] = filters_passed
            
            # 6. Generate Trading Signal
            if filters_passed:
                signal_analysis = self._generate_enhanced_signal(
                    df, symbol, symbol_config, mtf_analysis, liquidity_analysis, 
                    pattern_analysis, volatility_analysis
                )
                analysis_result.update(signal_analysis)
            else:
                analysis_result['recommendation'] = f'FILTERS_BLOCKED: {filters_reason}'
            
            # 7. Calculate Overall Score
            analysis_result['overall_score'] = self._calculate_overall_score(analysis_result)
            
            return analysis_result
            
        except Exception as e:
            self.logger.error(f"Error in comprehensive analysis: {e}")
            return {'error': str(e)}
    
    def _generate_enhanced_signal(self, 
                                 df: pd.DataFrame, 
                                 symbol: str, 
                                 symbol_config: Dict[str, Any],
                                 mtf_analysis: Dict[str, Any],
                                 liquidity_analysis: Dict[str, Any],
                                 pattern_analysis: Dict[str, Any],
                                 volatility_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate enhanced trading signal"""
        try:
            signal_result = {
                'signal': 'HOLD',
                'confidence': 0,
                'entry_price': 0,
                'stop_loss': 0,
                'take_profit': [],
                'entry_reason': '',
                'risk_reward_ratio': 0
            }
            
            current_price = df['close'].iloc[-1]
            strategy_name = symbol_config.get('strategy', 'adaptive_trend_range')
            
            # Strategy-specific signal generation
            if strategy_name == 'adaptive_trend_range':
                signal_result = self._generate_adaptive_signal(
                    df, symbol, symbol_config, mtf_analysis, liquidity_analysis, 
                    pattern_analysis, volatility_analysis
                )
            elif strategy_name == 'breakout_volatility':
                signal_result = self._generate_breakout_signal(
                    df, symbol, symbol_config, mtf_analysis, liquidity_analysis, 
                    pattern_analysis, volatility_analysis
                )
            
            # Calculate dynamic stop-loss if signal is generated
            if signal_result['signal'] in ['BUY', 'SELL']:
                atr_value = df['high'].rolling(14).std().iloc[-1]
                stop_analysis = self.stop_manager.calculate_dynamic_stop(
                    df, symbol, signal_result['signal'], current_price, atr_value
                )
                
                if 'error' not in stop_analysis:
                    signal_result['stop_loss'] = stop_analysis['stop_price']
                    signal_result['stop_type'] = stop_analysis['stop_type']
                    signal_result['stop_distance_pips'] = stop_analysis['distance_pips']
                
                # Calculate take profit levels
                signal_result['take_profit'] = self._calculate_enhanced_take_profits(
                    signal_result['signal'], current_price, signal_result['stop_loss'], symbol_config
                )
                
                # Calculate risk-reward ratio
                if signal_result['stop_loss'] > 0:
                    signal_result['risk_reward_ratio'] = self._calculate_risk_reward_ratio(
                        current_price, signal_result['stop_loss'], signal_result['take_profit']
                    )
            
            return signal_result
            
        except Exception as e:
            self.logger.error(f"Error generating enhanced signal: {e}")
            return {'error': str(e)}
    
    def _generate_adaptive_signal(self, 
                                 df: pd.DataFrame, 
                                 symbol: str, 
                                 symbol_config: Dict[str, Any],
                                 mtf_analysis: Dict[str, Any],
                                 liquidity_analysis: Dict[str, Any],
                                 pattern_analysis: Dict[str, Any],
                                 volatility_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate adaptive trend/range signal with enhancements"""
        try:
            signal_result = {
                'signal': 'HOLD',
                'confidence': 0,
                'entry_price': 0,
                'entry_reason': ''
            }
            
            current_price = df['close'].iloc[-1]
            
            # Get basic indicators
            ema_50 = df['close'].ewm(span=50).mean().iloc[-1]
            adx = df['high'].rolling(14).std().iloc[-1]  # Simplified ADX
            rsi = self._calculate_rsi(df['close'], 14).iloc[-1]
            
            # Check MTF alignment first
            mtf_aligned_buy, mtf_reason_buy = self.mtf_analyzer.is_mtf_aligned_for_entry(symbol, 'BUY')
            mtf_aligned_sell, mtf_reason_sell = self.mtf_analyzer.is_mtf_aligned_for_entry(symbol, 'SELL')
            
            # Check pattern confirmation
            pattern_confirmed_buy, pattern_reason_buy, pattern_confidence_buy = self.pattern_detector.get_pattern_confirmation(df, 'BUY')
            pattern_confirmed_sell, pattern_reason_sell, pattern_confidence_sell = self.pattern_detector.get_pattern_confirmation(df, 'SELL')
            
            # Check liquidity zones
            entry_zones_buy = self.liquidity_detector.get_entry_zones(df, symbol, 'BUY')
            entry_zones_sell = self.liquidity_detector.get_entry_zones(df, symbol, 'SELL')
            
            # Generate BUY signal
            if (mtf_aligned_buy and pattern_confirmed_buy and 
                current_price > ema_50 and adx > 25):
                
                # Check for liquidity zone confirmation
                zone_confirmed = any(abs(zone['level'] - current_price) < 0.001 for zone in entry_zones_buy)
                
                if zone_confirmed or len(entry_zones_buy) == 0:
                    confidence = 60 + pattern_confidence_buy * 0.4
                    
                    signal_result = {
                        'signal': 'BUY',
                        'confidence': min(confidence, 100),
                        'entry_price': current_price,
                        'entry_reason': f'Trending market, MTF aligned, Pattern confirmed. {pattern_reason_buy}'
                    }
            
            # Generate SELL signal
            elif (mtf_aligned_sell and pattern_confirmed_sell and 
                  current_price < ema_50 and adx > 25):
                
                # Check for liquidity zone confirmation
                zone_confirmed = any(abs(zone['level'] - current_price) < 0.001 for zone in entry_zones_sell)
                
                if zone_confirmed or len(entry_zones_sell) == 0:
                    confidence = 60 + pattern_confidence_sell * 0.4
                    
                    signal_result = {
                        'signal': 'SELL',
                        'confidence': min(confidence, 100),
                        'entry_price': current_price,
                        'entry_reason': f'Trending market, MTF aligned, Pattern confirmed. {pattern_reason_sell}'
                    }
            
            # Range trading signals (lower confidence)
            elif adx < 20:  # Ranging market
                if rsi < 30 and pattern_confirmed_buy:
                    signal_result = {
                        'signal': 'BUY',
                        'confidence': 40 + pattern_confidence_buy * 0.3,
                        'entry_price': current_price,
                        'entry_reason': f'Ranging market, RSI oversold, Pattern confirmed. {pattern_reason_buy}'
                    }
                elif rsi > 70 and pattern_confirmed_sell:
                    signal_result = {
                        'signal': 'SELL',
                        'confidence': 40 + pattern_confidence_sell * 0.3,
                        'entry_price': current_price,
                        'entry_reason': f'Ranging market, RSI overbought, Pattern confirmed. {pattern_reason_sell}'
                    }
            
            return signal_result
            
        except Exception as e:
            self.logger.error(f"Error generating adaptive signal: {e}")
            return {'error': str(e)}
    
    def _generate_breakout_signal(self, 
                                 df: pd.DataFrame, 
                                 symbol: str, 
                                 symbol_config: Dict[str, Any],
                                 mtf_analysis: Dict[str, Any],
                                 liquidity_analysis: Dict[str, Any],
                                 pattern_analysis: Dict[str, Any],
                                 volatility_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate breakout signal with volatility compression"""
        try:
            signal_result = {
                'signal': 'HOLD',
                'confidence': 0,
                'entry_price': 0,
                'entry_reason': ''
            }
            
            # Check for compression setup
            compression_setup, compression_reason, compression_details = self.volatility_analyzer.get_compression_setup(df, symbol)
            
            if not compression_setup:
                return signal_result
            
            current_price = df['close'].iloc[-1]
            breakout_direction = compression_details.get('breakout_direction', 'NEUTRAL')
            setup_quality = compression_details.get('setup_quality', 'NONE')
            breakout_probability = compression_details.get('breakout_probability', 0)
            
            # Check pattern confirmation for breakout direction
            if breakout_direction == 'BULLISH':
                pattern_confirmed, pattern_reason, pattern_confidence = self.pattern_detector.get_pattern_confirmation(df, 'BUY')
                if pattern_confirmed:
                    confidence = 50 + (breakout_probability * 0.5) + (pattern_confidence * 0.3)
                    
                    signal_result = {
                        'signal': 'BUY',
                        'confidence': min(confidence, 95),
                        'entry_price': current_price,
                        'entry_reason': f'Volatility compression breakout setup. {compression_reason}. {pattern_reason}'
                    }
            
            elif breakout_direction == 'BEARISH':
                pattern_confirmed, pattern_reason, pattern_confidence = self.pattern_detector.get_pattern_confirmation(df, 'SELL')
                if pattern_confirmed:
                    confidence = 50 + (breakout_probability * 0.5) + (pattern_confidence * 0.3)
                    
                    signal_result = {
                        'signal': 'SELL',
                        'confidence': min(confidence, 95),
                        'entry_price': current_price,
                        'entry_reason': f'Volatility compression breakout setup. {compression_reason}. {pattern_reason}'
                    }
            
            return signal_result
            
        except Exception as e:
            self.logger.error(f"Error generating breakout signal: {e}")
            return {'error': str(e)}
    
    def _calculate_enhanced_take_profits(self, 
                                        signal: str, 
                                        entry_price: float, 
                                        stop_loss: float, 
                                        symbol_config: Dict[str, Any]) -> List[float]:
        """Calculate enhanced take profit levels"""
        try:
            tp_levels = []
            risk_limits = symbol_config.get('risk_limits', {})
            tp_pips = risk_limits.get('take_profit_pips', [100, 200, 300, 400])
            
            # Calculate risk distance
            risk_distance = abs(entry_price - stop_loss)
            
            if signal == 'BUY':
                # For long positions
                for tp_pip in tp_pips:
                    tp_distance = tp_pip * 0.0001  # Convert pips to price
                    tp_level = entry_price + tp_distance
                    tp_levels.append(tp_level)
            else:  # SELL
                # For short positions
                for tp_pip in tp_pips:
                    tp_distance = tp_pip * 0.0001  # Convert pips to price
                    tp_level = entry_price - tp_distance
                    tp_levels.append(tp_level)
            
            return tp_levels
            
        except Exception as e:
            self.logger.error(f"Error calculating take profits: {e}")
            return []
    
    def _calculate_risk_reward_ratio(self, entry_price: float, stop_loss: float, take_profits: List[float]) -> float:
        """Calculate risk-reward ratio"""
        try:
            if not take_profits:
                return 0
            
            risk = abs(entry_price - stop_loss)
            reward = abs(take_profits[0] - entry_price)  # Use first TP for RR calculation
            
            if risk == 0:
                return 0
            
            return reward / risk
            
        except Exception as e:
            self.logger.error(f"Error calculating risk-reward ratio: {e}")
            return 0
    
    def _calculate_overall_score(self, analysis_result: Dict[str, Any]) -> float:
        """Calculate overall analysis score"""
        try:
            score = 0
            max_score = 100
            
            # MTF alignment (25 points)
            mtf_analysis = analysis_result.get('analysis_components', {}).get('mtf', {})
            mtf_alignment = mtf_analysis.get('trend_alignment', 'WEAK')
            if mtf_alignment == 'STRONG':
                score += 25
            elif mtf_alignment == 'MODERATE':
                score += 15
            elif mtf_alignment == 'WEAK':
                score += 5
            
            # Pattern confirmation (25 points)
            pattern_analysis = analysis_result.get('analysis_components', {}).get('patterns', {})
            pattern_strength = pattern_analysis.get('pattern_strength', 0)
            score += min(pattern_strength * 0.25, 25)
            
            # Volatility setup (20 points)
            volatility_analysis = analysis_result.get('analysis_components', {}).get('volatility', {})
            setup_quality = volatility_analysis.get('setup_quality', 'NONE')
            if setup_quality == 'EXCELLENT':
                score += 20
            elif setup_quality == 'GOOD':
                score += 15
            elif setup_quality == 'FAIR':
                score += 10
            
            # Signal confidence (20 points)
            signal_confidence = analysis_result.get('confidence', 0)
            score += min(signal_confidence * 0.2, 20)
            
            # Filters passed (10 points)
            if analysis_result.get('filters_passed', False):
                score += 10
            
            return min(score, max_score)
            
        except Exception as e:
            self.logger.error(f"Error calculating overall score: {e}")
            return 0
    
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
    
    def get_enhanced_recommendation(self, analysis_result: Dict[str, Any]) -> str:
        """Get enhanced trading recommendation"""
        try:
            overall_score = analysis_result.get('overall_score', 0)
            signal = analysis_result.get('signal', 'HOLD')
            confidence = analysis_result.get('confidence', 0)
            filters_passed = analysis_result.get('filters_passed', False)
            
            if not filters_passed:
                return 'WAIT - Filters blocked'
            
            if signal == 'HOLD':
                return 'WAIT - No signal generated'
            
            if overall_score >= 80 and confidence >= 70:
                return 'STRONG_BUY' if signal == 'BUY' else 'STRONG_SELL'
            elif overall_score >= 60 and confidence >= 50:
                return 'BUY' if signal == 'BUY' else 'SELL'
            elif overall_score >= 40 and confidence >= 30:
                return 'WEAK_BUY' if signal == 'BUY' else 'WEAK_SELL'
            else:
                return 'WAIT - Low confidence'
                
        except Exception as e:
            self.logger.error(f"Error getting enhanced recommendation: {e}")
            return 'ERROR'
