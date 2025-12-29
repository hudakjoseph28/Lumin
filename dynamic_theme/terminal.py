"""
Terminal color scheme management.

Supports multiple terminal emulators commonly used on Linux, including:
- GNOME Terminal (default on Cinnamon/Mint)
- Kitty terminal
- Tilix terminal

Detects which terminal is being used and applies colors accordingly.
"""

import logging
import json
import subprocess
from pathlib import Path
from typing import Dict, Optional

from .utils import ensure_directory, run_command

logger = logging.getLogger(__name__)


class TerminalManager:
    """
    Manage terminal color schemes for various terminal emulators.
    
    Detects the active terminal emulator and applies accent colors from
    wallpaper extraction. Supports GNOME Terminal (Cinnamon default),
    Kitty, and Tilix.
    """
    
    def __init__(self, config):
        """
        Initialize terminal manager.
        
        Args:
            config: Configuration object for checking enabled status
        """
        self.config = config
        self.kitty_config_dir = Path.home() / ".config" / "kitty"
        self.kitty_colors_file = self.kitty_config_dir / "dynamic-colors.conf"
        
        # Detect which terminals are available
        self._detected_terminals = self._detect_terminals()
    
    def _detect_terminals(self) -> Dict[str, bool]:
        """
        Detect which terminal emulators are installed on the system.
        
        Returns:
            Dictionary mapping terminal names to boolean availability
        """
        terminals = {
            "gnome_terminal": False,
            "kitty": False,
            "tilix": False
        }
        
        # Check if commands exist
        for term_name in terminals.keys():
            try:
                # Try to find the executable
                result = run_command(["which", term_name.replace("_", "-")])
                if result:
                    terminals[term_name] = True
            except Exception:
                pass
        
        # Also check for gnome-terminal specifically (common name)
        if not terminals["gnome_terminal"]:
            result = run_command(["which", "gnome-terminal"])
            if result:
                terminals["gnome_terminal"] = True
        
        logger.debug(f"Detected terminals: {terminals}")
        return terminals
    
    def apply_colors(self, colors: Dict[str, str]) -> None:
        """
        Apply colors to all supported and detected terminal emulators.
        
        Checks configuration to see if terminal theming is enabled,
        then applies colors to each detected terminal type.
        
        Args:
            colors: Dictionary with color values (primary, secondary, background, foreground)
        """
        if not self.config.is_enabled("terminal"):
            logger.debug("Terminal updates disabled in config")
            return
        
        # Apply to all detected terminals
        if self._detected_terminals.get("gnome_terminal"):
            self._apply_gnome_terminal_colors(colors)
        
        if self._detected_terminals.get("kitty"):
            self._apply_kitty_colors(colors)
        
        if self._detected_terminals.get("tilix"):
            self._apply_tilix_colors(colors)
    
    def _apply_kitty_colors(self, colors: Dict[str, str]) -> None:
        """
        Apply colors to Kitty terminal.
        
        Writes a color configuration file that Kitty can import.
        Sends signal to reload Kitty configuration.
        
        Args:
            colors: Dictionary with primary, background, foreground colors
        """
        try:
            ensure_directory(self.kitty_config_dir)
            
            primary = colors.get("primary", "#0078d4")
            bg = colors.get("background", "#1e1e1e")
            fg = colors.get("foreground", "#d4d4d4")
            
            # Generate Kitty color scheme
            kitty_colors = self._generate_kitty_colors(primary, bg, fg)
            
            # Write color configuration file
            with open(self.kitty_colors_file, 'w') as f:
                f.write(kitty_colors)
            
            logger.info(f"Applied Kitty colors: primary={primary}")
            
            # Send USR1 signal to reload Kitty configuration
            # This works even if no Kitty instances are running (signal is ignored)
            run_command(["killall", "-USR1", "kitty"], check=False)
            
        except Exception as e:
            logger.warning(f"Could not apply Kitty colors: {e}")
    
    def _generate_kitty_colors(self, accent: str, bg: str, fg: str) -> str:
        """
        Generate Kitty terminal color configuration string.
        
        Creates a complete color scheme for Kitty terminal with the provided
        accent, background, and foreground colors.
        
        Args:
            accent: Primary accent color as hex string (e.g., "#0078d4")
            bg: Background color as hex string
            fg: Foreground/text color as hex string
        
        Returns:
            Multi-line string containing Kitty color configuration
        """
        # Convert hex to RGB format for Kitty (r, g, b)
        def hex_to_rgb(hex_color: str) -> str:
            """Convert hex color to RGB string format for Kitty."""
            hex_color = hex_color.lstrip('#')
            r = int(hex_color[0:2], 16)
            g = int(hex_color[2:4], 16)
            b = int(hex_color[4:6], 16)
            return f"{r}, {g}, {b}"
        
        accent_rgb = hex_to_rgb(accent)
        bg_rgb = hex_to_rgb(bg)
        fg_rgb = hex_to_rgb(fg)
        
        # Generate complete Kitty color palette
        return f"""# Dynamic Terminal Colors for Kitty
# Auto-generated by dynamic-theme engine
# Import this file in your kitty.conf: include dynamic-colors.conf

foreground              {fg_rgb}
background              {bg_rgb}
selection_foreground    {bg_rgb}
selection_background    {accent_rgb}

# Cursor colors
cursor                  {accent_rgb}
cursor_text_color       {bg_rgb}

# URL underline color
url_color               {accent_rgb}

# Kitty border colors
active_border_color     {accent_rgb}
inactive_border_color   {bg_rgb}
bell_border_color       {accent_rgb}

# Tab bar colors
tab_bar_background      {bg_rgb}
active_tab_foreground   {accent_rgb}
active_tab_background   {bg_rgb}
inactive_tab_foreground {fg_rgb}
inactive_tab_background {bg_rgb}

# OS Window titlebar colors
wayland_titlebar_color  {bg_rgb}
macos_titlebar_color    {bg_rgb}

# ANSI color palette (16 colors)
# Black
color0                  #000000
color8                  #555555

# Red
color1                  #cd3131
color9                  #f14c4c

# Green
color2                  #0dbc79
color10                 #23d18b

# Yellow
color3                  #e5e510
color11                 #f5f543

# Blue (using accent color)
color4                  {accent}
color12                 {accent}

# Magenta
color5                  #bc05bc
color13                 #d670d6

# Cyan
color6                  #11a8cd
color14                 #29b8db

# White
color7                  #e5e5e5
color15                 #ffffff
"""
    
    def _apply_gnome_terminal_colors(self, colors: Dict[str, str]) -> None:
        """
        Apply colors to GNOME Terminal (default on Cinnamon/Linux Mint).
        
        GNOME Terminal stores colors in dconf using profile UUIDs.
        This function finds the active profile and updates its color scheme.
        
        Args:
            colors: Dictionary with primary, background, foreground colors
        """
        try:
            primary = colors.get("primary", "#0078d4")
            bg = colors.get("background", "#1e1e1e")
            fg = colors.get("foreground", "#d4d4d4")
            secondary = colors.get("secondary", primary)
            
            logger.debug(f"Attempting to apply GNOME Terminal colors: primary={primary}, bg={bg}, fg={fg}")
            
            # Get the default profile UUID
            # Cinnamon uses org.gnome.Terminal.ProfilesList.default
            profile_uuid = run_command([
                "gsettings", "get", "org.gnome.Terminal.ProfilesList", "default"
            ])
            
            if not profile_uuid:
                logger.warning("Could not determine GNOME Terminal profile UUID - gsettings returned empty")
                # Try alternative method - list all profiles and use first one
                profile_list = run_command([
                    "gsettings", "get", "org.gnome.Terminal.ProfilesList", "list"
                ])
                if profile_list:
                    # Extract first UUID from list
                    import re
                    uuids = re.findall(r"['\"]([^'\"]+)['\"]", profile_list)
                    if uuids:
                        profile_uuid = uuids[0]
                        logger.debug(f"Using first profile from list: {profile_uuid[:8]}...")
                    else:
                        logger.error("Could not parse profile list")
                        return
                else:
                    logger.error("No GNOME Terminal profiles found")
                    return
            
            # Clean up UUID (remove quotes and whitespace)
            profile_uuid = profile_uuid.strip().strip("'\"")
            logger.debug(f"Using GNOME Terminal profile UUID: {profile_uuid}")
            
            # Verify the profile path exists
            profile_path = f"/org/gnome/terminal/legacy/profiles:/:{profile_uuid}/"
            test_read = run_command(["dconf", "read", f"{profile_path}visible-name"], check=False)
            if not test_read:
                logger.warning(f"Profile path {profile_path} does not seem to exist in dconf")
            else:
                logger.debug(f"Verified profile exists: {test_read}")
            
            # Use dconf directly for all settings - more reliable
            success = self._update_gnome_terminal_via_dconf(profile_uuid, colors)
            
            if success:
                logger.info(f"Applied GNOME Terminal colors to profile: {profile_uuid[:8]}...")
                logger.info("NOTE: You may need to open a NEW terminal window to see changes")
            else:
                logger.warning(f"GNOME Terminal color update may have failed - check logs above")
            
        except Exception as e:
            logger.error(f"Could not apply GNOME Terminal colors: {e}", exc_info=True)
    
    def _generate_gnome_terminal_palette(self, primary: str, secondary: str) -> str:
        """
        Generate 16-color palette string for GNOME Terminal.
        
        Args:
            primary: Primary accent color (used for blue)
            secondary: Secondary accent color
        
        Returns:
            Palette string in GNOME Terminal format
        """
        def hex_to_gnome_rgb(hex_color: str) -> str:
            """Convert hex to GNOME Terminal RGB format."""
            hex_color = hex_color.lstrip('#')
            r = int(hex_color[0:2], 16) * 257  # Scale to 16-bit
            g = int(hex_color[2:4], 16) * 257
            b = int(hex_color[4:6], 16) * 257
            return f"rgb({r},{g},{b})"
        
        # Standard palette with accent colors for blue
        colors = [
            "#000000",  # Black
            "#cd3131",  # Red
            "#0dbc79",  # Green
            "#e5e510",  # Yellow
            primary,    # Blue (accent color)
            "#bc05bc",  # Magenta
            "#11a8cd",  # Cyan
            "#e5e5e5",  # White
            "#555555",  # Bright Black
            "#f14c4c",  # Bright Red
            "#23d18b",  # Bright Green
            "#f5f543",  # Bright Yellow
            secondary,  # Bright Blue (secondary accent)
            "#d670d6",  # Bright Magenta
            "#29b8db",  # Bright Cyan
            "#ffffff",  # Bright White
        ]
        
        # Format as GNOME Terminal palette array
        palette_colors = [hex_to_gnome_rgb(c) for c in colors]
        return f"[{', '.join(palette_colors)}]"
    
    def _update_gnome_terminal_via_dconf(self, profile_uuid: str, colors: Dict[str, str]) -> bool:
        """
        Update GNOME Terminal colors using dconf commands.
        
        More reliable method for updating GNOME Terminal colors,
        especially for complex values like palette arrays.
        
        Args:
            profile_uuid: UUID of the GNOME Terminal profile to update
            colors: Dictionary with color values (primary, secondary, background, foreground)
        
        Returns:
            True if update appears successful, False otherwise
        """
        try:
            primary = colors.get("primary", "#0078d4")
            bg = colors.get("background", "#1e1e1e")
            fg = colors.get("foreground", "#d4d4d4")
            secondary = colors.get("secondary", primary)
            
            # Build correct dconf path for GNOME Terminal profile
            # Format: /org/gnome/terminal/legacy/profiles:/:uuid/
            profile_path = f"/org/gnome/terminal/legacy/profiles:/:{profile_uuid}/"
            
            def hex_to_dconf_rgb(hex_color: str) -> str:
                """
                Convert hex color to dconf RGB format.
                
                GNOME Terminal uses 16-bit RGB values (0-65535).
                We convert from 8-bit (0-255) by multiplying by 257.
                """
                hex_color = hex_color.lstrip('#')
                r = int(hex_color[0:2], 16) * 257  # Convert to 16-bit
                g = int(hex_color[2:4], 16) * 257
                b = int(hex_color[4:6], 16) * 257
                # Return as string with quotes for dconf
                return f"'rgb({r},{g},{b})'"
            
            logger.debug(f"Updating GNOME Terminal colors via dconf at path: {profile_path}")
            
            # Test dconf access first
            test_result = run_command(["dconf", "list", profile_path], check=False)
            if not test_result or "background-color" not in test_result:
                logger.warning(f"Cannot access dconf path: {profile_path}")
                logger.debug(f"dconf list result: {test_result}")
            
            # Update background color
            bg_rgb = hex_to_dconf_rgb(bg)
            logger.debug(f"Setting background-color to: {bg_rgb}")
            result = run_command([
                "dconf", "write", f"{profile_path}background-color", bg_rgb
            ], check=False)
            if result is None:
                logger.debug("Background color write command executed (no output expected)")
            
            # Verify background was set
            verify_bg = run_command(["dconf", "read", f"{profile_path}background-color"], check=False)
            logger.debug(f"Verified background-color (read back): {verify_bg}")
            
            # Update foreground/text color
            fg_rgb = hex_to_dconf_rgb(fg)
            logger.debug(f"Setting foreground-color to: {fg_rgb}")
            run_command([
                "dconf", "write", f"{profile_path}foreground-color", fg_rgb
            ], check=False)
            
            # Generate and update 16-color palette
            palette = self._generate_gnome_terminal_palette(primary, secondary)
            logger.debug(f"Setting palette (first 100 chars): {palette[:100]}...")
            run_command([
                "dconf", "write", f"{profile_path}palette", palette
            ], check=False)
            
            # Enable and set cursor colors
            run_command([
                "dconf", "write", f"{profile_path}cursor-colors-set", "true"
            ], check=False)
            run_command([
                "dconf", "write", f"{profile_path}cursor-foreground-color", hex_to_dconf_rgb(bg)
            ], check=False)
            run_command([
                "dconf", "write", f"{profile_path}cursor-background-color", hex_to_dconf_rgb(primary)
            ], check=False)
            
            # Enable and set highlight/selection colors
            run_command([
                "dconf", "write", f"{profile_path}highlight-colors-set", "true"
            ], check=False)
            run_command([
                "dconf", "write", f"{profile_path}highlight-foreground-color", hex_to_dconf_rgb(bg)
            ], check=False)
            run_command([
                "dconf", "write", f"{profile_path}highlight-background-color", hex_to_dconf_rgb(primary)
            ], check=False)
            
            # Final verification - read back one value to confirm it worked
            final_check = run_command(["dconf", "read", f"{profile_path}background-color"], check=False)
            if final_check and bg_rgb.strip("'\"") in final_check:
                logger.debug(f"Successfully verified terminal color update: {final_check}")
                return True
            else:
                logger.warning(f"Color update verification failed. Expected {bg_rgb}, got {final_check}")
                return False
            
        except Exception as e:
            logger.error(f"dconf update failed: {e}", exc_info=True)
            return False
    
    def _apply_tilix_colors(self, colors: Dict[str, str]) -> None:
        """
        Apply colors to Tilix terminal (alternative terminal for Cinnamon).
        
        Tilix uses dconf similar to GNOME Terminal but with different schema paths.
        
        Args:
            colors: Dictionary with color values
        """
        try:
            primary = colors.get("primary", "#0078d4")
            bg = colors.get("background", "#1e1e1e")
            fg = colors.get("foreground", "#d4d4d4")
            
            # Tilix uses dconf with profile UUIDs
            # Get default profile
            default_profile = run_command([
                "dconf", "read", "/com/gexperts/Tilix/profiles/default"
            ])
            
            if not default_profile:
                logger.debug("Could not determine Tilix default profile")
                return
            
            profile_uuid = default_profile.strip().strip("'\"")
            profile_path = f"/com/gexperts/Tilix/profiles/{profile_uuid}/"
            
            def hex_to_dconf_rgb(hex_color: str) -> str:
                """Convert hex to dconf RGB format."""
                hex_color = hex_color.lstrip('#')
                r = int(hex_color[0:2], 16) * 257
                g = int(hex_color[2:4], 16) * 257
                b = int(hex_color[4:6], 16) * 257
                return f"'rgb({r},{g},{b})'"
            
            # Update Tilix colors
            run_command([
                "dconf", "write", f"{profile_path}background-color", hex_to_dconf_rgb(bg)
            ], check=False)
            run_command([
                "dconf", "write", f"{profile_path}foreground-color", hex_to_dconf_rgb(fg)
            ], check=False)
            
            logger.info(f"Applied Tilix colors: primary={primary}")
            
        except Exception as e:
            logger.debug(f"Could not apply Tilix colors: {e}")


def test_terminal_colors():
    """
    Test function to verify terminal color updates are working.
    
    Can be run directly to test terminal color application:
    python3 -c "from dynamic_theme.terminal import test_terminal_colors; test_terminal_colors()"
    """
    import sys
    
    print("=" * 60)
    print("Testing Terminal Color Updates")
    print("=" * 60)
    
    from .config import Config
    from .color_extractor import ColorExtractor
    
    # Create test colors
    test_colors = {
        "primary": "#02d8f0",  # Bright cyan/blue
        "secondary": "#00c4e6",  # Teal
        "background": "#004b83",  # Dark blue
        "foreground": "#12e6f5"  # Light cyan
    }
    
    print(f"\nTest colors:")
    for key, value in test_colors.items():
        print(f"  {key}: {value}")
    
    # Initialize manager
    config = Config()
    manager = TerminalManager(config)
    
    print(f"\nDetected terminals: {manager._detected_terminals}")
    
    # Test GNOME Terminal specifically
    if manager._detected_terminals.get("gnome_terminal"):
        print("\nTesting GNOME Terminal color update...")
        
        # Get profile UUID
        from .utils import run_command
        profile_uuid = run_command([
            "gsettings", "get", "org.gnome.Terminal.ProfilesList", "default"
        ])
        
        if profile_uuid:
            profile_uuid = profile_uuid.strip().strip("'\"")
            print(f"  Profile UUID: {profile_uuid}")
            
            profile_path = f"/org/gnome/terminal/legacy/profiles:/:{profile_uuid}/"
            
            # Test dconf access
            print(f"\n  Testing dconf access to: {profile_path}")
            test_list = run_command(["dconf", "list", profile_path], check=False)
            if test_list:
                print(f"  ✓ dconf path accessible")
                print(f"  Available keys (first 5): {test_list.split()[:5]}")
            else:
                print(f"  ✗ Cannot access dconf path")
            
            # Read current background
            current_bg = run_command(["dconf", "read", f"{profile_path}background-color"], check=False)
            print(f"\n  Current background-color: {current_bg}")
            
            # Apply colors
            print(f"\n  Applying test colors...")
            manager._apply_gnome_terminal_colors(test_colors)
            
            # Read back new background
            import time
            time.sleep(0.5)  # Brief pause for dconf to update
            new_bg = run_command(["dconf", "read", f"{profile_path}background-color"], check=False)
            print(f"  New background-color: {new_bg}")
            
            if new_bg != current_bg:
                print(f"  ✓ Colors updated successfully!")
                print(f"  NOTE: Open a NEW terminal window to see the changes")
            else:
                print(f"  ✗ Colors did not change - update may have failed")
        else:
            print("  ✗ Could not get GNOME Terminal profile UUID")
    else:
        print("\nGNOME Terminal not detected - cannot test")
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    # Allow running this file directly for testing
    test_terminal_colors()
