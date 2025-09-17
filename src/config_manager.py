"""
Configuration Manager for MetaTrader 5 Trading Bot
Handles loading and managing configuration from JSON/YAML files
"""

import json
import yaml
import os
from typing import Dict, Any, Optional
import logging


class ConfigManager:
    """Manages configuration loading and validation for the trading bot"""
    
    def __init__(self, config_path: str = "config/trading_config.json"):
        """
        Initialize ConfigManager
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path
        self.config = {}
        self.logger = logging.getLogger(__name__)
        self.load_config()
    
    def load_config(self) -> None:
        """Load configuration from file"""
        try:
            if not os.path.exists(self.config_path):
                raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
            
            with open(self.config_path, 'r') as file:
                if self.config_path.endswith('.json'):
                    self.config = json.load(file)
                elif self.config_path.endswith('.yaml') or self.config_path.endswith('.yml'):
                    self.config = yaml.safe_load(file)
                else:
                    raise ValueError("Unsupported configuration file format")
            
            self.validate_config()
            self.logger.info("Configuration loaded successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to load configuration: {e}")
            raise
    
    def validate_config(self) -> None:
        """Validate configuration structure and required fields"""
        required_sections = ['general', 'symbols', 'strategies', 'risk_management']
        
        for section in required_sections:
            if section not in self.config:
                raise ValueError(f"Missing required configuration section: {section}")
        
        # Validate symbols configuration
        for symbol, settings in self.config['symbols'].items():
            required_symbol_fields = ['enabled', 'lot_size', 'strategy', 'trading_hours', 'risk_limits']
            for field in required_symbol_fields:
                if field not in settings:
                    raise ValueError(f"Missing required field '{field}' for symbol {symbol}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation
        
        Args:
            key: Configuration key (e.g., 'general.timeframe')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self.config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_symbol_config(self, symbol: str) -> Dict[str, Any]:
        """
        Get configuration for specific symbol
        
        Args:
            symbol: Trading symbol
            
        Returns:
            Symbol configuration dictionary
        """
        return self.config.get('symbols', {}).get(symbol, {})
    
    def get_strategy_config(self, strategy_name: str) -> Dict[str, Any]:
        """
        Get configuration for specific strategy
        
        Args:
            strategy_name: Strategy name
            
        Returns:
            Strategy configuration dictionary
        """
        return self.config.get('strategies', {}).get(strategy_name, {})
    
    def is_symbol_enabled(self, symbol: str) -> bool:
        """
        Check if symbol is enabled for trading
        
        Args:
            symbol: Trading symbol
            
        Returns:
            True if symbol is enabled
        """
        symbol_config = self.get_symbol_config(symbol)
        return symbol_config.get('enabled', False)
    
    def get_trading_symbols(self) -> list:
        """
        Get list of enabled trading symbols
        
        Returns:
            List of enabled symbols
        """
        return [symbol for symbol, config in self.config.get('symbols', {}).items() 
                if config.get('enabled', False)]
    
    def reload_config(self) -> None:
        """Reload configuration from file"""
        self.load_config()
        self.logger.info("Configuration reloaded")
