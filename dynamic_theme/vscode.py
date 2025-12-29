"""
VS Code theme color management.
Updates VS Code settings.json with accent color overrides.
"""

import logging
import json
from pathlib import Path
from typing import Dict

from .utils import ensure_directory

logger = logging.getLogger(__name__)


class VSCodeManager:
    """Manage VS Code theme colors."""
    
    def __init__(self, config):
        """
        Initialize VS Code manager.
        
        Args:
            config: Configuration object
        """
        self.config = config
        # VS Code settings path
        code_config = Path.home() / ".config" / "Code" / "User" / "settings.json"
        vscode_config = Path.home() / ".vscode" / "settings.json"
        
        if code_config.exists():
            self.settings_file = code_config
        elif vscode_config.exists():
            self.settings_file = vscode_config
        else:
            # Default location
            self.settings_file = code_config
    
    def apply_colors(self, colors: Dict[str, str]):
        """
        Apply accent colors to VS Code.
        
        Args:
            colors: Dictionary with color values
        """
        if not self.config.is_enabled("vscode"):
            logger.debug("VS Code updates disabled in config")
            return
        
        try:
            primary = colors.get("primary", "#0078d4")
            secondary = colors.get("secondary", primary)
            
            # Read existing settings
            settings = self._load_settings()
            
            # Update color customizations
            if "workbench.colorCustomizations" not in settings:
                settings["workbench.colorCustomizations"] = {}
            
            customizations = settings["workbench.colorCustomizations"]
            
            # Apply accent colors to various VS Code UI elements - Very visible
            customizations.update({
                # Status bar - Most visible change
                "statusBar.background": primary,
                "statusBar.foreground": "#ffffff",
                "statusBar.noFolderBackground": primary,
                "statusBar.debuggingBackground": secondary,
                "statusBar.prominentBackground": secondary,
                "statusBar.prominentForeground": "#ffffff",
                "statusBar.prominentHoverBackground": secondary,
                
                # Title bar (if enabled) - Very visible
                "titleBar.activeBackground": primary,
                "titleBar.activeForeground": "#ffffff",
                "titleBar.inactiveBackground": primary,
                "titleBar.border": primary,
                
                # Activity bar - Very visible
                "activityBar.background": primary,
                "activityBar.foreground": "#ffffff",
                "activityBarBadge.background": secondary,
                "activityBarBadge.foreground": "#ffffff",
                "activityBar.activeBorder": "#ffffff",
                "activityBar.inactiveForeground": "#ffffff80",
                
                # Side bar - Visible
                "sideBarTitle.foreground": primary,
                "sideBar.border": f"{primary}40",
                "sideBarSectionHeader.background": f"{primary}20",
                "sideBarSectionHeader.foreground": primary,
                
                # Lists and trees - Very visible
                "list.activeSelectionBackground": primary,
                "list.activeSelectionForeground": "#ffffff",
                "list.inactiveSelectionBackground": f"{primary}CC",  # 80% opacity
                "list.hoverBackground": f"{primary}66",  # 40% opacity
                "list.focusBackground": primary,
                "list.focusForeground": "#ffffff",
                "list.highlightForeground": primary,
                
                # Inputs - Visible
                "inputOption.activeBorder": primary,
                "inputValidation.infoBorder": primary,
                "inputValidation.warningBorder": primary,
                "inputValidation.errorBorder": primary,
                "input.background": "#ffffff",
                "input.border": primary,
                "input.foreground": "#000000",
                "input.placeholderForeground": f"{primary}80",
                
                # Buttons - Very visible
                "button.background": primary,
                "button.foreground": "#ffffff",
                "button.hoverBackground": secondary,
                "button.secondaryBackground": secondary,
                "button.secondaryForeground": "#ffffff",
                
                # Progress bar - Very visible
                "progressBar.background": primary,
                
                # Breadcrumbs - Visible
                "breadcrumb.activeSelectionForeground": primary,
                "breadcrumb.focusForeground": primary,
                "breadcrumb.foreground": f"{primary}CC",
                "breadcrumbPicker.background": primary,
                
                # Editor - Visible
                "editor.selectionBackground": f"{primary}66",  # 40% opacity
                "editor.selectionHighlightBackground": f"{primary}40",  # 25% opacity
                "editorCursor.foreground": primary,
                "editor.findMatchBackground": f"{primary}66",
                "editor.findMatchHighlightBackground": f"{primary}40",
                "editor.lineHighlightBackground": f"{primary}20",
                "editorWidget.border": primary,
                
                # Scrollbar - Visible
                "scrollbarSlider.activeBackground": f"{primary}CC",  # 80% opacity
                "scrollbarSlider.hoverBackground": f"{primary}99",  # 60% opacity
                "scrollbar.shadow": primary,
                
                # Tabs - Very visible
                "tab.activeBorder": primary,
                "tab.activeBorderTop": primary,
                "tab.activeForeground": primary,
                "tab.hoverForeground": primary,
                "tab.inactiveForeground": f"{primary}80",
                "editorGroupHeader.tabsBackground": "#ffffff",
                "editorGroupHeader.tabsBorder": f"{primary}40",
                
                # Panel - Visible
                "panel.border": f"{primary}40",
                "panelTitle.activeForeground": primary,
                "panelTitle.inactiveForeground": f"{primary}80",
                
                # Notifications - Visible
                "notifications.foreground": primary,
                "notificationCenter.border": primary,
                "notificationLink.foreground": primary,
                
                # Dropdown - Visible
                "dropdown.background": "#ffffff",
                "dropdown.border": primary,
                "dropdown.foreground": "#000000",
                "dropdown.listBackground": "#ffffff",
            })
            
            settings["workbench.colorCustomizations"] = customizations
            
            # Save settings
            self._save_settings(settings)
            
            logger.info(f"Applied VS Code accent colors: primary={primary}")
            
        except Exception as e:
            logger.error(f"Failed to apply VS Code colors: {e}")
    
    def _load_settings(self) -> Dict:
        """Load VS Code settings.json."""
        ensure_directory(self.settings_file.parent)
        
        if self.settings_file.exists():
            try:
                with open(self.settings_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Could not read VS Code settings: {e}. Creating new file.")
                return {}
        else:
            return {}
    
    def _save_settings(self, settings: Dict):
        """Save VS Code settings.json."""
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(settings, f, indent=4)
        except IOError as e:
            logger.error(f"Could not save VS Code settings: {e}")

