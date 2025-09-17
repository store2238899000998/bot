"""
Trade Journal System for MetaTrader 5 Trading Bot
Handles trade logging, CSV export, and performance tracking
"""

import csv
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import pandas as pd
from .logger import logger


class TradeJournal:
    """Handles trade logging and performance tracking"""
    
    def __init__(self, journal_dir: str = "logs/trades"):
        """
        Initialize Trade Journal
        
        Args:
            journal_dir: Directory to store trade logs
        """
        self.journal_dir = journal_dir
        self.logger = logger
        
        # Create journal directory if it doesn't exist
        os.makedirs(journal_dir, exist_ok=True)
        
        # File paths
        self.csv_file = os.path.join(journal_dir, "trades.csv")
        self.json_file = os.path.join(journal_dir, "trades.json")
        self.daily_file = os.path.join(journal_dir, "daily_performance.json")
        
        # Initialize CSV file with headers if it doesn't exist
        self._initialize_csv_file()
        
        self.logger.info(f"Trade Journal initialized: {journal_dir}")
    
    def _initialize_csv_file(self) -> None:
        """Initialize CSV file with headers if it doesn't exist"""
        try:
            if not os.path.exists(self.csv_file):
                headers = [
                    'timestamp', 'symbol', 'action', 'order_type', 'volume', 'price',
                    'sl', 'tp', 'profit', 'swap', 'comment', 'ticket', 'magic',
                    'entry_time', 'exit_time', 'duration_minutes', 'strategy',
                    'confidence', 'market_condition', 'session', 'news_blocked'
                ]
                
                with open(self.csv_file, 'w', newline='', encoding='utf-8') as file:
                    writer = csv.writer(file)
                    writer.writerow(headers)
                
                self.logger.info("Trade journal CSV file initialized")
                
        except Exception as e:
            self.logger.error(f"Error initializing CSV file: {e}")
    
    def log_trade_entry(self, trade_data: Dict[str, Any]) -> bool:
        """
        Log trade entry
        
        Args:
            trade_data: Trade entry data
            
        Returns:
            True if logged successfully
        """
        try:
            trade_record = {
                'timestamp': datetime.now().isoformat(),
                'symbol': trade_data.get('symbol', ''),
                'action': 'ENTRY',
                'order_type': trade_data.get('order_type', ''),
                'volume': trade_data.get('volume', 0),
                'price': trade_data.get('price', 0),
                'sl': trade_data.get('sl', 0),
                'tp': trade_data.get('tp', 0),
                'profit': 0,
                'swap': 0,
                'comment': trade_data.get('comment', ''),
                'ticket': trade_data.get('ticket', ''),
                'magic': trade_data.get('magic', ''),
                'entry_time': datetime.now().isoformat(),
                'exit_time': '',
                'duration_minutes': 0,
                'strategy': trade_data.get('strategy', ''),
                'confidence': trade_data.get('confidence', 0),
                'market_condition': trade_data.get('market_condition', ''),
                'session': trade_data.get('session', ''),
                'news_blocked': trade_data.get('news_blocked', False)
            }
            
            # Write to CSV
            self._write_to_csv(trade_record)
            
            # Write to JSON
            self._write_to_json(trade_record)
            
            self.logger.trade_entry(
                trade_record['symbol'],
                trade_record['order_type'],
                trade_record['price'],
                trade_record['volume'],
                trade_record['sl'],
                trade_record['tp']
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error logging trade entry: {e}")
            return False
    
    def log_trade_exit(self, trade_data: Dict[str, Any]) -> bool:
        """
        Log trade exit
        
        Args:
            trade_data: Trade exit data
            
        Returns:
            True if logged successfully
        """
        try:
            trade_record = {
                'timestamp': datetime.now().isoformat(),
                'symbol': trade_data.get('symbol', ''),
                'action': 'EXIT',
                'order_type': trade_data.get('order_type', ''),
                'volume': trade_data.get('volume', 0),
                'price': trade_data.get('price', 0),
                'sl': trade_data.get('sl', 0),
                'tp': trade_data.get('tp', 0),
                'profit': trade_data.get('profit', 0),
                'swap': trade_data.get('swap', 0),
                'comment': trade_data.get('comment', ''),
                'ticket': trade_data.get('ticket', ''),
                'magic': trade_data.get('magic', ''),
                'entry_time': trade_data.get('entry_time', ''),
                'exit_time': datetime.now().isoformat(),
                'duration_minutes': self._calculate_duration(
                    trade_data.get('entry_time', ''),
                    datetime.now().isoformat()
                ),
                'strategy': trade_data.get('strategy', ''),
                'confidence': trade_data.get('confidence', 0),
                'market_condition': trade_data.get('market_condition', ''),
                'session': trade_data.get('session', ''),
                'news_blocked': trade_data.get('news_blocked', False)
            }
            
            # Write to CSV
            self._write_to_csv(trade_record)
            
            # Write to JSON
            self._write_to_json(trade_record)
            
            # Update daily performance
            self._update_daily_performance(trade_record)
            
            self.logger.trade_exit(
                trade_record['symbol'],
                trade_record['order_type'],
                trade_record['price'],
                trade_record['volume'],
                trade_record['profit']
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error logging trade exit: {e}")
            return False
    
    def _write_to_csv(self, trade_record: Dict[str, Any]) -> None:
        """Write trade record to CSV file"""
        try:
            with open(self.csv_file, 'a', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow([
                    trade_record['timestamp'],
                    trade_record['symbol'],
                    trade_record['action'],
                    trade_record['order_type'],
                    trade_record['volume'],
                    trade_record['price'],
                    trade_record['sl'],
                    trade_record['tp'],
                    trade_record['profit'],
                    trade_record['swap'],
                    trade_record['comment'],
                    trade_record['ticket'],
                    trade_record['magic'],
                    trade_record['entry_time'],
                    trade_record['exit_time'],
                    trade_record['duration_minutes'],
                    trade_record['strategy'],
                    trade_record['confidence'],
                    trade_record['market_condition'],
                    trade_record['session'],
                    trade_record['news_blocked']
                ])
                
        except Exception as e:
            self.logger.error(f"Error writing to CSV: {e}")
    
    def _write_to_json(self, trade_record: Dict[str, Any]) -> None:
        """Write trade record to JSON file"""
        try:
            # Load existing trades
            trades = []
            if os.path.exists(self.json_file):
                with open(self.json_file, 'r', encoding='utf-8') as file:
                    trades = json.load(file)
            
            # Add new trade
            trades.append(trade_record)
            
            # Write back to file
            with open(self.json_file, 'w', encoding='utf-8') as file:
                json.dump(trades, file, indent=2, ensure_ascii=False)
                
        except Exception as e:
            self.logger.error(f"Error writing to JSON: {e}")
    
    def _calculate_duration(self, entry_time: str, exit_time: str) -> float:
        """Calculate trade duration in minutes"""
        try:
            if not entry_time or not exit_time:
                return 0
            
            entry = datetime.fromisoformat(entry_time.replace('Z', '+00:00'))
            exit = datetime.fromisoformat(exit_time.replace('Z', '+00:00'))
            
            duration = (exit - entry).total_seconds() / 60
            return round(duration, 2)
            
        except Exception as e:
            self.logger.error(f"Error calculating duration: {e}")
            return 0
    
    def _update_daily_performance(self, trade_record: Dict[str, Any]) -> None:
        """Update daily performance tracking"""
        try:
            today = datetime.now().date().isoformat()
            
            # Load existing daily performance
            daily_perf = {}
            if os.path.exists(self.daily_file):
                with open(self.daily_file, 'r', encoding='utf-8') as file:
                    daily_perf = json.load(file)
            
            # Initialize today's data if not exists
            if today not in daily_perf:
                daily_perf[today] = {
                    'date': today,
                    'total_trades': 0,
                    'winning_trades': 0,
                    'losing_trades': 0,
                    'total_profit': 0,
                    'total_swap': 0,
                    'symbols_traded': set(),
                    'strategies_used': set(),
                    'avg_confidence': 0,
                    'total_duration_minutes': 0
                }
            
            # Update statistics
            day_data = daily_perf[today]
            day_data['total_trades'] += 1
            day_data['total_profit'] += trade_record['profit']
            day_data['total_swap'] += trade_record['swap']
            day_data['total_duration_minutes'] += trade_record['duration_minutes']
            day_data['symbols_traded'].add(trade_record['symbol'])
            day_data['strategies_used'].add(trade_record['strategy'])
            
            if trade_record['profit'] > 0:
                day_data['winning_trades'] += 1
            elif trade_record['profit'] < 0:
                day_data['losing_trades'] += 1
            
            # Calculate average confidence
            if day_data['total_trades'] > 0:
                current_avg = day_data['avg_confidence']
                new_confidence = trade_record['confidence']
                day_data['avg_confidence'] = ((current_avg * (day_data['total_trades'] - 1)) + new_confidence) / day_data['total_trades']
            
            # Convert sets to lists for JSON serialization
            day_data['symbols_traded'] = list(day_data['symbols_traded'])
            day_data['strategies_used'] = list(day_data['strategies_used'])
            
            # Write back to file
            with open(self.daily_file, 'w', encoding='utf-8') as file:
                json.dump(daily_perf, file, indent=2, ensure_ascii=False)
                
        except Exception as e:
            self.logger.error(f"Error updating daily performance: {e}")
    
    def get_daily_performance(self, date: Optional[str] = None) -> Dict[str, Any]:
        """
        Get daily performance data
        
        Args:
            date: Date in YYYY-MM-DD format (defaults to today)
            
        Returns:
            Daily performance dictionary
        """
        try:
            if date is None:
                date = datetime.now().date().isoformat()
            
            if not os.path.exists(self.daily_file):
                return {}
            
            with open(self.daily_file, 'r', encoding='utf-8') as file:
                daily_perf = json.load(file)
            
            day_data = daily_perf.get(date, {})
            
            # Calculate additional metrics
            if day_data:
                total_trades = day_data.get('total_trades', 0)
                winning_trades = day_data.get('winning_trades', 0)
                
                day_data['win_rate'] = (winning_trades / total_trades * 100) if total_trades > 0 else 0
                day_data['avg_profit_per_trade'] = day_data.get('total_profit', 0) / total_trades if total_trades > 0 else 0
                day_data['avg_duration_minutes'] = day_data.get('total_duration_minutes', 0) / total_trades if total_trades > 0 else 0
            
            return day_data
            
        except Exception as e:
            self.logger.error(f"Error getting daily performance: {e}")
            return {}
    
    def get_trade_history(self, symbol: Optional[str] = None, days: int = 30) -> List[Dict[str, Any]]:
        """
        Get trade history
        
        Args:
            symbol: Filter by symbol (optional)
            days: Number of days to look back
            
        Returns:
            List of trade records
        """
        try:
            if not os.path.exists(self.json_file):
                return []
            
            with open(self.json_file, 'r', encoding='utf-8') as file:
                trades = json.load(file)
            
            # Filter by date
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            recent_trades = [trade for trade in trades if trade.get('timestamp', '') >= cutoff_date]
            
            # Filter by symbol if specified
            if symbol:
                recent_trades = [trade for trade in recent_trades if trade.get('symbol') == symbol]
            
            return recent_trades
            
        except Exception as e:
            self.logger.error(f"Error getting trade history: {e}")
            return []
    
    def export_to_csv(self, output_file: Optional[str] = None) -> bool:
        """
        Export trade data to CSV file
        
        Args:
            output_file: Output file path (defaults to timestamped file)
            
        Returns:
            True if export successful
        """
        try:
            if output_file is None:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                output_file = os.path.join(self.journal_dir, f"trades_export_{timestamp}.csv")
            
            # Read JSON data
            if not os.path.exists(self.json_file):
                self.logger.warning("No trade data to export")
                return False
            
            with open(self.json_file, 'r', encoding='utf-8') as file:
                trades = json.load(file)
            
            if not trades:
                self.logger.warning("No trade data to export")
                return False
            
            # Convert to DataFrame and export
            df = pd.DataFrame(trades)
            df.to_csv(output_file, index=False, encoding='utf-8')
            
            self.logger.info(f"Trade data exported to: {output_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error exporting to CSV: {e}")
            return False
    
    def get_performance_summary(self, days: int = 30) -> Dict[str, Any]:
        """
        Get performance summary for specified period
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Performance summary dictionary
        """
        try:
            trades = self.get_trade_history(days=days)
            
            if not trades:
                return {
                    'total_trades': 0,
                    'winning_trades': 0,
                    'losing_trades': 0,
                    'win_rate': 0,
                    'total_profit': 0,
                    'avg_profit_per_trade': 0,
                    'best_trade': 0,
                    'worst_trade': 0,
                    'total_duration_minutes': 0,
                    'symbols_traded': [],
                    'strategies_used': []
                }
            
            # Calculate statistics
            total_trades = len(trades)
            winning_trades = len([t for t in trades if t.get('profit', 0) > 0])
            losing_trades = len([t for t in trades if t.get('profit', 0) < 0])
            
            profits = [t.get('profit', 0) for t in trades]
            total_profit = sum(profits)
            
            symbols = set(t.get('symbol', '') for t in trades)
            strategies = set(t.get('strategy', '') for t in trades)
            
            durations = [t.get('duration_minutes', 0) for t in trades]
            total_duration = sum(durations)
            
            return {
                'total_trades': total_trades,
                'winning_trades': winning_trades,
                'losing_trades': losing_trades,
                'win_rate': (winning_trades / total_trades * 100) if total_trades > 0 else 0,
                'total_profit': total_profit,
                'avg_profit_per_trade': total_profit / total_trades if total_trades > 0 else 0,
                'best_trade': max(profits) if profits else 0,
                'worst_trade': min(profits) if profits else 0,
                'total_duration_minutes': total_duration,
                'avg_duration_minutes': total_duration / total_trades if total_trades > 0 else 0,
                'symbols_traded': list(symbols),
                'strategies_used': list(strategies),
                'period_days': days
            }
            
        except Exception as e:
            self.logger.error(f"Error getting performance summary: {e}")
            return {}
