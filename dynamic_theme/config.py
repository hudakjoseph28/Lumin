"""
Configuration management for the dynamic theme engine.

Handles loading, saving, and accessing user configuration settings.
Supports default values, user overrides, and nested configuration keys.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any

# Default configuration values used when config file doesn't exist or is invalid
DEFAULT_CONFIG = {
    "enabled_targets": {
        "gtk": True,        # Apply colors to GTK applications
        "terminal": True,   # Apply colors to terminal emulators
        "vscode": True,     # Apply colors to VS Code
        "dock": True        # Apply colors to dock/plank
    },
    "color_settings": {
        "saturation_multiplier": 1.0,     # Color saturation boost (1.0 = normal, >1.0 = more vivid)
        "brightness_multiplier": 1.0,     # Color brightness adjustment (1.0 = normal, >1.0 = brighter)
        "smooth_transitions": True,       # Enable smooth color transitions (future feature)
        "min_contrast_ratio": 4.5        # Minimum contrast ratio for accessibility (WCAG AA standard)
    },
    "fallback_colors": {
        "primary": "#0078d4",    # Fallback primary accent color (blue)
        "secondary": "#005a9e",  # Fallback secondary accent color (darker blue)
        "background": "#1e1e1e", # Fallback background color (dark gray)
        "foreground": "#d4d4d4"  # Fallback foreground/text color (light gray)
    },
    "watcher": {
        "poll_interval": 2.0,            # Seconds between wallpaper checks
        "watch_method": "auto"           # Detection method: "auto", "gsettings", "dconf", "cinnamon"
    },
    "logging": {
        "level": "INFO",                 # Logging level: "DEBUG", "INFO", "WARNING", "ERROR"
        "file": None                     # Log file path (None = stdout)
    }
}


class Config:
    """
    Manages configuration for the dynamic theme engine.
    
    Provides a unified interface for accessing configuration values with support
    for defaults, user overrides, nested keys, and automatic file persistence.
    
    Configuration files are stored in JSON format at:
    ~/.config/dynamic-theme/config.json
    
    The configuration is loaded on initialization and merged with defaults,
    ensuring all required keys exist even if the user config is incomplete.
    """
    
    def __init__(self, config_path: str = None):
        """
        Initialize configuration manager.
        
        Loads configuration from file (or creates default if not found),
        merging user values with defaults.
        
        Args:
            config_path: Optional path to configuration file.
                        If None, uses default location: ~/.config/dynamic-theme/config.json
                        Creates the directory structure if it doesn't exist.
        
        Example:
            >>> config = Config()  # Uses default location
            >>> config = Config("/path/to/custom/config.json")  # Custom location
        """
        if config_path is None:
            # Use standard XDG config directory
            config_dir = Path.home() / ".config" / "dynamic-theme"
            config_dir.mkdir(parents=True, exist_ok=True)  # Create directory if needed
            config_path = config_dir / "config.json"
        
        self.config_path = Path(config_path)  # Store as Path object for easier manipulation
        self._config = self._load_config()  # Load and merge config on init
    
    def _load_config(self) -> Dict[str, Any]:
        """
        Load configuration from file, merging with defaults.
        
        If config file exists, loads it and deep-merges with defaults.
        If file doesn't exist, creates it with default values.
        If file is invalid JSON, falls back to defaults and logs warning.
        
        Returns:
            Dictionary containing merged configuration (user values override defaults)
        
        Side effects:
            Creates config file with defaults if it doesn't exist.
        """
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    user_config = json.load(f)  # Parse JSON file
                # Deep merge: user config overrides defaults, but nested dicts are merged recursively
                config = self._deep_merge(DEFAULT_CONFIG.copy(), user_config)
                return config
            except (json.JSONDecodeError, IOError) as e:
                # Invalid JSON or read error - use defaults and warn user
                print(f"Warning: Could not load config file: {e}. Using defaults.")
                return DEFAULT_CONFIG.copy()
        else:
            # First run: create config file with defaults
            self._save_config(DEFAULT_CONFIG)
            return DEFAULT_CONFIG.copy()
    
    def _deep_merge(self, base: Dict, override: Dict) -> Dict:
        """
        Recursively merge two dictionaries, with override values taking precedence.
        
        Unlike a shallow merge, this handles nested dictionaries by recursively
        merging them rather than replacing them entirely.
        
        Args:
            base: Base dictionary (typically defaults)
            override: Dictionary with values to override base
        
        Returns:
            New dictionary with merged values
        
        Example:
            >>> base = {"a": 1, "b": {"c": 2, "d": 3}}
            >>> override = {"b": {"c": 4}}  # Only override nested key
            >>> _deep_merge(base, override)
            {"a": 1, "b": {"c": 4, "d": 3}}  # 'd' is preserved, 'c' is overridden
        """
        result = base.copy()  # Don't modify original
        for key, value in override.items():
            # If both base and override have dict values, merge recursively
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                # Otherwise, override replaces base value
                result[key] = value
        return result
    
    def _save_config(self, config: Dict[str, Any]) -> None:
        """
        Save configuration dictionary to JSON file.
        
        Writes the config to disk in pretty-printed JSON format (2-space indent).
        Creates parent directories if they don't exist.
        
        Args:
            config: Configuration dictionary to save
        
        Side effects:
            Creates/overwrites config file on disk.
            Creates parent directories if needed.
        
        Note:
            Errors are caught and logged but don't raise exceptions.
        """
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)  # Ensure directory exists
            with open(self.config_path, 'w') as f:
                json.dump(config, f, indent=2)  # Pretty print with 2-space indent
        except IOError as e:
            print(f"Warning: Could not save config file: {e}")
    
    def get(self, *keys, default=None):
        """
        Get nested configuration value using dot notation.
        
        Traverses nested dictionary structure using provided keys.
        Returns default value if any key in the path doesn't exist.
        
        Args:
            *keys: Variable number of keys to traverse (e.g., "enabled_targets", "gtk")
                   Each key accesses the next level of nesting.
            default: Value to return if path doesn't exist. Defaults to None.
        
        Returns:
            Configuration value at the specified path, or default if not found.
        
        Example:
            >>> config.get("enabled_targets", "gtk")
            True
            >>> config.get("color_settings", "saturation_multiplier")
            1.0
            >>> config.get("nonexistent", "key", default=False)
            False
        """
        value = self._config  # Start at root
        for key in keys:
            # Traverse nested structure, return default if any key is missing
            if isinstance(value, dict) and key in value:
                value = value[key]  # Move to next level
            else:
                return default  # Path broken, return default
        return value
    
    def is_enabled(self, target: str) -> bool:
        """
        Check if a specific theme target is enabled.
        
        Convenience method for checking enabled_targets configuration.
        
        Args:
            target: Target name to check. Valid values: "gtk", "terminal", "vscode", "dock"
        
        Returns:
            True if target is enabled, False otherwise (including if key doesn't exist)
        
        Example:
            >>> config.is_enabled("gtk")
            True
            >>> config.is_enabled("nonexistent")
            False
        """
        return self.get("enabled_targets", target, default=False)
    
    def save(self) -> None:
        """
        Save current configuration to file.
        
        Persists any in-memory changes to the config file on disk.
        Useful after programmatic updates to configuration.
        
        Returns:
            None
        
        Example:
            >>> config.update(["color_settings", "saturation_multiplier"], 1.5)
            >>> config.save()  # Persist to disk
        """
        self._save_config(self._config)
    
    def update(self, key_path: list, value: Any) -> None:
        """
        Update a nested configuration value by key path.
        
        Creates intermediate dictionary levels if they don't exist.
        Automatically saves changes to disk after update.
        
        Args:
            key_path: List of keys representing the path to the value (e.g., ["color_settings", "saturation_multiplier"])
            value: New value to set at the specified path
        
        Returns:
            None
        
        Side effects:
            Modifies internal config dictionary.
            Saves updated config to disk.
        
        Example:
            >>> config.update(["color_settings", "saturation_multiplier"], 1.5)
            # Sets color_settings.saturation_multiplier = 1.5 and saves to file
        """
        config = self._config  # Navigate to nested dictionary
        # Create path through nested structure
        for key in key_path[:-1]:  # All keys except the last
            if key not in config:
                config[key] = {}  # Create intermediate dict if missing
            config = config[key]  # Move to next level
        # Set the final value
        config[key_path[-1]] = value
        self.save()  # Persist changes to disk
