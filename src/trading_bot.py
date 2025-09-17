"""
Main Trading Bot for MetaTrader 5
Orchestrates all components and manages trading operations
"""

import time
import schedule
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import MetaTrader5 as mt5
from .config_manager import ConfigManager
from .mt5_connection import MT5Connection
from .strategy_engine import StrategyManager
from .enhanced_strategy_engine import EnhancedStrategyEngine
from .risk_manager import RiskManager
from .filters import FilterManager
from .notifications import NotificationManager
from .trade_journal import TradeJournal
from .kill_switch import KillSwitch
from .dynamic_sizing import DynamicSizing
from .logger import logger


class TradingBot:
    """Main trading bot orchestrator"""
    
    def __init__(self, config_path: str = "config/trading_config.json"):
        """
        Initialize Trading Bot
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path
        self.logger = logger
        
        # Initialize components
        self.config_manager = ConfigManager(config_path)
        self.mt5 = None
        self.strategy_manager = None
        self.enhanced_strategy_manager = None
        self.risk_manager = None
        self.filter_manager = None
        self.notification_manager = None
        self.trade_journal = None
        self.kill_switch = None
        self.dynamic_sizing = None
        
        # Bot state
        self.running = False
        self.last_run_time = None
        self.session_stats = {
            'trades_taken': 0,
            'signals_generated': 0,
            'filters_blocked': 0,
            'risk_blocked': 0,
            'errors': 0
        }
        
        self.logger.info("Trading Bot initialized")
    
    def initialize(self, 
                   mt5_login: Optional[int] = None,
                   mt5_password: Optional[str] = None,
                   mt5_server: Optional[str] = None) -> bool:
        """
        Initialize all bot components
        
        Args:
            mt5_login: MT5 account login
            mt5_password: MT5 account password
            mt5_server: MT5 server name
            
        Returns:
            True if initialization successful
        """
        try:
            self.logger.info("Initializing Trading Bot components...")
            
            # Initialize MT5 connection
            self.mt5 = MT5Connection(mt5_login, mt5_password, mt5_server)
            if not self.mt5.connect():
                self.logger.error("Failed to connect to MT5")
                return False
            
            # Initialize other components
            self.strategy_manager = StrategyManager(self.config_manager.config)
            self.enhanced_strategy_manager = EnhancedStrategyEngine(self.config_manager.config, self.mt5)
            self.risk_manager = RiskManager(self.config_manager.config, self.mt5)
            self.filter_manager = FilterManager(self.config_manager.config)
            self.notification_manager = NotificationManager(self.config_manager.config)
            self.trade_journal = TradeJournal()
            self.kill_switch = KillSwitch(self.config_manager.config)
            self.dynamic_sizing = DynamicSizing(self.config_manager.config)
            
            # Test notifications
            self._test_notifications()
            
            # Initialize daily tracking
            self.risk_manager.initialize_daily_tracking()
            
            self.logger.info("Trading Bot initialization completed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error initializing Trading Bot: {e}")
            return False
    
    def _test_notifications(self) -> None:
        """Test notification systems"""
        try:
            self.logger.info("Testing notification systems...")
            results = self.notification_manager.test_notifications()
            
            for channel, success in results.items():
                if success:
                    self.logger.info(f"{channel.capitalize()} notifications: OK")
                else:
                    self.logger.warning(f"{channel.capitalize()} notifications: FAILED")
                    
        except Exception as e:
            self.logger.error(f"Error testing notifications: {e}")
    
    def run_trading_cycle(self) -> None:
        """Run one complete trading cycle"""
        try:
            cycle_start_time = datetime.now()
            self.logger.info("Starting trading cycle...")
            
            # Check kill switch conditions
            account_info = self.mt5.get_account_info()
            trading_stats = self.session_stats.copy()
            
            kill_switch_triggered, kill_reason, kill_details = self.kill_switch.check_kill_switch_conditions(
                account_info, {}, datetime.now()
            )
            
            if kill_switch_triggered:
                self.kill_switch.activate_kill_switch(kill_reason)
                self.logger.critical(f"Kill switch activated: {kill_reason}")
                self.notification_manager.send_risk_alert("KILL_SWITCH", kill_reason)
                return
            
            # Check if trading is allowed
            trading_allowed, trading_reason = self.kill_switch.is_trading_allowed()
            if not trading_allowed:
                self.logger.warning(f"Trading not allowed: {trading_reason}")
                return
            
            # Get enabled symbols
            symbols = self.config_manager.get_trading_symbols()
            if not symbols:
                self.logger.warning("No enabled symbols found")
                return
            
            # Process each symbol
            for symbol in symbols:
                try:
                    self._process_symbol(symbol)
                except Exception as e:
                    self.logger.error(f"Error processing symbol {symbol}: {e}")
                    self.session_stats['errors'] += 1
            
            # Update session stats
            cycle_duration = (datetime.now() - cycle_start_time).total_seconds()
            self.last_run_time = cycle_start_time
            
            self.logger.info(f"Trading cycle completed in {cycle_duration:.2f} seconds")
            self.logger.info(f"Session stats: {self.session_stats}")
            
        except Exception as e:
            self.logger.error(f"Error in trading cycle: {e}")
            self.session_stats['errors'] += 1
    
    def _process_symbol(self, symbol: str) -> None:
        """Process trading logic for a single symbol"""
        try:
            self.logger.debug(f"Processing symbol: {symbol}")
            
            # Get symbol configuration
            symbol_config = self.config_manager.get_symbol_config(symbol)
            if not symbol_config:
                self.logger.warning(f"No configuration found for symbol: {symbol}")
                return
            
            # Get market data
            timeframe = self._get_timeframe_constant()
            df = self.mt5.get_rates(symbol, timeframe, 100)
            if df is None or len(df) < 50:
                self.logger.warning(f"Insufficient data for {symbol}")
                return
            
            # Calculate technical indicators
            df = self.mt5.calculate_technical_indicators(df, symbol)
            
            # Get account info for analysis
            account_info = self.mt5.get_account_info()
            
            # Get trading stats for analysis
            trading_stats = self.session_stats.copy()
            
            # Generate enhanced trading signal
            enhanced_analysis = self.enhanced_strategy_manager.analyze_symbol_comprehensive(
                df, symbol, symbol_config, account_info, trading_stats
            )
            
            signal = {
                'signal': enhanced_analysis.get('signal', 'HOLD'),
                'confidence': enhanced_analysis.get('confidence', 0),
                'entry_price': enhanced_analysis.get('entry_price', 0),
                'stop_loss': enhanced_analysis.get('stop_loss', 0),
                'take_profit': enhanced_analysis.get('take_profit', []),
                'reason': enhanced_analysis.get('recommendation', 'No signal'),
                'overall_score': enhanced_analysis.get('overall_score', 0)
            }
            
            self.session_stats['signals_generated'] += 1
            
            self.logger.strategy_signal(
                symbol, 
                signal.get('strategy', 'Unknown'), 
                signal.get('signal', 'HOLD'),
                signal.get('reason', 'No reason provided')
            )
            
            # Check if filters passed (already checked in enhanced analysis)
            if not enhanced_analysis.get('filters_passed', False):
                self.logger.info(f"Enhanced filters blocked trade for {symbol}")
                self.session_stats['filters_blocked'] += 1
                return
            
            # Check risk management
            risk_allowed, risk_reason = self.risk_manager.check_risk_limits(symbol, signal)
            if not risk_allowed:
                self.logger.info(f"Risk management blocked trade for {symbol}: {risk_reason}")
                self.session_stats['risk_blocked'] += 1
                return
            
            # Execute trade if signal is actionable
            if signal.get('signal') in ['BUY', 'SELL']:
                self._execute_trade(symbol, signal, symbol_config)
            elif signal.get('signal') == 'BREAKOUT_SETUP':
                self._handle_breakout_setup(symbol, signal, symbol_config)
            
        except Exception as e:
            self.logger.error(f"Error processing symbol {symbol}: {e}")
            raise
    
    def _execute_trade(self, symbol: str, signal: Dict[str, Any], symbol_config: Dict[str, Any]) -> None:
        """Execute a trade based on signal"""
        try:
            self.logger.info(f"Executing trade for {symbol}: {signal['signal']}")
            
            # Calculate dynamic position size
            account_info = self.mt5.get_account_info()
            sizing_result = self.dynamic_sizing.calculate_position_size(
                df, symbol, signal['signal'], signal['entry_price'], 
                signal['stop_loss'], account_info, symbol_config
            )
            
            if sizing_result.get('final_recommendation') != 'TRADE':
                self.logger.warning(f"Position sizing failed for {symbol}: {sizing_result.get('final_recommendation')}")
                return
            
            # Prepare trade data
            trade_data = {
                'symbol': symbol,
                'order_type': signal['signal'],
                'volume': sizing_result.get('calculated_lot_size', symbol_config.get('lot_size', 0.1)),
                'sl': signal.get('stop_loss', 0),
                'tp': signal.get('take_profit', [0])[0] if signal.get('take_profit') else 0,
                'strategy': 'Enhanced',
                'confidence': signal.get('confidence', 0),
                'overall_score': signal.get('overall_score', 0),
                'session': self._get_current_session(),
                'news_blocked': False,
                'comment': f"Enhanced-Bot-{signal.get('confidence', 0):.0f}",
                'sizing_details': sizing_result
            }
            
            # Send order
            result = self.mt5.send_order(
                symbol=trade_data['symbol'],
                order_type=trade_data['order_type'],
                volume=trade_data['volume'],
                sl=trade_data['sl'],
                tp=trade_data['tp'],
                comment=trade_data['comment']
            )
            
            if result:
                trade_data['ticket'] = result.get('order', '')
                trade_data['price'] = result.get('price', 0)
                
                # Log trade entry
                self.trade_journal.log_trade_entry(trade_data)
                
                # Send notification
                trade_data['action'] = 'ENTRY'
                self.notification_manager.send_trade_alert(trade_data)
                
                # Update session stats
                self.session_stats['trades_taken'] += 1
                
                # Update risk tracking
                self.risk_manager.update_trade_tracking(symbol, {'profit': 0})
                
                # Record trade for kill switch tracking
                self.kill_switch.record_trade_result({
                    'symbol': symbol,
                    'profit': 0,
                    'timestamp': datetime.now().isoformat(),
                    'signal': signal['signal']
                })
                
                self.logger.info(f"Trade executed successfully for {symbol}")
            else:
                self.logger.error(f"Failed to execute trade for {symbol}")
                self.session_stats['errors'] += 1
            
        except Exception as e:
            self.logger.error(f"Error executing trade for {symbol}: {e}")
            self.session_stats['errors'] += 1
    
    def _handle_breakout_setup(self, symbol: str, signal: Dict[str, Any], symbol_config: Dict[str, Any]) -> None:
        """Handle breakout setup for XAUUSD"""
        try:
            self.logger.info(f"Handling breakout setup for {symbol}")
            
            consolidation_data = signal.get('consolidation_data', {})
            breakout_signals = signal.get('breakout_signals', [])
            
            if not breakout_signals:
                self.logger.info(f"No breakout signals for {symbol}")
                return
            
            # Place pending orders for breakout
            for breakout_signal in breakout_signals:
                order_type = breakout_signal['signal']
                level = breakout_signal['level']
                
                # Get SL/TP levels
                if order_type == 'BUY_STOP':
                    levels = signal.get('buy_stop_levels', {})
                else:
                    levels = signal.get('sell_stop_levels', {})
                
                sl = levels.get('sl', 0)
                tp = levels.get('tp', [0])[0] if levels.get('tp') else 0
                
                # Send pending order
                result = self.mt5.send_order(
                    symbol=symbol,
                    order_type=order_type,
                    volume=symbol_config.get('lot_size', 0.1),
                    price=level,
                    sl=sl,
                    tp=tp,
                    comment=f"Bot-Breakout-{order_type}"
                )
                
                if result:
                    self.logger.info(f"Breakout order placed for {symbol}: {order_type} @ {level}")
                else:
                    self.logger.error(f"Failed to place breakout order for {symbol}")
            
        except Exception as e:
            self.logger.error(f"Error handling breakout setup for {symbol}: {e}")
    
    def _get_timeframe_constant(self) -> int:
        """Get MT5 timeframe constant from config"""
        timeframe_str = self.config_manager.get('general.timeframe', 'H1')
        timeframe_map = {
            'M1': mt5.TIMEFRAME_M1,
            'M5': mt5.TIMEFRAME_M5,
            'M15': mt5.TIMEFRAME_M15,
            'M30': mt5.TIMEFRAME_M30,
            'H1': mt5.TIMEFRAME_H1,
            'H4': mt5.TIMEFRAME_H4,
            'D1': mt5.TIMEFRAME_D1
        }
        return timeframe_map.get(timeframe_str, mt5.TIMEFRAME_H1)
    
    def _get_current_session(self) -> str:
        """Get current trading session"""
        try:
            # This is a simplified implementation
            # In production, you'd use the session filter to determine active session
            current_hour = datetime.now().hour
            
            if 7 <= current_hour < 16:
                return 'London'
            elif 12 <= current_hour < 21:
                return 'New York'
            elif 23 <= current_hour or current_hour < 8:
                return 'Tokyo'
            else:
                return 'Sydney'
                
        except Exception as e:
            self.logger.error(f"Error getting current session: {e}")
            return 'Unknown'
    
    def start_scheduler(self) -> None:
        """Start the trading scheduler"""
        try:
            interval_minutes = self.config_manager.get('general.run_interval_minutes', 60)
            
            # Schedule trading cycle
            schedule.every(interval_minutes).minutes.do(self.run_trading_cycle)
            
            # Schedule daily report
            schedule.every().day.at("23:30").do(self.send_daily_report)
            
            # Schedule daily reset
            schedule.every().day.at("00:00").do(self.reset_daily_tracking)
            
            self.running = True
            self.logger.info(f"Scheduler started - running every {interval_minutes} minutes")
            
            # Run initial cycle
            self.run_trading_cycle()
            
            # Main scheduler loop
            while self.running:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
                
        except KeyboardInterrupt:
            self.logger.info("Scheduler stopped by user")
            self.stop()
        except Exception as e:
            self.logger.error(f"Error in scheduler: {e}")
            self.stop()
    
    def send_daily_report(self) -> None:
        """Send daily performance report"""
        try:
            self.logger.info("Generating daily report...")
            
            # Get daily performance
            daily_perf = self.trade_journal.get_daily_performance()
            
            # Get account info
            account_info = self.mt5.get_account_info()
            current_equity = account_info['equity'] if account_info else 0
            
            # Prepare report data
            report_data = {
                'daily_pnl': daily_perf.get('total_profit', 0),
                'total_trades': daily_perf.get('total_trades', 0),
                'win_rate': daily_perf.get('win_rate', 0),
                'current_equity': current_equity,
                'session_stats': self.session_stats
            }
            
            # Send notifications
            self.notification_manager.send_daily_report(report_data)
            
            # Log performance
            self.logger.performance_summary(
                report_data['daily_pnl'],
                report_data['total_trades'],
                report_data['win_rate']
            )
            
            # Reset session stats
            self.session_stats = {
                'trades_taken': 0,
                'signals_generated': 0,
                'filters_blocked': 0,
                'risk_blocked': 0,
                'errors': 0
            }
            
        except Exception as e:
            self.logger.error(f"Error sending daily report: {e}")
    
    def reset_daily_tracking(self) -> None:
        """Reset daily tracking"""
        try:
            self.risk_manager.reset_daily_tracking()
            self.logger.info("Daily tracking reset")
        except Exception as e:
            self.logger.error(f"Error resetting daily tracking: {e}")
    
    def stop(self) -> None:
        """Stop the trading bot"""
        try:
            self.running = False
            
            # Disconnect from MT5
            if self.mt5:
                self.mt5.disconnect()
            
            # Send shutdown notification
            self.notification_manager.send_risk_alert(
                "BOT_SHUTDOWN",
                "Trading bot has been stopped"
            )
            
            self.logger.info("Trading bot stopped")
            
        except Exception as e:
            self.logger.error(f"Error stopping bot: {e}")
    
    def get_bot_status(self) -> Dict[str, Any]:
        """Get comprehensive bot status"""
        try:
            account_info = self.mt5.get_account_info() if self.mt5 else None
            risk_status = self.risk_manager.get_risk_status() if self.risk_manager else {}
            
            return {
                'running': self.running,
                'last_run_time': self.last_run_time.isoformat() if self.last_run_time else None,
                'session_stats': self.session_stats,
                'account_info': account_info,
                'risk_status': risk_status,
                'enabled_symbols': self.config_manager.get_trading_symbols(),
                'available_strategies': self.strategy_manager.get_available_strategies() if self.strategy_manager else []
            }
            
        except Exception as e:
            self.logger.error(f"Error getting bot status: {e}")
            return {'error': str(e)}
