"""
Main entry point for the dynamic theme engine.

Coordinates wallpaper watching, color extraction, and theme application.
Provides the main engine class that ties together all components and handles
the application lifecycle.
"""

import logging
import signal
import sys
import time
from pathlib import Path

from .config import Config
from .watcher import WallpaperWatcher
from .color_extractor import ColorExtractor
from .gtk import GTKThemeManager
from .terminal import TerminalManager
from .vscode import VSCodeManager
from .dock import DockManager
from .utils import setup_logging

logger = logging.getLogger(__name__)


class DynamicThemeEngine:
    """
    Main engine that coordinates all theme engine components.
    
    This is the central orchestrator that:
    - Initializes all theme managers (GTK, Terminal, VS Code, Dock)
    - Watches for wallpaper changes
    - Extracts colors from new wallpapers
    - Applies colors to all enabled theme targets
    - Handles graceful shutdown on signals
    
    The engine runs continuously, monitoring for wallpaper changes and
    automatically updating themes when changes are detected.
    """
    
    def __init__(self, config_path: str = None):
        """
        Initialize the dynamic theme engine.
        
        Sets up configuration, logging, all theme managers, and signal handlers.
        Does not start watching - call start() to begin monitoring.
        
        Args:
            config_path: Optional path to configuration file.
                        If None, uses default location (~/.config/dynamic-theme/config.json)
        
        Side effects:
            - Initializes logging system
            - Loads/creates configuration file
            - Sets up signal handlers for SIGINT and SIGTERM
        
        Example:
            >>> engine = DynamicThemeEngine()
            >>> engine.start()  # Begin watching for wallpaper changes
        """
        # Load configuration (creates default if doesn't exist)
        self.config = Config(config_path)
        
        # Setup logging based on config
        log_level = self.config.get("logging", "level", default="INFO")
        log_file = self.config.get("logging", "file", default=None)
        setup_logging(log_level, log_file)
        
        # Initialize all theme managers (they check config for enabled/disabled state)
        self.watcher = None  # Will be initialized in start()
        self.color_extractor = ColorExtractor(self.config)  # Extracts colors from images
        self.gtk_manager = GTKThemeManager(self.config)      # GTK theme manager
        self.terminal_manager = TerminalManager(self.config) # Terminal color manager
        self.vscode_manager = VSCodeManager(self.config)     # VS Code theme manager
        self.dock_manager = DockManager(self.config)         # Dock/Plank manager
        
        # State tracking
        self._running = False  # Whether engine is currently running
        self._last_colors = None  # Cache last applied colors to avoid redundant updates
        
        # Setup signal handlers for graceful shutdown
        # SIGINT = Ctrl+C, SIGTERM = termination signal
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """
        Handle shutdown signals (SIGINT, SIGTERM).
        
        Called by Python signal system when process receives termination signals.
        Ensures graceful shutdown by stopping watcher and cleaning up.
        
        Args:
            signum: Signal number (unused, but required by signal handler signature)
            frame: Current stack frame (unused, but required by signal handler signature)
        
        Side effects:
            - Stops the engine
            - Exits the process
        """
        logger.info(f"Received signal {signum}, shutting down...")
        self.stop()  # Clean shutdown
        sys.exit(0)  # Exit process
    
    def _on_wallpaper_change(self, wallpaper_path: str) -> None:
        """
        Handle wallpaper change event callback.
        
        Called by WallpaperWatcher when a wallpaper change is detected.
        Extracts colors from the new wallpaper and applies them to all
        enabled theme targets.
        
        Args:
            wallpaper_path: Full path to the new wallpaper image file
        
        Side effects:
            - Extracts colors from wallpaper
            - Updates all enabled theme targets (GTK, Terminal, VS Code, Dock)
            - Caches extracted colors to avoid redundant updates
        
        Note:
            Skips update if extracted colors are identical to last applied colors.
        """
        logger.info(f"Processing wallpaper change: {wallpaper_path}")
        
        # Extract dominant colors from the wallpaper image
        colors = self.color_extractor.extract_colors(wallpaper_path)
        
        # Optimization: Skip update if colors haven't changed (same wallpaper or similar colors)
        if colors == self._last_colors:
            logger.debug("Colors unchanged, skipping update")
            return
        
        # Update cache with new colors
        self._last_colors = colors
        
        # Apply colors to all enabled theme targets
        # Each manager checks config to see if it's enabled before applying
        logger.info("Applying colors to enabled targets...")
        self.gtk_manager.apply_colors(colors)
        self.terminal_manager.apply_colors(colors)
        self.vscode_manager.apply_colors(colors)
        self.dock_manager.apply_colors(colors)
        
        logger.info("Theme update complete")
    
    def start(self) -> None:
        """
        Start the theme engine and begin watching for wallpaper changes.
        
        Initializes the wallpaper watcher and begins monitoring. The watcher
        will call _on_wallpaper_change() whenever a wallpaper change is detected.
        
        Side effects:
            - Initializes and starts WallpaperWatcher
            - Begins polling for wallpaper changes
            - Processes current wallpaper immediately
        
        Raises:
            None. Errors are logged but don't raise exceptions.
        
        Note:
            Can be called multiple times safely (checks _running flag).
            Use stop() to halt watching.
        """
        if self._running:
            logger.warning("Engine already running")
            return
        
        logger.info("Starting dynamic theme engine...")
        logger.info(f"Configuration: {self.config.config_path}")
        
        # Initialize watcher with callback function
        # Watcher will call _on_wallpaper_change() when wallpaper changes
        self.watcher = WallpaperWatcher(self.config, self._on_wallpaper_change)
        self.watcher.start()  # Begin watching (spawns background thread)
        
        self._running = True  # Mark as running
        logger.info("Dynamic theme engine started successfully")
        logger.info("Watching for wallpaper changes...")
    
    def stop(self) -> None:
        """
        Stop the theme engine and halt wallpaper watching.
        
        Gracefully shuts down the wallpaper watcher and marks engine as stopped.
        Safe to call even if engine is not running.
        
        Side effects:
            - Stops wallpaper watcher (joins background thread)
            - Marks engine as not running
        
        Note:
            This does not exit the process - just stops monitoring.
            Process will continue until main loop exits.
        """
        if not self._running:
            return  # Already stopped
        
        logger.info("Stopping dynamic theme engine...")
        
        # Stop the watcher (joins background thread)
        if self.watcher:
            self.watcher.stop()
        
        self._running = False  # Mark as stopped
        logger.info("Dynamic theme engine stopped")
    
    def run(self) -> None:
        """
        Run the engine in blocking mode (main event loop).
        
        Starts the engine and enters a blocking loop until interrupted.
        This is the main entry point for running the engine as a foreground process.
        
        Side effects:
            - Calls start() to begin watching
            - Blocks until SIGINT (Ctrl+C) or SIGTERM received
            - Calls stop() on exit
        
        Example:
            >>> engine = DynamicThemeEngine()
            >>> engine.run()  # Blocks here until Ctrl+C
        """
        self.start()  # Begin watching
        
        try:
            # Main loop: keep process alive while watching
            # Actual work happens in watcher's background thread
            while self._running:
                time.sleep(1)  # Sleep to avoid busy-waiting
        except KeyboardInterrupt:
            # Handle Ctrl+C explicitly (though signal handler also catches SIGINT)
            logger.info("Interrupted by user")
        finally:
            # Ensure cleanup happens even if exception occurs
            self.stop()


def main() -> None:
    """
    Main entry point for command-line execution.
    
    Parses command-line arguments and runs the theme engine.
    Can be invoked directly or via python -m dynamic_theme.main
    
    Command-line arguments:
        -c, --config: Path to custom configuration file (optional)
        -d, --daemon: Run as daemon (currently same as foreground, logs note about systemd)
    
    Side effects:
        - Creates and runs DynamicThemeEngine instance
        - Blocks until engine is stopped (Ctrl+C or signal)
    
    Example:
        $ python -m dynamic_theme.main
        $ python -m dynamic_theme.main --config /path/to/config.json
        $ python -m dynamic_theme.main --daemon
    """
    import argparse
    
    # Setup command-line argument parser
    parser = argparse.ArgumentParser(
        description="Dynamic Linux Accent Color Engine - Automatic theming from wallpapers"
    )
    parser.add_argument(
        "-c", "--config",
        help="Path to configuration file (default: ~/.config/dynamic-theme/config.json)",
        default=None
    )
    parser.add_argument(
        "-d", "--daemon",
        action="store_true",
        help="Run as daemon mode (for systemd service, redirects stdio)"
    )
    
    args = parser.parse_args()
    
    # Create and run engine
    engine = DynamicThemeEngine(args.config)
    
    if args.daemon:
        # Note: True daemon mode would fork and redirect stdio
        # For systemd services, systemd handles this
        # For now, just log that daemon mode was requested
        logger.info("Running in daemon mode (use systemd for true daemon)")
    
    # Run engine (blocks until stopped)
    engine.run()


if __name__ == "__main__":
    # Allow running as script: python -m dynamic_theme.main
    main()
