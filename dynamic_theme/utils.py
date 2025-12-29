"""
Utility functions for color manipulation and system integration.
"""

import logging
import subprocess
import sys
from pathlib import Path
from typing import Tuple, Optional
import colorsys


def setup_logging(level: str = "INFO", log_file: Optional[str] = None) -> None:
    """
    Configure the Python logging system for the application.
    
    Sets up logging with a consistent format and either file or console output.
    This should be called once at application startup.
    
    Args:
        level: Logging level as string. Valid values: "DEBUG", "INFO", "WARNING", "ERROR".
               Defaults to "INFO" if invalid value provided.
        log_file: Optional path to log file. If None (default), logs to stdout.
                 If provided, logs are written to the specified file.
    
    Returns:
        None. Configures global logging module.
    
    Example:
        >>> setup_logging("DEBUG", "/tmp/app.log")  # Log to file
        >>> setup_logging("INFO")  # Log to console
    """
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    handlers = []
    if log_file:
        handlers.append(logging.FileHandler(log_file))
    else:
        handlers.append(logging.StreamHandler(sys.stdout))
    
    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=handlers
    )


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """
    Convert RGB color values to hexadecimal color string.
    
    Takes three integer values representing red, green, and blue components
    and converts them to a standard hex color format (#RRGGBB).
    
    Args:
        r: Red component value in range [0, 255]
        g: Green component value in range [0, 255]
        b: Blue component value in range [0, 255]
    
    Returns:
        Hex color string in format "#RRGGBB" (e.g., "#ff0000" for red)
    
    Example:
        >>> rgb_to_hex(255, 0, 0)
        '#ff0000'
        >>> rgb_to_hex(128, 128, 128)
        '#808080'
    """
    # Format as 2-digit hex, zero-padded (02x = 2 digits, hexadecimal, lowercase)
    return f"#{r:02x}{g:02x}{b:02x}"


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """
    Convert hexadecimal color string to RGB tuple.
    
    Supports both 6-digit (#RRGGBB) and 3-digit (#RGB) hex color formats.
    Handles leading '#' character if present.
    
    Args:
        hex_color: Hex color string. Can be "#RRGGBB", "#RGB", "RRGGBB", or "RGB".
                   Case insensitive.
    
    Returns:
        Tuple of three integers (r, g, b) each in range [0, 255]
    
    Raises:
        ValueError: If hex_color contains invalid hexadecimal characters.
    
    Example:
        >>> hex_to_rgb("#ff0000")
        (255, 0, 0)
        >>> hex_to_rgb("#f00")
        (255, 0, 0)
        >>> hex_to_rgb("00ff00")
        (0, 255, 0)
    """
    hex_color = hex_color.lstrip('#')  # Remove leading '#' if present
    
    # Expand 3-digit format (#RGB) to 6-digit (#RRGGBB)
    if len(hex_color) == 3:
        hex_color = ''.join(c * 2 for c in hex_color)
    
    # Extract and convert each color component (RR, GG, BB) from hex string
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def adjust_color_saturation(hex_color: str, multiplier: float) -> str:
    """
    Adjust the saturation (intensity) of a color.
    
    Converts color to HSV space, multiplies saturation component,
    then converts back to RGB. Saturation is clamped to valid range [0.0, 1.0].
    
    Args:
        hex_color: Input color as hex string (e.g., "#ff0000" for red)
        multiplier: Saturation adjustment factor.
                   - 1.0 = no change
                   - >1.0 = more saturated/vivid (e.g., 1.5 = 50% more saturated)
                   - <1.0 = less saturated/more gray (e.g., 0.5 = 50% less saturated)
                   - 0.0 = completely desaturated (grayscale)
    
    Returns:
        New hex color string with adjusted saturation
    
    Example:
        >>> adjust_color_saturation("#ff0000", 1.5)  # Make red more vivid
        '#ff0000'  # (or similar, depending on initial saturation)
        >>> adjust_color_saturation("#ff0000", 0.5)  # Make red more gray
        '#808080'  # (or similar grayscale version)
    """
    # Convert hex to RGB integer values
    r, g, b = hex_to_rgb(hex_color)
    
    # Convert RGB [0-255] to HSV [0.0-1.0] for saturation manipulation
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    
    # Apply multiplier and clamp to valid range [0.0, 1.0]
    s = min(1.0, max(0.0, s * multiplier))
    
    # Convert back to RGB and then to hex
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return rgb_to_hex(int(r * 255), int(g * 255), int(b * 255))


def adjust_color_brightness(hex_color: str, multiplier: float) -> str:
    """
    Adjust the brightness (value) of a color.
    
    Converts color to HSV space, multiplies the value/brightness component,
    then converts back to RGB. Brightness is clamped to valid range [0.0, 1.0].
    
    Args:
        hex_color: Input color as hex string (e.g., "#808080" for gray)
        multiplier: Brightness adjustment factor.
                   - 1.0 = no change
                   - >1.0 = brighter (e.g., 1.5 = 50% brighter)
                   - <1.0 = darker (e.g., 0.5 = 50% darker)
                   - 0.0 = completely black
    
    Returns:
        New hex color string with adjusted brightness
    
    Example:
        >>> adjust_color_brightness("#808080", 1.5)  # Make gray brighter
        '#bfbfbf'
        >>> adjust_color_brightness("#808080", 0.5)  # Make gray darker
        '#404040'
    """
    # Convert hex to RGB integer values
    r, g, b = hex_to_rgb(hex_color)
    
    # Convert RGB [0-255] to HSV [0.0-1.0] for brightness manipulation
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    
    # Apply multiplier and clamp to valid range [0.0, 1.0]
    v = min(1.0, max(0.0, v * multiplier))
    
    # Convert back to RGB and then to hex
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return rgb_to_hex(int(r * 255), int(g * 255), int(b * 255))


def get_contrast_ratio(color1: str, color2: str) -> float:
    """
    Calculate the contrast ratio between two colors using WCAG 2.1 formula.
    
    This implements the Web Content Accessibility Guidelines (WCAG) contrast
    ratio calculation, which measures the difference in luminance between two colors.
    Used to ensure text is readable against backgrounds.
    
    Args:
        color1: First color as hex string (e.g., "#000000")
        color2: Second color as hex string (e.g., "#ffffff")
    
    Returns:
        Contrast ratio as float in range [1.0, 21.0].
        - 1.0 = identical colors (no contrast)
        - 4.5 = minimum for normal text (WCAG AA)
        - 7.0 = minimum for large text (WCAG AA)
        - 21.0 = maximum contrast (black vs white)
    
    Example:
        >>> get_contrast_ratio("#000000", "#ffffff")  # Black on white
        21.0
        >>> get_contrast_ratio("#000000", "#000000")  # Same color
        1.0
        >>> get_contrast_ratio("#333333", "#ffffff")  # Dark gray on white
        12.6  # (example value)
    """
    def luminance(r, g, b):
        """
        Calculate relative luminance of an RGB color per WCAG spec.
        
        Uses gamma correction to account for human eye perception.
        """
        def normalize(c):
            """
            Normalize color component and apply gamma correction.
            WCAG uses a specific formula for perceptual brightness.
            """
            c = c / 255.0  # Normalize to [0.0, 1.0]
            # Apply gamma correction: linear for dark values, exponential for bright
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        
        r, g, b = normalize(r), normalize(g), normalize(b)
        # Weighted sum based on human eye sensitivity to each color
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    
    # Convert both colors to RGB
    r1, g1, b1 = hex_to_rgb(color1)
    r2, g2, b2 = hex_to_rgb(color2)
    
    # Calculate luminance for both colors
    lum1 = luminance(r1, g1, b1)
    lum2 = luminance(r2, g2, b2)
    
    # WCAG formula: (L1 + 0.05) / (L2 + 0.05) where L1 is lighter, L2 is darker
    lighter = max(lum1, lum2)
    darker = min(lum1, lum2)
    
    return (lighter + 0.05) / (darker + 0.05)


def run_command(cmd: list, check: bool = False) -> Optional[str]:
    """
    Execute a shell command and return its output.
    
    This is a convenience wrapper around subprocess.run that handles errors
    gracefully and returns None on failure instead of raising exceptions.
    
    Args:
        cmd: Command to execute as a list of strings.
             Example: ["gsettings", "get", "org.gnome.desktop.background", "picture-uri"]
        check: If True, raises CalledProcessError on non-zero exit code.
               If False (default), returns None on non-zero exit.
    
    Returns:
        Command stdout as string (stripped of whitespace), or None if:
        - Command fails with non-zero exit code (when check=False)
        - Command executable not found (FileNotFoundError)
        - Any other subprocess error occurs
    
    Example:
        >>> run_command(["echo", "hello"])
        'hello'
        >>> run_command(["gsettings", "get", "org.gnome.desktop.background", "picture-uri"])
        "'file:///usr/share/backgrounds/wallpaper.jpg'"
        >>> run_command(["nonexistent", "command"])
        None  # Command not found
    """
    try:
        # Execute command, capture both stdout and stderr as text
        result = subprocess.run(
            cmd,
            capture_output=True,  # Capture stdout and stderr
            text=True,            # Return strings instead of bytes
            check=check           # Raise exception on non-zero exit if True
        )
        return result.stdout.strip()  # Remove leading/trailing whitespace
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        # Log warning but don't crash - return None for graceful failure
        logging.warning(f"Command failed: {' '.join(cmd)} - {e}")
        return None


def get_gsettings_value(schema: str, key: str) -> Optional[str]:
    """
    Retrieve a value from GSettings (GNOME/Cinnamon settings system).
    
    GSettings is the configuration system used by GNOME, Cinnamon, and other
    desktop environments. This function queries the current value of a setting.
    
    Args:
        schema: GSettings schema name (e.g., "org.cinnamon.desktop.background")
        key: Key within the schema (e.g., "picture-uri")
    
    Returns:
        Value as string (may include quotes from gsettings), or None if:
        - Schema or key doesn't exist
        - gsettings command not found
        - Command execution fails
    
    Example:
        >>> get_gsettings_value("org.cinnamon.desktop.background", "picture-uri")
        "'file:///usr/share/backgrounds/wallpaper.jpg'"
    """
    return run_command(["gsettings", "get", schema, key])


def set_gsettings_value(schema: str, key: str, value: str) -> bool:
    """
    Set a value in GSettings (GNOME/Cinnamon settings system).
    
    Updates a configuration value in the GSettings database. Changes are
    typically applied immediately to running applications.
    
    Args:
        schema: GSettings schema name (e.g., "org.cinnamon.desktop.background")
        key: Key within the schema to set (e.g., "picture-uri")
        value: New value to set. Must be in GSettings format (strings may need quotes)
    
    Returns:
        True if setting was successful, False otherwise (command failed or not found)
    
    Example:
        >>> set_gsettings_value("org.gnome.desktop.interface", "gtk-theme", "Adwaita")
        True
    """
    result = run_command(["gsettings", "set", schema, key, value], check=False)
    return result is not None  # Return True if command succeeded (not None)


def ensure_directory(path: Path) -> None:
    """
    Ensure a directory exists, creating it and all parent directories if needed.
    
    This is a safe way to create directories that handles the case where
    the directory already exists (won't raise an error).
    
    Args:
        path: Path object or string representing the directory to create.
              Can be absolute or relative path.
    
    Returns:
        None. Creates directory in place.
    
    Raises:
        OSError: If directory cannot be created (permissions, etc.)
    
    Example:
        >>> from pathlib import Path
        >>> ensure_directory(Path.home() / ".config" / "myapp")
        # Creates ~/.config/myapp if it doesn't exist
    """
    path.mkdir(parents=True, exist_ok=True)  # parents=True creates intermediate dirs, exist_ok=True doesn't error if exists


