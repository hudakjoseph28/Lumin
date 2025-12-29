"""
Wallpaper change detection for Cinnamon, GNOME, and other desktop environments.
Supports multiple detection methods for reliability.
"""

import logging
import time
import subprocess
import urllib.parse
from pathlib import Path
from typing import Optional, Callable
import threading

from .utils import get_gsettings_value, run_command

logger = logging.getLogger(__name__)


class WallpaperWatcher:
    """Monitor wallpaper changes across different desktop environments."""
    
    def __init__(self, config, callback: Callable[[str], None]):
        """
        Initialize wallpaper watcher.
        
        Args:
            config: Configuration object
            callback: Function to call when wallpaper changes (receives image path)
        """
        self.config = config
        self.callback = callback
        self.poll_interval = config.get("watcher", "poll_interval", default=2.0)
        self.watch_method = config.get("watcher", "watch_method", default="auto")
        self._current_wallpaper = None
        self._running = False
        self._thread = None
        self._detector = self._get_detector()
    
    def _get_detector(self):
        """Get appropriate wallpaper detector based on environment."""
        if self.watch_method == "auto":
            # Try to detect desktop environment
            de = self._detect_desktop_environment()
            logger.info(f"Detected desktop environment: {de}")
            
            if de in ["cinnamon", "gnome"]:
                return self._get_wallpaper_gsettings
            elif de == "kde":
                return self._get_wallpaper_kde
            else:
                # Fallback to gsettings for most DEs
                return self._get_wallpaper_gsettings
        elif self.watch_method == "gsettings":
            return self._get_wallpaper_gsettings
        elif self.watch_method == "cinnamon":
            return self._get_wallpaper_cinnamon
        else:
            return self._get_wallpaper_gsettings
    
    def _detect_desktop_environment(self) -> str:
        """Detect the current desktop environment."""
        de = subprocess.getoutput("echo $XDG_CURRENT_DESKTOP").lower()
        if not de:
            de = subprocess.getoutput("echo $DESKTOP_SESSION").lower()
        
        if "cinnamon" in de:
            return "cinnamon"
        elif "gnome" in de:
            return "gnome"
        elif "kde" in de:
            return "kde"
        elif "xfce" in de:
            return "xfce"
        else:
            return "unknown"
    
    def _get_wallpaper_gsettings(self) -> Optional[str]:
        """Get wallpaper path using GSettings (GNOME/Cinnamon)."""
        # Try common schemas
        schemas = [
            ("org.cinnamon.desktop.background", "picture-uri"),
            ("org.gnome.desktop.background", "picture-uri"),
            ("org.gnome.desktop.background", "picture-uri-dark"),
        ]
        
        for schema, key in schemas:
            uri = get_gsettings_value(schema, key)
            if uri:
                # Remove file:// prefix and unquote
                if uri.startswith("'file://"):
                    uri = uri.strip("'")
                    uri = uri.replace("file://", "")
                    uri = urllib.parse.unquote(uri)
                elif uri.startswith("file://"):
                    uri = uri.replace("file://", "")
                    uri = urllib.parse.unquote(uri)
                
                path = Path(uri)
                if path.exists():
                    return str(path.absolute())
        
        return None
    
    def _get_wallpaper_cinnamon(self) -> Optional[str]:
        """Get wallpaper path specifically for Cinnamon."""
        return self._get_wallpaper_gsettings()  # Cinnamon uses gsettings
    
    def _get_wallpaper_kde(self) -> Optional[str]:
        """Get wallpaper path for KDE."""
        # KDE uses different methods, but we'll try a common approach
        result = run_command([
            "qdbus", "org.kde.plasmashell", "/PlasmaShell",
            "org.kde.PlasmaShell.evaluateScript",
            "string:var allDesktops = desktops();"
            "for (i=0;i<allDesktops.length;i++) {"
            "d = allDesktops[i];"
            "d.wallpaperPlugin = 'org.kde.image';"
            "d.currentConfigGroup = Array('Wallpaper', 'org.kde.image', 'General');"
            "print(d.readConfig('Image'))"
            "}"
        ])
        if result and Path(result).exists():
            return result
        return None
    
    def get_current_wallpaper(self) -> Optional[str]:
        """Get current wallpaper path."""
        return self._detector()
    
    def start(self):
        """Start watching for wallpaper changes."""
        if self._running:
            return
        
        self._running = True
        self._current_wallpaper = self.get_current_wallpaper()
        if self._current_wallpaper:
            logger.info(f"Initial wallpaper: {self._current_wallpaper}")
            # Trigger initial callback
            self.callback(self._current_wallpaper)
        
        self._thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._thread.start()
        logger.info("Wallpaper watcher started")
    
    def stop(self):
        """Stop watching for wallpaper changes."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=1.0)
        logger.info("Wallpaper watcher stopped")
    
    def _watch_loop(self):
        """Main watch loop that polls for wallpaper changes."""
        while self._running:
            try:
                new_wallpaper = self.get_current_wallpaper()
                
                if new_wallpaper and new_wallpaper != self._current_wallpaper:
                    logger.info(f"Wallpaper changed: {new_wallpaper}")
                    self._current_wallpaper = new_wallpaper
                    self.callback(new_wallpaper)
                
                time.sleep(self.poll_interval)
                
            except Exception as e:
                logger.error(f"Error in wallpaper watcher: {e}")
                time.sleep(self.poll_interval)

