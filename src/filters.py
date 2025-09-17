"""
Trading Filters for MetaTrader 5 Trading Bot
Handles news filtering and session management
"""

import requests
import pandas as pd
from datetime import datetime, timedelta, time
from typing import Dict, List, Optional, Tuple, Any
import pytz
from .logger import logger


class NewsFilter:
    """Handles news event filtering to avoid trading during high-impact news"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize News Filter
        
        Args:
            config: News filter configuration
        """
        self.config = config
        self.logger = logger
        
        # News filter settings
        self.enabled = config.get('enabled', True)
        self.forex_factory_api = config.get('forex_factory_api', True)
        self.block_minutes_before = config.get('block_minutes_before', 15)
        self.block_minutes_after = config.get('block_minutes_after', 15)
        self.high_impact_only = config.get('high_impact_only', True)
        
        # Cache for news events
        self.news_events = []
        self.last_news_update = None
        self.news_cache_duration = timedelta(hours=1)
        
        self.logger.info("News Filter initialized")
    
    def is_trading_blocked(self, symbol: str, current_time: Optional[datetime] = None) -> Tuple[bool, str]:
        """
        Check if trading is blocked due to news events
        
        Args:
            symbol: Trading symbol
            current_time: Current time (defaults to now)
            
        Returns:
            Tuple of (is_blocked, reason)
        """
        try:
            if not self.enabled:
                return False, "News filter disabled"
            
            if current_time is None:
                current_time = datetime.now()
            
            # Update news events if needed
            self._update_news_events_if_needed()
            
            # Check for blocking news events
            for event in self.news_events:
                if self._is_event_blocking(event, symbol, current_time):
                    return True, f"High impact news: {event.get('title', 'Unknown')}"
            
            return False, "No blocking news events"
            
        except Exception as e:
            self.logger.error(f"Error checking news filter: {e}")
            return False, "News filter error"
    
    def _update_news_events_if_needed(self) -> None:
        """Update news events if cache is stale"""
        try:
            if (self.last_news_update is None or 
                datetime.now() - self.last_news_update > self.news_cache_duration):
                
                self._fetch_news_events()
                self.last_news_update = datetime.now()
                
        except Exception as e:
            self.logger.error(f"Error updating news events: {e}")
    
    def _fetch_news_events(self) -> None:
        """Fetch news events from Forex Factory or other sources"""
        try:
            if self.forex_factory_api:
                self._fetch_forex_factory_news()
            else:
                # Fallback to manual news list or other API
                self._fetch_manual_news()
                
        except Exception as e:
            self.logger.error(f"Error fetching news events: {e}")
    
    def _fetch_forex_factory_news(self) -> None:
        """Fetch news from Forex Factory (simplified implementation)"""
        try:
            # Note: This is a simplified implementation
            # In production, you would use a proper Forex Factory API or web scraping
            today = datetime.now().date()
            tomorrow = today + timedelta(days=1)
            
            # Sample news events (replace with actual API calls)
            sample_events = [
                {
                    'title': 'Non-Farm Payrolls',
                    'date': today,
                    'time': time(12, 30),  # 12:30 GMT
                    'impact': 'HIGH',
                    'currency': 'USD'
                },
                {
                    'title': 'ECB Interest Rate Decision',
                    'date': today,
                    'time': time(12, 45),  # 12:45 GMT
                    'impact': 'HIGH',
                    'currency': 'EUR'
                }
            ]
            
            self.news_events = sample_events
            self.logger.info(f"Fetched {len(self.news_events)} news events")
            
        except Exception as e:
            self.logger.error(f"Error fetching Forex Factory news: {e}")
            self.news_events = []
    
    def _fetch_manual_news(self) -> None:
        """Fetch manually configured news events"""
        try:
            # This could be loaded from a configuration file or database
            manual_events = [
                {
                    'title': 'FOMC Meeting',
                    'date': datetime.now().date(),
                    'time': time(18, 0),
                    'impact': 'HIGH',
                    'currency': 'USD'
                }
            ]
            
            self.news_events = manual_events
            self.logger.info(f"Loaded {len(self.news_events)} manual news events")
            
        except Exception as e:
            self.logger.error(f"Error loading manual news: {e}")
            self.news_events = []
    
    def _is_event_blocking(self, event: Dict[str, Any], symbol: str, current_time: datetime) -> bool:
        """Check if a specific news event blocks trading for the symbol"""
        try:
            # Check impact level
            if self.high_impact_only and event.get('impact') != 'HIGH':
                return False
            
            # Check if event affects the symbol's currency
            event_currency = event.get('currency', '')
            if event_currency and event_currency not in symbol:
                return False
            
            # Check timing
            event_datetime = datetime.combine(event['date'], event['time'])
            time_diff = abs((current_time - event_datetime).total_seconds() / 60)
            
            return time_diff <= (self.block_minutes_before + self.block_minutes_after)
            
        except Exception as e:
            self.logger.error(f"Error checking event blocking: {e}")
            return False


class SessionFilter:
    """Handles trading session filtering"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Session Filter
        
        Args:
            config: Session filter configuration
        """
        self.config = config
        self.logger = logger
        
        # Session settings
        self.trading_sessions = config.get('trading_sessions', {})
        self.gmt_tz = pytz.timezone('GMT')
        
        self.logger.info("Session Filter initialized")
    
    def is_session_active(self, symbol: str, symbol_config: Dict[str, Any], current_time: Optional[datetime] = None) -> Tuple[bool, str]:
        """
        Check if trading session is active for symbol
        
        Args:
            symbol: Trading symbol
            symbol_config: Symbol configuration
            current_time: Current time (defaults to now)
            
        Returns:
            Tuple of (is_active, active_session)
        """
        try:
            if current_time is None:
                current_time = datetime.now(self.gmt_tz)
            else:
                current_time = current_time.replace(tzinfo=self.gmt_tz)
            
            # Get symbol's trading hours
            trading_hours = symbol_config.get('trading_hours', {})
            
            # Check each session
            for session_name, is_enabled in trading_hours.items():
                if is_enabled and session_name in self.trading_sessions:
                    if self._is_session_time_active(session_name, current_time):
                        return True, session_name
            
            return False, "No active trading session"
            
        except Exception as e:
            self.logger.error(f"Error checking session filter: {e}")
            return False, "Session filter error"
    
    def _is_session_time_active(self, session_name: str, current_time: datetime) -> bool:
        """Check if specific session is currently active"""
        try:
            session_config = self.trading_sessions.get(session_name, {})
            if not session_config:
                return False
            
            start_time_str = session_config.get('start', '00:00')
            end_time_str = session_config.get('end', '23:59')
            
            # Parse times
            start_time = datetime.strptime(start_time_str, '%H:%M').time()
            end_time = datetime.strptime(end_time_str, '%H:%M').time()
            current_time_only = current_time.time()
            
            # Handle sessions that cross midnight
            if start_time < end_time:
                return start_time <= current_time_only <= end_time
            else:
                return current_time_only >= start_time or current_time_only <= end_time
            
        except Exception as e:
            self.logger.error(f"Error checking session time: {e}")
            return False
    
    def get_next_session_start(self, symbol: str, symbol_config: Dict[str, Any]) -> Optional[datetime]:
        """
        Get the start time of the next active trading session
        
        Args:
            symbol: Trading symbol
            symbol_config: Symbol configuration
            
        Returns:
            Next session start time or None
        """
        try:
            current_time = datetime.now(self.gmt_tz)
            trading_hours = symbol_config.get('trading_hours', {})
            
            # Get all enabled sessions
            enabled_sessions = [name for name, enabled in trading_hours.items() 
                              if enabled and name in self.trading_sessions]
            
            if not enabled_sessions:
                return None
            
            # Find next session start
            next_starts = []
            
            for session_name in enabled_sessions:
                session_config = self.trading_sessions.get(session_name, {})
                start_time_str = session_config.get('start', '00:00')
                start_time = datetime.strptime(start_time_str, '%H:%M').time()
                
                # Calculate next occurrence of this session
                next_session = datetime.combine(current_time.date(), start_time)
                next_session = self.gmt_tz.localize(next_session)
                
                # If session already started today, check tomorrow
                if next_session <= current_time:
                    next_session += timedelta(days=1)
                
                next_starts.append((next_session, session_name))
            
            # Return the earliest next session
            if next_starts:
                return min(next_starts, key=lambda x: x[0])[0]
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error getting next session start: {e}")
            return None
    
    def get_session_info(self, symbol: str, symbol_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get comprehensive session information for symbol
        
        Args:
            symbol: Trading symbol
            symbol_config: Symbol configuration
            
        Returns:
            Session information dictionary
        """
        try:
            current_time = datetime.now(self.gmt_tz)
            trading_hours = symbol_config.get('trading_hours', {})
            
            session_info = {
                'symbol': symbol,
                'current_time_gmt': current_time,
                'active_session': None,
                'enabled_sessions': [],
                'next_session_start': None,
                'session_details': {}
            }
            
            # Check each session
            for session_name, is_enabled in trading_hours.items():
                session_info['session_details'][session_name] = {
                    'enabled': is_enabled,
                    'active': False,
                    'start_time': None,
                    'end_time': None
                }
                
                if is_enabled and session_name in self.trading_sessions:
                    session_config = self.trading_sessions[session_name]
                    session_info['enabled_sessions'].append(session_name)
                    
                    start_time_str = session_config.get('start', '00:00')
                    end_time_str = session_config.get('end', '23:59')
                    
                    session_info['session_details'][session_name]['start_time'] = start_time_str
                    session_info['session_details'][session_name]['end_time'] = end_time_str
                    
                    if self._is_session_time_active(session_name, current_time):
                        session_info['active_session'] = session_name
                        session_info['session_details'][session_name]['active'] = True
            
            # Get next session start
            session_info['next_session_start'] = self.get_next_session_start(symbol, symbol_config)
            
            return session_info
            
        except Exception as e:
            self.logger.error(f"Error getting session info: {e}")
            return {'error': str(e)}


class FilterManager:
    """Manages all trading filters"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Filter Manager
        
        Args:
            config: Full configuration dictionary
        """
        self.config = config
        self.logger = logger
        
        # Initialize filters
        self.news_filter = NewsFilter(config.get('news_filter', {}))
        self.session_filter = SessionFilter(config.get('trading_sessions', {}))
        
        self.logger.info("Filter Manager initialized")
    
    def is_trading_allowed(self, symbol: str, symbol_config: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Check if trading is allowed considering all filters
        
        Args:
            symbol: Trading symbol
            symbol_config: Symbol configuration
            
        Returns:
            Tuple of (is_allowed, reason)
        """
        try:
            # Check news filter
            news_blocked, news_reason = self.news_filter.is_trading_blocked(symbol)
            if news_blocked:
                return False, f"News filter: {news_reason}"
            
            # Check session filter
            session_active, session_reason = self.session_filter.is_session_active(symbol, symbol_config)
            if not session_active:
                return False, f"Session filter: {session_reason}"
            
            return True, "All filters passed"
            
        except Exception as e:
            self.logger.error(f"Error checking trading filters: {e}")
            return False, f"Filter error: {e}"
    
    def get_filter_status(self, symbol: str, symbol_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get comprehensive filter status for symbol
        
        Args:
            symbol: Trading symbol
            symbol_config: Symbol configuration
            
        Returns:
            Filter status dictionary
        """
        try:
            # Get news filter status
            news_blocked, news_reason = self.news_filter.is_trading_blocked(symbol)
            
            # Get session filter status
            session_active, session_reason = self.session_filter.is_session_active(symbol, symbol_config)
            session_info = self.session_filter.get_session_info(symbol, symbol_config)
            
            # Overall status
            trading_allowed, overall_reason = self.is_trading_allowed(symbol, symbol_config)
            
            return {
                'symbol': symbol,
                'trading_allowed': trading_allowed,
                'reason': overall_reason,
                'news_filter': {
                    'blocked': news_blocked,
                    'reason': news_reason,
                    'enabled': self.news_filter.enabled
                },
                'session_filter': {
                    'active': session_active,
                    'reason': session_reason,
                    'info': session_info
                }
            }
            
        except Exception as e:
            self.logger.error(f"Error getting filter status: {e}")
            return {'error': str(e)}
