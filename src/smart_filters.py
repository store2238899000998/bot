"""
Smart Trading Filters System
Comprehensive no-trade conditions and market quality filters
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta, time
from typing import Dict, List, Optional, Tuple, Any
from .logger import logger


class SmartFilters:
    """Comprehensive trading filters for market quality and risk assessment"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Smart Filters
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.logger = logger
        
        # Filter settings
        self.filter_settings = {
            'spread_threshold_multiplier': 1.5,  # Spread > avg * multiplier
            'candle_size_threshold': 2.0,        # Candle size > 2x ATR
            'volume_threshold': 0.5,             # Volume < 50% of average
            'adr_threshold': 0.8,                # Price traveled 80% of ADR
            'asian_session_threshold': 0.3,      # Reduce activity in Asian session
            'news_spike_threshold': 3.0,         # 3x normal volatility
            'liquidity_hunt_threshold': 1.5,     # Fast price movement
            'consecutive_loss_limit': 3,         # Max consecutive losses
            'daily_loss_limit': 0.05,            # 5% daily loss limit
            'equity_drawdown_limit': 0.15        # 15% equity drawdown limit
        }
        
        self.logger.info("Smart Filters initialized")
    
    def check_all_filters(self, 
                         df: pd.DataFrame, 
                         symbol: str, 
                         signal: str,
                         symbol_config: Dict[str, Any],
                         account_info: Dict[str, Any],
                         trading_stats: Dict[str, Any]) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Check all trading filters
        
        Args:
            df: OHLCV DataFrame
            symbol: Trading symbol
            signal: Trading signal
            symbol_config: Symbol configuration
            account_info: Account information
            trading_stats: Trading statistics
            
        Returns:
            Tuple of (is_allowed, reason, filter_results)
        """
        try:
            filter_results = {
                'symbol': symbol,
                'signal': signal,
                'timestamp': datetime.now().isoformat(),
                'checks_passed': 0,
                'total_checks': 0,
                'filter_details': {}
            }
            
            # Market Quality Filters
            market_quality, market_reason, market_details = self._check_market_quality(df, symbol)
            filter_results['filter_details']['market_quality'] = {
                'passed': market_quality,
                'reason': market_reason,
                'details': market_details
            }
            filter_results['total_checks'] += 1
            if market_quality:
                filter_results['checks_passed'] += 1
            
            # Spread Filter
            spread_ok, spread_reason, spread_details = self._check_spread_filter(df, symbol)
            filter_results['filter_details']['spread'] = {
                'passed': spread_ok,
                'reason': spread_reason,
                'details': spread_details
            }
            filter_results['total_checks'] += 1
            if spread_ok:
                filter_results['checks_passed'] += 1
            
            # Volatility Filter
            volatility_ok, volatility_reason, volatility_details = self._check_volatility_filter(df, symbol)
            filter_results['filter_details']['volatility'] = {
                'passed': volatility_ok,
                'reason': volatility_reason,
                'details': volatility_details
            }
            filter_results['total_checks'] += 1
            if volatility_ok:
                filter_results['checks_passed'] += 1
            
            # Volume Filter
            volume_ok, volume_reason, volume_details = self._check_volume_filter(df, symbol)
            filter_results['filter_details']['volume'] = {
                'passed': volume_ok,
                'reason': volume_reason,
                'details': volume_details
            }
            filter_results['total_checks'] += 1
            if volume_ok:
                filter_results['checks_passed'] += 1
            
            # ADR Filter
            adr_ok, adr_reason, adr_details = self._check_adr_filter(df, symbol)
            filter_results['filter_details']['adr'] = {
                'passed': adr_ok,
                'reason': adr_reason,
                'details': adr_details
            }
            filter_results['total_checks'] += 1
            if adr_ok:
                filter_results['checks_passed'] += 1
            
            # Session Filter
            session_ok, session_reason, session_details = self._check_session_filter(symbol, symbol_config)
            filter_results['filter_details']['session'] = {
                'passed': session_ok,
                'reason': session_reason,
                'details': session_details
            }
            filter_results['total_checks'] += 1
            if session_ok:
                filter_results['checks_passed'] += 1
            
            # Liquidity Hunt Filter
            liquidity_ok, liquidity_reason, liquidity_details = self._check_liquidity_hunt_filter(df, symbol)
            filter_results['filter_details']['liquidity_hunt'] = {
                'passed': liquidity_ok,
                'reason': liquidity_reason,
                'details': liquidity_details
            }
            filter_results['total_checks'] += 1
            if liquidity_ok:
                filter_results['checks_passed'] += 1
            
            # Risk Filters
            risk_ok, risk_reason, risk_details = self._check_risk_filters(account_info, trading_stats)
            filter_results['filter_details']['risk'] = {
                'passed': risk_ok,
                'reason': risk_reason,
                'details': risk_details
            }
            filter_results['total_checks'] += 1
            if risk_ok:
                filter_results['checks_passed'] += 1
            
            # Determine overall result
            overall_passed = filter_results['checks_passed'] >= (filter_results['total_checks'] * 0.75)  # 75% pass rate
            
            if overall_passed:
                reason = f"All filters passed ({filter_results['checks_passed']}/{filter_results['total_checks']})"
            else:
                failed_filters = [name for name, details in filter_results['filter_details'].items() if not details['passed']]
                reason = f"Filters blocked trade: {', '.join(failed_filters)}"
            
            return overall_passed, reason, filter_results
            
        except Exception as e:
            self.logger.error(f"Error checking smart filters: {e}")
            return False, f"Filter check error: {e}", {}
    
    def _check_market_quality(self, df: pd.DataFrame, symbol: str) -> Tuple[bool, str, Dict[str, Any]]:
        """Check overall market quality"""
        try:
            if len(df) < 20:
                return False, "Insufficient data for market quality assessment", {}
            
            quality_score = 100
            issues = []
            
            # Check for gaps
            gaps = self._detect_price_gaps(df)
            if gaps > 0:
                quality_score -= gaps * 20
                issues.append(f"{gaps} price gaps detected")
            
            # Check for extreme volatility
            current_atr = df['high'].rolling(14).std().iloc[-1]
            avg_atr = df['high'].rolling(14).std().tail(50).mean()
            
            if current_atr > avg_atr * 2:
                quality_score -= 30
                issues.append("Extreme volatility detected")
            
            # Check for trending vs ranging market
            price_range = df['high'].tail(20).max() - df['low'].tail(20).min()
            avg_candle_size = (df['high'] - df['low']).tail(20).mean()
            
            if price_range < avg_candle_size * 15:  # Very tight range
                quality_score -= 20
                issues.append("Low volatility market")
            
            passed = quality_score >= 60
            
            return passed, f"Market quality: {quality_score}/100", {
                'quality_score': quality_score,
                'issues': issues,
                'gaps': gaps,
                'volatility_ratio': current_atr / avg_atr if avg_atr > 0 else 1
            }
            
        except Exception as e:
            self.logger.error(f"Error checking market quality: {e}")
            return False, f"Market quality check error: {e}", {}
    
    def _check_spread_filter(self, df: pd.DataFrame, symbol: str) -> Tuple[bool, str, Dict[str, Any]]:
        """Check spread conditions"""
        try:
            # This would typically use real-time spread data from MT5
            # For simulation, we'll use a simplified approach
            
            current_spread = 0.0002  # Simulated spread (would be from MT5)
            avg_spread = 0.00015     # Simulated average spread
            
            spread_ratio = current_spread / avg_spread if avg_spread > 0 else 1
            threshold = self.filter_settings['spread_threshold_multiplier']
            
            passed = spread_ratio <= threshold
            
            if passed:
                reason = f"Spread acceptable: {current_spread:.5f} (ratio: {spread_ratio:.2f})"
            else:
                reason = f"Spread too wide: {current_spread:.5f} (ratio: {spread_ratio:.2f})"
            
            return passed, reason, {
                'current_spread': current_spread,
                'average_spread': avg_spread,
                'spread_ratio': spread_ratio,
                'threshold': threshold
            }
            
        except Exception as e:
            self.logger.error(f"Error checking spread filter: {e}")
            return False, f"Spread check error: {e}", {}
    
    def _check_volatility_filter(self, df: pd.DataFrame, symbol: str) -> Tuple[bool, str, Dict[str, Any]]:
        """Check volatility conditions"""
        try:
            if len(df) < 14:
                return False, "Insufficient data for volatility check", {}
            
            # Calculate ATR
            atr = self._calculate_atr(df, 14)
            current_atr = atr.iloc[-1]
            avg_atr = atr.tail(20).mean()
            
            # Check current candle size vs ATR
            current_candle_size = df['high'].iloc[-1] - df['low'].iloc[-1]
            candle_atr_ratio = current_candle_size / current_atr if current_atr > 0 else 1
            
            threshold = self.filter_settings['candle_size_threshold']
            passed = candle_atr_ratio <= threshold
            
            if passed:
                reason = f"Volatility acceptable: candle/ATR ratio {candle_atr_ratio:.2f}"
            else:
                reason = f"High volatility candle: candle/ATR ratio {candle_atr_ratio:.2f}"
            
            return passed, reason, {
                'current_atr': current_atr,
                'average_atr': avg_atr,
                'candle_size': current_candle_size,
                'candle_atr_ratio': candle_atr_ratio,
                'threshold': threshold
            }
            
        except Exception as e:
            self.logger.error(f"Error checking volatility filter: {e}")
            return False, f"Volatility check error: {e}", {}
    
    def _check_volume_filter(self, df: pd.DataFrame, symbol: str) -> Tuple[bool, str, Dict[str, Any]]:
        """Check volume conditions"""
        try:
            if 'volume' not in df.columns:
                # Use tick volume approximation
                df['volume'] = df['high'] - df['low']
            
            current_volume = df['volume'].iloc[-1]
            avg_volume = df['volume'].tail(20).mean()
            
            volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
            threshold = self.filter_settings['volume_threshold']
            
            passed = volume_ratio >= threshold
            
            if passed:
                reason = f"Volume acceptable: {volume_ratio:.2f}x average"
            else:
                reason = f"Low volume: {volume_ratio:.2f}x average"
            
            return passed, reason, {
                'current_volume': current_volume,
                'average_volume': avg_volume,
                'volume_ratio': volume_ratio,
                'threshold': threshold
            }
            
        except Exception as e:
            self.logger.error(f"Error checking volume filter: {e}")
            return False, f"Volume check error: {e}", {}
    
    def _check_adr_filter(self, df: pd.DataFrame, symbol: str) -> Tuple[bool, str, Dict[str, Any]]:
        """Check Average Daily Range filter"""
        try:
            if len(df) < 20:
                return False, "Insufficient data for ADR check", {}
            
            # Calculate ADR (Average Daily Range)
            daily_ranges = (df['high'] - df['low']).tail(20)
            adr = daily_ranges.mean()
            
            # Calculate current session range
            current_range = df['high'].tail(1).max() - df['low'].tail(1).min()
            
            # Check how much of ADR has been used
            adr_usage = current_range / adr if adr > 0 else 0
            threshold = self.filter_settings['adr_threshold']
            
            passed = adr_usage <= threshold
            
            if passed:
                reason = f"ADR usage acceptable: {adr_usage:.2f} ({adr_usage*100:.1f}%)"
            else:
                reason = f"High ADR usage: {adr_usage:.2f} ({adr_usage*100:.1f}%)"
            
            return passed, reason, {
                'adr': adr,
                'current_range': current_range,
                'adr_usage': adr_usage,
                'usage_percent': adr_usage * 100,
                'threshold': threshold
            }
            
        except Exception as e:
            self.logger.error(f"Error checking ADR filter: {e}")
            return False, f"ADR check error: {e}", {}
    
    def _check_session_filter(self, symbol: str, symbol_config: Dict[str, Any]) -> Tuple[bool, str, Dict[str, Any]]:
        """Check trading session conditions"""
        try:
            current_time = datetime.now().time()
            current_hour = current_time.hour
            
            # Define session times (GMT)
            sessions = {
                'tokyo': (23, 8),
                'london': (7, 16),
                'new_york': (12, 21),
                'sydney': (21, 6)
            }
            
            active_sessions = []
            for session, (start, end) in sessions.items():
                if symbol_config.get('trading_hours', {}).get(session, False):
                    if start <= end:  # Normal session
                        if start <= current_hour < end:
                            active_sessions.append(session)
                    else:  # Session crosses midnight
                        if current_hour >= start or current_hour < end:
                            active_sessions.append(session)
            
            # Check for Asian session (lower activity)
            is_asian_session = 'tokyo' in active_sessions and len(active_sessions) == 1
            
            passed = len(active_sessions) > 0 and not is_asian_session
            
            if passed:
                reason = f"Active trading sessions: {', '.join(active_sessions)}"
            elif is_asian_session:
                reason = "Only Asian session active (low activity period)"
            else:
                reason = "No active trading sessions"
            
            return passed, reason, {
                'active_sessions': active_sessions,
                'current_hour': current_hour,
                'is_asian_session': is_asian_session
            }
            
        except Exception as e:
            self.logger.error(f"Error checking session filter: {e}")
            return False, f"Session check error: {e}", {}
    
    def _check_liquidity_hunt_filter(self, df: pd.DataFrame, symbol: str) -> Tuple[bool, str, Dict[str, Any]]:
        """Check for liquidity hunt patterns"""
        try:
            if len(df) < 10:
                return False, "Insufficient data for liquidity hunt check", {}
            
            # Check for fast price movements (potential liquidity grabs)
            recent_moves = []
            for i in range(-5, 0):
                if i + len(df) >= 0:
                    candle_range = df['high'].iloc[i] - df['low'].iloc[i]
                    atr = self._calculate_atr(df, 14).iloc[i]
                    move_ratio = candle_range / atr if atr > 0 else 0
                    recent_moves.append(move_ratio)
            
            # Check for recent liquidity hunt
            max_move_ratio = max(recent_moves) if recent_moves else 0
            threshold = self.filter_settings['liquidity_hunt_threshold']
            
            # Check for wicks (potential liquidity grabs)
            recent_wick_ratio = self._calculate_wick_ratio(df.tail(5))
            
            passed = max_move_ratio <= threshold and recent_wick_ratio < 0.7
            
            if passed:
                reason = f"No liquidity hunt detected (max move: {max_move_ratio:.2f}x ATR)"
            else:
                reason = f"Potential liquidity hunt detected (max move: {max_move_ratio:.2f}x ATR)"
            
            return passed, reason, {
                'max_move_ratio': max_move_ratio,
                'recent_moves': recent_moves,
                'wick_ratio': recent_wick_ratio,
                'threshold': threshold
            }
            
        except Exception as e:
            self.logger.error(f"Error checking liquidity hunt filter: {e}")
            return False, f"Liquidity hunt check error: {e}", {}
    
    def _check_risk_filters(self, account_info: Dict[str, Any], trading_stats: Dict[str, Any]) -> Tuple[bool, str, Dict[str, Any]]:
        """Check risk management filters"""
        try:
            risk_issues = []
            
            # Check consecutive losses
            consecutive_losses = trading_stats.get('consecutive_losses', 0)
            consecutive_limit = self.filter_settings['consecutive_loss_limit']
            
            if consecutive_losses >= consecutive_limit:
                risk_issues.append(f"Consecutive losses: {consecutive_losses}")
            
            # Check daily loss
            daily_pnl = trading_stats.get('daily_pnl', 0)
            daily_loss_limit = self.filter_settings['daily_loss_limit']
            
            if daily_pnl < -(daily_loss_limit * account_info.get('balance', 0)):
                risk_issues.append(f"Daily loss limit exceeded: {daily_pnl}")
            
            # Check equity drawdown
            current_equity = account_info.get('equity', 0)
            starting_balance = account_info.get('balance', current_equity)
            equity_drawdown = (starting_balance - current_equity) / starting_balance if starting_balance > 0 else 0
            
            drawdown_limit = self.filter_settings['equity_drawdown_limit']
            if equity_drawdown > drawdown_limit:
                risk_issues.append(f"Equity drawdown: {equity_drawdown:.2%}")
            
            passed = len(risk_issues) == 0
            
            if passed:
                reason = "All risk filters passed"
            else:
                reason = f"Risk filters triggered: {', '.join(risk_issues)}"
            
            return passed, reason, {
                'consecutive_losses': consecutive_losses,
                'daily_pnl': daily_pnl,
                'equity_drawdown': equity_drawdown,
                'risk_issues': risk_issues
            }
            
        except Exception as e:
            self.logger.error(f"Error checking risk filters: {e}")
            return False, f"Risk check error: {e}", {}
    
    def _detect_price_gaps(self, df: pd.DataFrame) -> int:
        """Detect price gaps in recent data"""
        try:
            gaps = 0
            
            for i in range(1, min(len(df), 10)):  # Check last 10 candles
                prev_close = df['close'].iloc[i-1]
                current_open = df['open'].iloc[i]
                
                # Check for gap (difference > 0.1%)
                gap_size = abs(current_open - prev_close) / prev_close
                if gap_size > 0.001:
                    gaps += 1
            
            return gaps
            
        except Exception as e:
            self.logger.error(f"Error detecting price gaps: {e}")
            return 0
    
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
    
    def _calculate_wick_ratio(self, df: pd.DataFrame) -> float:
        """Calculate average wick ratio for recent candles"""
        try:
            wick_ratios = []
            
            for i in range(len(df)):
                candle = df.iloc[i]
                body_size = abs(candle['close'] - candle['open'])
                upper_wick = candle['high'] - max(candle['open'], candle['close'])
                lower_wick = min(candle['open'], candle['close']) - candle['low']
                total_range = candle['high'] - candle['low']
                
                if total_range > 0:
                    wick_ratio = (upper_wick + lower_wick) / total_range
                    wick_ratios.append(wick_ratio)
            
            return np.mean(wick_ratios) if wick_ratios else 0
            
        except Exception as e:
            self.logger.error(f"Error calculating wick ratio: {e}")
            return 0
    
    def get_filter_summary(self, filter_results: Dict[str, Any]) -> Dict[str, Any]:
        """Get summary of filter results"""
        try:
            summary = {
                'overall_passed': filter_results['checks_passed'] >= (filter_results['total_checks'] * 0.75),
                'pass_rate': (filter_results['checks_passed'] / filter_results['total_checks']) * 100,
                'failed_filters': [],
                'warning_filters': [],
                'recommendations': []
            }
            
            for filter_name, filter_details in filter_results['filter_details'].items():
                if not filter_details['passed']:
                    summary['failed_filters'].append({
                        'name': filter_name,
                        'reason': filter_details['reason']
                    })
                elif filter_name in ['market_quality', 'volatility']:  # Warning filters
                    summary['warning_filters'].append({
                        'name': filter_name,
                        'reason': filter_details['reason']
                    })
            
            # Generate recommendations
            if summary['failed_filters']:
                summary['recommendations'].append("Wait for better market conditions")
            
            if any(f['name'] == 'volume' for f in summary['failed_filters']):
                summary['recommendations'].append("Wait for higher volume")
            
            if any(f['name'] == 'spread' for f in summary['failed_filters']):
                summary['recommendations'].append("Wait for tighter spreads")
            
            return summary
            
        except Exception as e:
            self.logger.error(f"Error generating filter summary: {e}")
            return {'error': str(e)}
