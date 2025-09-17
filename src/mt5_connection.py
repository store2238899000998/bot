"""
MetaTrader 5 Connection Manager
Handles all MT5 API interactions and trading operations
"""

import MetaTrader5 as mt5
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import time
from .logger import logger


class MT5Connection:
    """Manages MetaTrader 5 connection and trading operations"""
    
    def __init__(self, 
                 login: Optional[int] = None,
                 password: Optional[str] = None,
                 server: Optional[str] = None,
                 timeout: int = 60000):
        """
        Initialize MT5 connection
        
        Args:
            login: MT5 account login
            password: MT5 account password
            server: MT5 server name
            timeout: Connection timeout in milliseconds
        """
        self.login = login
        self.password = password
        self.server = server
        self.timeout = timeout
        self.connected = False
        self.logger = logger
    
    def connect(self) -> bool:
        """
        Connect to MetaTrader 5
        
        Returns:
            True if connection successful
        """
        try:
            # Initialize MT5
            if not mt5.initialize():
                self.logger.error(f"MT5 initialization failed: {mt5.last_error()}")
                return False
            
            # Login if credentials provided
            if self.login and self.password and self.server:
                if not mt5.login(login=self.login, password=self.password, server=self.server):
                    self.logger.error(f"MT5 login failed: {mt5.last_error()}")
                    return False
                self.logger.info(f"Connected to MT5 account {self.login} on server {self.server}")
            else:
                self.logger.info("Connected to MT5 (using existing connection)")
            
            self.connected = True
            return True
            
        except Exception as e:
            self.logger.error(f"MT5 connection error: {e}")
            return False
    
    def disconnect(self) -> None:
        """Disconnect from MetaTrader 5"""
        try:
            mt5.shutdown()
            self.connected = False
            self.logger.info("Disconnected from MT5")
        except Exception as e:
            self.logger.error(f"MT5 disconnect error: {e}")
    
    def get_account_info(self) -> Optional[Dict]:
        """
        Get account information
        
        Returns:
            Account info dictionary or None
        """
        try:
            account_info = mt5.account_info()
            if account_info is None:
                self.logger.error(f"Failed to get account info: {mt5.last_error()}")
                return None
            
            return {
                'login': account_info.login,
                'balance': account_info.balance,
                'equity': account_info.equity,
                'margin': account_info.margin,
                'free_margin': account_info.margin_free,
                'margin_level': account_info.margin_level,
                'currency': account_info.currency,
                'leverage': account_info.leverage,
                'profit': account_info.profit
            }
        except Exception as e:
            self.logger.error(f"Error getting account info: {e}")
            return None
    
    def get_symbol_info(self, symbol: str) -> Optional[Dict]:
        """
        Get symbol information
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Symbol info dictionary or None
        """
        try:
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                self.logger.error(f"Failed to get symbol info for {symbol}: {mt5.last_error()}")
                return None
            
            return {
                'name': symbol_info.name,
                'point': symbol_info.point,
                'digits': symbol_info.digits,
                'spread': symbol_info.spread,
                'trade_contract_size': symbol_info.trade_contract_size,
                'trade_tick_value': symbol_info.trade_tick_value,
                'trade_tick_size': symbol_info.trade_tick_size,
                'trade_mode': symbol_info.trade_mode,
                'trade_stops_level': symbol_info.trade_stops_level,
                'trade_freeze_level': symbol_info.trade_freeze_level
            }
        except Exception as e:
            self.logger.error(f"Error getting symbol info for {symbol}: {e}")
            return None
    
    def get_rates(self, symbol: str, timeframe: int, count: int) -> Optional[pd.DataFrame]:
        """
        Get historical rates
        
        Args:
            symbol: Trading symbol
            timeframe: MT5 timeframe constant
            count: Number of bars
            
        Returns:
            DataFrame with OHLCV data or None
        """
        try:
            rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, count)
            if rates is None:
                self.logger.error(f"Failed to get rates for {symbol}: {mt5.last_error()}")
                return None
            
            df = pd.DataFrame(rates)
            df['time'] = pd.to_datetime(df['time'], unit='s')
            df.set_index('time', inplace=True)
            
            return df
        except Exception as e:
            self.logger.error(f"Error getting rates for {symbol}: {e}")
            return None
    
    def calculate_technical_indicators(self, df: pd.DataFrame, symbol: str) -> pd.DataFrame:
        """
        Calculate technical indicators for the given dataframe
        
        Args:
            df: OHLCV DataFrame
            symbol: Trading symbol (for strategy selection)
            
        Returns:
            DataFrame with added technical indicators
        """
        try:
            # Calculate common indicators
            df['EMA_50'] = df['close'].ewm(span=50).mean()
            df['SMA_20'] = df['close'].rolling(window=20).mean()
            df['RSI_14'] = self._calculate_rsi(df['close'], 14)
            df['ADX_14'] = self._calculate_adx(df, 14)
            df['ATR_14'] = self._calculate_atr(df, 14)
            
            # Bollinger Bands
            bb_period = 20
            bb_std = 2
            df['BB_Middle'] = df['close'].rolling(window=bb_period).mean()
            bb_std_val = df['close'].rolling(window=bb_period).std()
            df['BB_Upper'] = df['BB_Middle'] + (bb_std_val * bb_std)
            df['BB_Lower'] = df['BB_Middle'] - (bb_std_val * bb_std)
            df['BB_Width'] = (df['BB_Upper'] - df['BB_Lower']) / df['BB_Middle'] * 100
            
            # XAUUSD specific indicators
            if symbol == "XAUUSD":
                df['ATR_Avg'] = df['ATR_14'].rolling(window=20).mean()
                df['Range_High'] = df['high'].rolling(window=20).max()
                df['Range_Low'] = df['low'].rolling(window=20).min()
                df['Range_Width'] = df['Range_High'] - df['Range_Low']
            
            return df
        except Exception as e:
            self.logger.error(f"Error calculating indicators for {symbol}: {e}")
            return df
    
    def _calculate_rsi(self, prices: pd.Series, period: int) -> pd.Series:
        """Calculate RSI indicator"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def _calculate_adx(self, df: pd.DataFrame, period: int) -> pd.Series:
        """Calculate ADX indicator"""
        high = df['high']
        low = df['low']
        close = df['close']
        
        # Calculate True Range
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # Calculate Directional Movement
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
    
    def _calculate_atr(self, df: pd.DataFrame, period: int) -> pd.Series:
        """Calculate ATR indicator"""
        high = df['high']
        low = df['low']
        close = df['close']
        
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        atr = tr.rolling(window=period).mean()
        return atr
    
    def get_current_positions(self, symbol: Optional[str] = None) -> List[Dict]:
        """
        Get current open positions
        
        Args:
            symbol: Specific symbol to filter (optional)
            
        Returns:
            List of position dictionaries
        """
        try:
            positions = mt5.positions_get(symbol=symbol) if symbol else mt5.positions_get()
            if positions is None:
                return []
            
            return [
                {
                    'ticket': pos.ticket,
                    'symbol': pos.symbol,
                    'type': 'BUY' if pos.type == 0 else 'SELL',
                    'volume': pos.volume,
                    'price_open': pos.price_open,
                    'price_current': pos.price_current,
                    'sl': pos.sl,
                    'tp': pos.tp,
                    'profit': pos.profit,
                    'swap': pos.swap,
                    'time': datetime.fromtimestamp(pos.time),
                    'magic': pos.magic,
                    'comment': pos.comment
                }
                for pos in positions
            ]
        except Exception as e:
            self.logger.error(f"Error getting positions: {e}")
            return []
    
    def send_order(self, 
                   symbol: str,
                   order_type: str,
                   volume: float,
                   price: Optional[float] = None,
                   sl: Optional[float] = None,
                   tp: Optional[float] = None,
                   comment: str = "Trading Bot",
                   magic: int = 123456) -> Optional[Dict]:
        """
        Send trading order
        
        Args:
            symbol: Trading symbol
            order_type: 'BUY', 'SELL', 'BUY_STOP', 'SELL_STOP', 'BUY_LIMIT', 'SELL_LIMIT'
            volume: Order volume
            price: Order price (for pending orders)
            sl: Stop loss
            tp: Take profit
            comment: Order comment
            magic: Magic number
            
        Returns:
            Order result dictionary or None
        """
        try:
            symbol_info = self.get_symbol_info(symbol)
            if not symbol_info:
                return None
            
            # Prepare request
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": volume,
                "type": self._get_order_type(order_type),
                "magic": magic,
                "comment": comment,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            
            # Set price for market orders
            if order_type in ['BUY', 'SELL']:
                if order_type == 'BUY':
                    request["price"] = mt5.symbol_info_tick(symbol).ask
                else:
                    request["price"] = mt5.symbol_info_tick(symbol).bid
            elif price:
                request["price"] = price
                request["action"] = mt5.TRADE_ACTION_PENDING
            
            # Set SL and TP
            if sl:
                request["sl"] = sl
            if tp:
                request["tp"] = tp
            
            # Send order
            result = mt5.order_send(request)
            if result is None:
                self.logger.error(f"Failed to send order: {mt5.last_error()}")
                return None
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                self.logger.error(f"Order failed: {result.retcode} - {result.comment}")
                return None
            
            self.logger.info(f"Order sent successfully: {symbol} {order_type} {volume} @ {result.price}")
            return {
                'retcode': result.retcode,
                'deal': result.deal,
                'order': result.order,
                'volume': result.volume,
                'price': result.price,
                'comment': result.comment
            }
            
        except Exception as e:
            self.logger.error(f"Error sending order: {e}")
            return None
    
    def _get_order_type(self, order_type: str) -> int:
        """Convert order type string to MT5 constant"""
        order_types = {
            'BUY': mt5.ORDER_TYPE_BUY,
            'SELL': mt5.ORDER_TYPE_SELL,
            'BUY_STOP': mt5.ORDER_TYPE_BUY_STOP,
            'SELL_STOP': mt5.ORDER_TYPE_SELL_STOP,
            'BUY_LIMIT': mt5.ORDER_TYPE_BUY_LIMIT,
            'SELL_LIMIT': mt5.ORDER_TYPE_SELL_LIMIT
        }
        return order_types.get(order_type, mt5.ORDER_TYPE_BUY)
    
    def modify_position(self, 
                       ticket: int,
                       sl: Optional[float] = None,
                       tp: Optional[float] = None) -> bool:
        """
        Modify existing position
        
        Args:
            ticket: Position ticket
            sl: New stop loss
            tp: New take profit
            
        Returns:
            True if modification successful
        """
        try:
            request = {
                "action": mt5.TRADE_ACTION_SLTP,
                "symbol": "",
                "position": ticket,
            }
            
            if sl is not None:
                request["sl"] = sl
            if tp is not None:
                request["tp"] = tp
            
            result = mt5.order_send(request)
            if result is None:
                self.logger.error(f"Failed to modify position {ticket}: {mt5.last_error()}")
                return False
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                self.logger.error(f"Position modification failed: {result.retcode} - {result.comment}")
                return False
            
            self.logger.info(f"Position {ticket} modified successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error modifying position {ticket}: {e}")
            return False
    
    def close_position(self, ticket: int, volume: Optional[float] = None) -> bool:
        """
        Close position
        
        Args:
            ticket: Position ticket
            volume: Volume to close (None for full position)
            
        Returns:
            True if close successful
        """
        try:
            positions = self.get_current_positions()
            position = next((p for p in positions if p['ticket'] == ticket), None)
            
            if not position:
                self.logger.error(f"Position {ticket} not found")
                return False
            
            close_volume = volume if volume else position['volume']
            close_type = mt5.ORDER_TYPE_SELL if position['type'] == 'BUY' else mt5.ORDER_TYPE_BUY
            
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": position['symbol'],
                "volume": close_volume,
                "type": close_type,
                "position": ticket,
                "magic": position['magic'],
                "comment": "Close by bot",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            
            if close_type == mt5.ORDER_TYPE_SELL:
                request["price"] = mt5.symbol_info_tick(position['symbol']).bid
            else:
                request["price"] = mt5.symbol_info_tick(position['symbol']).ask
            
            result = mt5.order_send(request)
            if result is None:
                self.logger.error(f"Failed to close position {ticket}: {mt5.last_error()}")
                return False
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                self.logger.error(f"Position close failed: {result.retcode} - {result.comment}")
                return False
            
            self.logger.info(f"Position {ticket} closed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error closing position {ticket}: {e}")
            return False
