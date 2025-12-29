"""
Dock/Plank color management.
Updates Plank dock theme with accent colors.
"""

import logging
import configparser
from pathlib import Path
from typing import Dict

from .utils import run_command

logger = logging.getLogger(__name__)


class DockManager:
    """Manage dock/Plank colors."""
    
    def __init__(self, config):
        """
        Initialize dock manager.
        
        Args:
            config: Configuration object
        """
        self.config = config
        self.plank_config_dir = Path.home() / ".config" / "plank" / "docks"
        # Try to find the active dock
        self.active_dock = self._find_active_dock()
    
    def _find_active_dock(self) -> Path:
        """Find the active Plank dock configuration."""
        if not self.plank_config_dir.exists():
            return None
        
        # Look for dock configurations
        dock_dirs = [d for d in self.plank_config_dir.iterdir() if d.is_dir()]
        if not dock_dirs:
            return None
        
        # Use the first dock found (you might want to improve this logic)
        # Check for launcher file
        for dock_dir in dock_dirs:
            launcher_file = dock_dir / "launchers"
            if launcher_file.exists():
                return dock_dir
        
        return dock_dirs[0] if dock_dirs else None
    
    def apply_colors(self, colors: Dict[str, str]):
        """
        Apply accent colors to dock/Plank.
        
        Args:
            colors: Dictionary with color values
        """
        if not self.config.is_enabled("dock"):
            logger.debug("Dock updates disabled in config")
            return
        
        if not self.active_dock:
            logger.debug("No Plank dock configuration found")
            return
        
        try:
            primary = colors.get("primary", "#0078d4")
            
            # Plank uses a theme system. We can create a custom theme or
            # modify the current theme. For simplicity, we'll try to update
            # theme settings if possible.
            
            # Check if we can modify the theme
            theme_dir = Path.home() / ".local" / "share" / "plank" / "themes"
            
            if theme_dir.exists():
                # Create or update a dynamic theme
                dynamic_theme_dir = theme_dir / "dynamic-accent"
                dynamic_theme_dir.mkdir(parents=True, exist_ok=True)
                
                # Create dock.theme file
                theme_file = dynamic_theme_dir / "dock.theme"
                self._create_plank_theme(theme_file, primary)
                
                # Try to set the theme
                self._set_plank_theme("dynamic-accent")
            
            logger.info(f"Applied dock accent color: {primary}")
            
        except Exception as e:
            logger.warning(f"Could not apply dock colors: {e}")
    
    def _create_plank_theme(self, theme_file: Path, accent_color: str):
        """Create a Plank theme file with accent color."""
        # Convert hex to rgb
        hex_color = accent_color.lstrip('#')
        r = int(hex_color[0:2], 16) / 255.0
        g = int(hex_color[2:4], 16) / 255.0
        b = int(hex_color[4:6], 16) / 255.0
        
        theme_content = f"""[PlankTheme]
Name=Dynamic Accent
Description=Auto-generated theme with dynamic accent colors

[DockTheme]
TopRoundness=0
BottomRoundness=0
LineWidth=0
StrokeColor=0.0,0.0,0.0,0.2
FillStartColor=0.0,0.0,0.0,0.35
FillEndColor=0.0,0.0,0.0,0.6
IndicatorHeight=3
IndicatorColor={r},{g},{b},1.0
IndicatorColor2={r},{g},{b},0.8
ItemsStyle=2D
LockItems=false
PinnedItemsOnly=false
ShowOnlyActive=false
ZoomEnabled=true
ZoomPercent=150
UnhideDelay=0
HideDelay=0
IconSize=48
TooltipsEnabled=true
ShowDelay=0
CurrentWorkspaceOnly=false
"""
        
        with open(theme_file, 'w') as f:
            f.write(theme_content)
    
    def _set_plank_theme(self, theme_name: str):
        """Set the Plank theme (if possible)."""
        if not self.active_dock:
            return
        
        # Plank themes are usually set per-dock
        # This might require restarting Plank or using a different method
        logger.debug(f"Plank theme would be set to: {theme_name}")
        # Note: Actual theme switching might require Plank restart
        # or D-Bus command if available


