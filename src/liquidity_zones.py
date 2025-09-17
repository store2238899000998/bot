"""
Liquidity Zones and Order Block Detection System
Identifies institutional entry points and key support/resistance levels
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from .logger import logger


class LiquidityZoneDetector:
    """Detects liquidity zones, order blocks, and institutional levels"""
    
    def __init__(self):
        """Initialize Liquidity Zone Detector"""
        self.logger = logger
        self.zones = {}
        
        self.logger.info("Liquidity Zone Detector initialized")
    
    def detect_liquidity_zones(self, df: pd.DataFrame, symbol: str) -> Dict[str, Any]:
        """
        Detect all types of liquidity zones
        
        Args:
            df: OHLCV DataFrame
            symbol: Trading symbol
            
        Returns:
            Dictionary with detected zones
        """
        try:
            if len(df) < 50:
                return {'error': 'Insufficient data for zone detection'}
            
            zones_analysis = {
                'symbol': symbol,
                'support_resistance': self._detect_support_resistance(df),
                'order_blocks': self._detect_order_blocks(df),
                'imbalance_zones': self._detect_imbalance_zones(df),
                'liquidity_pools': self._detect_liquidity_pools(df),
                'fair_value_gaps': self._detect_fair_value_gaps(df)
            }
            
            # Combine and rank zones by importance
            zones_analysis['combined_zones'] = self._combine_and_rank_zones(zones_analysis)
            
            return zones_analysis
            
        except Exception as e:
            self.logger.error(f"Error detecting liquidity zones: {e}")
            return {'error': str(e)}
    
    def _detect_support_resistance(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect support and resistance levels"""
        try:
            # Find swing highs and lows
            swing_highs = self._find_swing_points(df, 'high', 'high', 5)
            swing_lows = self._find_swing_points(df, 'low', 'low', 5)
            
            # Cluster similar levels
            resistance_levels = self._cluster_levels(swing_highs, df['high'].std() * 0.5)
            support_levels = self._cluster_levels(swing_lows, df['low'].std() * 0.5)
            
            zones = []
            
            # Add resistance zones
            for level in resistance_levels:
                zones.append({
                    'type': 'RESISTANCE',
                    'level': level,
                    'strength': self._calculate_level_strength(df, level, 'resistance'),
                    'touches': self._count_level_touches(df, level, 'resistance'),
                    'last_touch': self._get_last_touch_time(df, level, 'resistance')
                })
            
            # Add support zones
            for level in support_levels:
                zones.append({
                    'type': 'SUPPORT',
                    'level': level,
                    'strength': self._calculate_level_strength(df, level, 'support'),
                    'touches': self._count_level_touches(df, level, 'support'),
                    'last_touch': self._get_last_touch_time(df, level, 'support')
                })
            
            return zones
            
        except Exception as e:
            self.logger.error(f"Error detecting support/resistance: {e}")
            return []
    
    def _detect_order_blocks(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect order blocks (institutional zones)"""
        try:
            order_blocks = []
            
            # Look for strong moves followed by consolidation
            for i in range(20, len(df) - 10):
                # Check for strong bullish move
                if self._is_strong_bullish_move(df, i):
                    ob = self._find_bullish_order_block(df, i)
                    if ob:
                        order_blocks.append(ob)
                
                # Check for strong bearish move
                if self._is_strong_bearish_move(df, i):
                    ob = self._find_bearish_order_block(df, i)
                    if ob:
                        order_blocks.append(ob)
            
            return order_blocks
            
        except Exception as e:
            self.logger.error(f"Error detecting order blocks: {e}")
            return []
    
    def _detect_imbalance_zones(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect imbalance zones (fair value gaps)"""
        try:
            imbalances = []
            
            for i in range(2, len(df) - 1):
                # Bullish imbalance (gap up)
                if (df['low'].iloc[i] > df['high'].iloc[i-1] and 
                    df['low'].iloc[i] > df['high'].iloc[i-2]):
                    
                    imbalances.append({
                        'type': 'BULLISH_IMBALANCE',
                        'top': df['high'].iloc[i],
                        'bottom': df['low'].iloc[i-1],
                        'strength': self._calculate_imbalance_strength(df, i, 'bullish'),
                        'created_at': df.index[i]
                    })
                
                # Bearish imbalance (gap down)
                if (df['high'].iloc[i] < df['low'].iloc[i-1] and 
                    df['high'].iloc[i] < df['low'].iloc[i-2]):
                    
                    imbalances.append({
                        'type': 'BEARISH_IMBALANCE',
                        'top': df['low'].iloc[i-1],
                        'bottom': df['high'].iloc[i],
                        'strength': self._calculate_imbalance_strength(df, i, 'bearish'),
                        'created_at': df.index[i]
                    })
            
            return imbalances
            
        except Exception as e:
            self.logger.error(f"Error detecting imbalance zones: {e}")
            return []
    
    def _detect_liquidity_pools(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect liquidity pools (equal highs/lows)"""
        try:
            liquidity_pools = []
            
            # Find equal highs
            equal_highs = self._find_equal_levels(df, 'high', 0.0001)
            for level in equal_highs:
                liquidity_pools.append({
                    'type': 'EQUAL_HIGHS',
                    'level': level,
                    'strength': len([h for h in equal_highs if abs(h - level) < 0.0001]),
                    'description': 'Liquidity pool above market'
                })
            
            # Find equal lows
            equal_lows = self._find_equal_levels(df, 'low', 0.0001)
            for level in equal_lows:
                liquidity_pools.append({
                    'type': 'EQUAL_LOWS',
                    'level': level,
                    'strength': len([l for l in equal_lows if abs(l - level) < 0.0001]),
                    'description': 'Liquidity pool below market'
                })
            
            return liquidity_pools
            
        except Exception as e:
            self.logger.error(f"Error detecting liquidity pools: {e}")
            return []
    
    def _detect_fair_value_gaps(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """Detect fair value gaps (3-candle patterns)"""
        try:
            fvgs = []
            
            for i in range(2, len(df) - 1):
                # Bullish FVG
                if (df['low'].iloc[i] > df['high'].iloc[i-2]):
                    fvgs.append({
                        'type': 'BULLISH_FVG',
                        'top': df['low'].iloc[i],
                        'bottom': df['high'].iloc[i-2],
                        'strength': 1.0,
                        'created_at': df.index[i]
                    })
                
                # Bearish FVG
                if (df['high'].iloc[i] < df['low'].iloc[i-2]):
                    fvgs.append({
                        'type': 'BEARISH_FVG',
                        'top': df['low'].iloc[i-2],
                        'bottom': df['high'].iloc[i],
                        'strength': 1.0,
                        'created_at': df.index[i]
                    })
            
            return fvgs
            
        except Exception as e:
            self.logger.error(f"Error detecting fair value gaps: {e}")
            return []
    
    def _find_swing_points(self, df: pd.DataFrame, price_column: str, extreme_column: str, lookback: int) -> List[float]:
        """Find swing highs or lows"""
        try:
            swing_points = []
            
            for i in range(lookback, len(df) - lookback):
                current_value = df[extreme_column].iloc[i]
                
                # Check if it's a swing high/low
                is_extreme = True
                for j in range(i - lookback, i + lookback + 1):
                    if j != i and df[extreme_column].iloc[j] >= current_value:
                        is_extreme = False
                        break
                
                if is_extreme:
                    swing_points.append(current_value)
            
            return swing_points
            
        except Exception as e:
            self.logger.error(f"Error finding swing points: {e}")
            return []
    
    def _cluster_levels(self, levels: List[float], tolerance: float) -> List[float]:
        """Cluster similar levels together"""
        try:
            if not levels:
                return []
            
            clusters = []
            sorted_levels = sorted(levels)
            
            current_cluster = [sorted_levels[0]]
            
            for level in sorted_levels[1:]:
                if level - current_cluster[-1] <= tolerance:
                    current_cluster.append(level)
                else:
                    # Average the cluster
                    clusters.append(np.mean(current_cluster))
                    current_cluster = [level]
            
            # Add the last cluster
            if current_cluster:
                clusters.append(np.mean(current_cluster))
            
            return clusters
            
        except Exception as e:
            self.logger.error(f"Error clustering levels: {e}")
            return levels
    
    def _calculate_level_strength(self, df: pd.DataFrame, level: float, level_type: str) -> float:
        """Calculate the strength of a support/resistance level"""
        try:
            touches = self._count_level_touches(df, level, level_type)
            volume_factor = 1.0
            
            # Adjust strength based on volume at touches
            if 'volume' in df.columns:
                touch_volumes = []
                for i in range(len(df)):
                    if level_type == 'support':
                        if abs(df['low'].iloc[i] - level) < df['low'].std() * 0.1:
                            touch_volumes.append(df['volume'].iloc[i])
                    else:  # resistance
                        if abs(df['high'].iloc[i] - level) < df['high'].std() * 0.1:
                            touch_volumes.append(df['volume'].iloc[i])
                
                if touch_volumes:
                    volume_factor = np.mean(touch_volumes) / df['volume'].mean()
            
            strength = min(touches * volume_factor * 20, 100)
            return strength
            
        except Exception as e:
            self.logger.error(f"Error calculating level strength: {e}")
            return 0
    
    def _count_level_touches(self, df: pd.DataFrame, level: float, level_type: str) -> int:
        """Count how many times price touched a level"""
        try:
            touches = 0
            tolerance = df['close'].std() * 0.05
            
            for i in range(len(df)):
                if level_type == 'support':
                    if abs(df['low'].iloc[i] - level) <= tolerance:
                        touches += 1
                else:  # resistance
                    if abs(df['high'].iloc[i] - level) <= tolerance:
                        touches += 1
            
            return touches
            
        except Exception as e:
            self.logger.error(f"Error counting level touches: {e}")
            return 0
    
    def _get_last_touch_time(self, df: pd.DataFrame, level: float, level_type: str) -> Optional[datetime]:
        """Get the time of the last touch of a level"""
        try:
            tolerance = df['close'].std() * 0.05
            
            for i in range(len(df) - 1, -1, -1):
                if level_type == 'support':
                    if abs(df['low'].iloc[i] - level) <= tolerance:
                        return df.index[i]
                else:  # resistance
                    if abs(df['high'].iloc[i] - level) <= tolerance:
                        return df.index[i]
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error getting last touch time: {e}")
            return None
    
    def _is_strong_bullish_move(self, df: pd.DataFrame, index: int) -> bool:
        """Check if there's a strong bullish move at index"""
        try:
            if index < 5 or index >= len(df) - 5:
                return False
            
            # Check for strong bullish candle
            current_candle = df.iloc[index]
            prev_candle = df.iloc[index - 1]
            
            body_size = abs(current_candle['close'] - current_candle['open'])
            candle_range = current_candle['high'] - current_candle['low']
            
            # Strong bullish candle criteria
            is_bullish = current_candle['close'] > current_candle['open']
            strong_body = body_size > candle_range * 0.6
            breaks_previous = current_candle['close'] > prev_candle['high']
            
            return is_bullish and strong_body and breaks_previous
            
        except Exception as e:
            self.logger.error(f"Error checking bullish move: {e}")
            return False
    
    def _is_strong_bearish_move(self, df: pd.DataFrame, index: int) -> bool:
        """Check if there's a strong bearish move at index"""
        try:
            if index < 5 or index >= len(df) - 5:
                return False
            
            # Check for strong bearish candle
            current_candle = df.iloc[index]
            prev_candle = df.iloc[index - 1]
            
            body_size = abs(current_candle['close'] - current_candle['open'])
            candle_range = current_candle['high'] - current_candle['low']
            
            # Strong bearish candle criteria
            is_bearish = current_candle['close'] < current_candle['open']
            strong_body = body_size > candle_range * 0.6
            breaks_previous = current_candle['close'] < prev_candle['low']
            
            return is_bearish and strong_body and breaks_previous
            
        except Exception as e:
            self.logger.error(f"Error checking bearish move: {e}")
            return False
    
    def _find_bullish_order_block(self, df: pd.DataFrame, start_index: int) -> Optional[Dict[str, Any]]:
        """Find bullish order block after strong move"""
        try:
            # Look for consolidation after the strong move
            consolidation_start = start_index + 1
            
            for i in range(consolidation_start, min(consolidation_start + 10, len(df))):
                # Check if price is consolidating
                if (df['low'].iloc[i] > df['low'].iloc[start_index] and 
                    df['high'].iloc[i] < df['high'].iloc[start_index] * 1.001):
                    
                    return {
                        'type': 'BULLISH_ORDER_BLOCK',
                        'top': df['high'].iloc[start_index],
                        'bottom': df['low'].iloc[start_index],
                        'strength': 80.0,
                        'created_at': df.index[start_index]
                    }
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error finding bullish order block: {e}")
            return None
    
    def _find_bearish_order_block(self, df: pd.DataFrame, start_index: int) -> Optional[Dict[str, Any]]:
        """Find bearish order block after strong move"""
        try:
            # Look for consolidation after the strong move
            consolidation_start = start_index + 1
            
            for i in range(consolidation_start, min(consolidation_start + 10, len(df))):
                # Check if price is consolidating
                if (df['high'].iloc[i] < df['high'].iloc[start_index] and 
                    df['low'].iloc[i] > df['low'].iloc[start_index] * 0.999):
                    
                    return {
                        'type': 'BEARISH_ORDER_BLOCK',
                        'top': df['high'].iloc[start_index],
                        'bottom': df['low'].iloc[start_index],
                        'strength': 80.0,
                        'created_at': df.index[start_index]
                    }
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error finding bearish order block: {e}")
            return None
    
    def _calculate_imbalance_strength(self, df: pd.DataFrame, index: int, imbalance_type: str) -> float:
        """Calculate the strength of an imbalance zone"""
        try:
            if imbalance_type == 'bullish':
                gap_size = df['low'].iloc[index] - df['high'].iloc[index-1]
            else:
                gap_size = df['low'].iloc[index-1] - df['high'].iloc[index]
            
            # Normalize by ATR
            atr = df['high'].rolling(14).std().iloc[index]
            strength = min((gap_size / atr) * 50, 100)
            
            return max(strength, 10)  # Minimum strength
            
        except Exception as e:
            self.logger.error(f"Error calculating imbalance strength: {e}")
            return 10
    
    def _find_equal_levels(self, df: pd.DataFrame, price_column: str, tolerance: float) -> List[float]:
        """Find equal highs or lows"""
        try:
            levels = []
            values = df[price_column].values
            
            for i in range(len(values)):
                current_value = values[i]
                
                # Find similar values
                similar_values = [v for v in values if abs(v - current_value) <= tolerance]
                
                if len(similar_values) >= 2:
                    levels.append(current_value)
            
            return list(set(levels))  # Remove duplicates
            
        except Exception as e:
            self.logger.error(f"Error finding equal levels: {e}")
            return []
    
    def _combine_and_rank_zones(self, zones_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Combine and rank all zones by importance"""
        try:
            all_zones = []
            
            # Add all zone types
            for zone_type, zones in zones_analysis.items():
                if zone_type != 'symbol' and isinstance(zones, list):
                    for zone in zones:
                        zone['source'] = zone_type
                        all_zones.append(zone)
            
            # Rank by strength and proximity to current price
            current_price = zones_analysis.get('current_price', 0)
            
            def zone_score(zone):
                strength = zone.get('strength', 0)
                proximity_bonus = 0
                
                # Add proximity bonus for zones close to current price
                if current_price > 0:  # Prevent divide by zero
                    if 'level' in zone:
                        distance = abs(zone['level'] - current_price) / current_price
                        proximity_bonus = max(0, 20 - distance * 1000)
                    elif 'top' in zone and 'bottom' in zone:
                        zone_center = (zone['top'] + zone['bottom']) / 2
                        distance = abs(zone_center - current_price) / current_price
                        proximity_bonus = max(0, 20 - distance * 1000)
                
                return strength + proximity_bonus
            
            # Sort by score
            all_zones.sort(key=zone_score, reverse=True)
            
            return all_zones[:10]  # Return top 10 most important zones
            
        except Exception as e:
            self.logger.error(f"Error combining and ranking zones: {e}")
            return []
    
    def get_entry_zones(self, df: pd.DataFrame, symbol: str, signal: str) -> List[Dict[str, Any]]:
        """
        Get relevant entry zones for a trading signal
        
        Args:
            df: OHLCV DataFrame
            symbol: Trading symbol
            signal: Trading signal ('BUY' or 'SELL')
            
        Returns:
            List of relevant entry zones
        """
        try:
            zones_analysis = self.detect_liquidity_zones(df, symbol)
            
            if 'error' in zones_analysis:
                return []
            
            relevant_zones = []
            
            for zone in zones_analysis.get('combined_zones', []):
                # Filter zones based on signal type
                if signal == 'BUY':
                    if zone['type'] in ['SUPPORT', 'BULLISH_ORDER_BLOCK', 'BULLISH_IMBALANCE', 'BULLISH_FVG']:
                        relevant_zones.append(zone)
                elif signal == 'SELL':
                    if zone['type'] in ['RESISTANCE', 'BEARISH_ORDER_BLOCK', 'BEARISH_IMBALANCE', 'BEARISH_FVG']:
                        relevant_zones.append(zone)
            
            return relevant_zones
            
        except Exception as e:
            self.logger.error(f"Error getting entry zones: {e}")
            return []
