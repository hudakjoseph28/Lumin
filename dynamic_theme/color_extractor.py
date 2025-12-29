"""
Color extraction from wallpapers using pywal.
Extracts dominant colors and applies filters for visual quality.
"""

import logging
from pathlib import Path
from typing import Dict, Optional, Tuple
import colorsys

try:
    from PIL import Image
    import numpy as np
except ImportError:
    Image = None
    np = None

from .utils import rgb_to_hex, hex_to_rgb, adjust_color_saturation, adjust_color_brightness

logger = logging.getLogger(__name__)


class ColorExtractor:
    """Extract and process colors from wallpaper images."""
    
    def __init__(self, config):
        """
        Initialize color extractor.
        
        Args:
            config: Configuration object
        """
        self.config = config
        self.saturation_mult = config.get("color_settings", "saturation_multiplier", default=1.0)
        self.brightness_mult = config.get("color_settings", "brightness_multiplier", default=1.0)
        
        if Image is None or np is None:
            logger.warning("PIL/Pillow or numpy not installed. Color extraction may be limited.")
    
    def extract_colors(self, image_path: str) -> Dict[str, str]:
        """
        Extract dominant colors from an image.
        
        Args:
            image_path: Path to wallpaper image
        
        Returns:
            Dictionary with primary, secondary, background, and foreground colors
        """
        image_path = Path(image_path)
        if not image_path.exists():
            logger.error(f"Image not found: {image_path}")
            return self._get_fallback_colors()
        
        try:
            if Image is None:
                logger.error("PIL/Pillow not available. Using fallback colors.")
                return self._get_fallback_colors()
            
            # Load and resize image for faster processing
            img = Image.open(image_path)
            img = img.convert('RGB')
            # Resize to reasonable size for performance
            img.thumbnail((500, 500))
            
            # Extract dominant colors
            colors = self._extract_dominant_colors(img)
            
            # Filter and adjust colors
            colors = self._filter_colors(colors)
            colors = self._adjust_colors(colors)
            
            logger.info(f"Extracted colors from {image_path.name}: {colors}")
            return colors
            
        except Exception as e:
            logger.error(f"Error extracting colors from {image_path}: {e}")
            return self._get_fallback_colors()
    
    def _extract_dominant_colors(self, img, num_colors: int = 8) -> list:
        """
        Extract dominant colors using k-means-like clustering.
        
        Args:
            img: PIL Image object
            num_colors: Number of colors to extract
        
        Returns:
            List of (r, g, b) tuples
        """
        if np is None:
            # Fallback: simple average color
            pixels = list(img.getdata())
            if not pixels:
                return [(0, 0, 0)]
            r = sum(p[0] for p in pixels) // len(pixels)
            g = sum(p[1] for p in pixels) // len(pixels)
            b = sum(p[2] for p in pixels) // len(pixels)
            return [(r, g, b)]
        
        # Convert to numpy array
        arr = np.array(img)
        pixels = arr.reshape(-1, 3)
        
        # Simple k-means clustering
        centroids = pixels[np.random.choice(len(pixels), num_colors, replace=False)]
        
        for _ in range(10):  # Iterations
            distances = np.sqrt(((pixels - centroids[:, np.newaxis])**2).sum(axis=2))
            labels = distances.argmin(axis=0)
            
            new_centroids = np.array([
                pixels[labels == i].mean(axis=0) if np.any(labels == i) else centroids[i]
                for i in range(num_colors)
            ])
            
            if np.allclose(centroids, new_centroids):
                break
            centroids = new_centroids
        
        # Convert to integer RGB tuples
        colors = [tuple(map(int, c)) for c in centroids]
        return colors
    
    def _filter_colors(self, colors: list) -> Dict[str, Tuple[int, int, int]]:
        """
        Filter colors to select best primary, secondary, and background.
        
        Args:
            colors: List of (r, g, b) tuples
        
        Returns:
            Dictionary with selected colors
        """
        if not colors:
            return self._get_fallback_colors()
        
        # Convert to HSV for better selection
        hsv_colors = []
        for r, g, b in colors:
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            hsv_colors.append((h, s, v, (r, g, b)))
        
        # Filter out very dark colors (likely background)
        bright_colors = [(h, s, v, rgb) for h, s, v, rgb in hsv_colors if v > 0.2]
        
        # Sort by saturation and brightness for accent colors
        if bright_colors:
            bright_colors.sort(key=lambda x: x[1] * x[2], reverse=True)
            primary_rgb = bright_colors[0][3]
            secondary_rgb = bright_colors[1][3] if len(bright_colors) > 1 else bright_colors[0][3]
        else:
            primary_rgb = colors[0]
            secondary_rgb = colors[0]
        
        # Find background (darkest color or most neutral)
        dark_colors = sorted(hsv_colors, key=lambda x: (x[2], 1 - x[1]))  # Sort by brightness, then saturation
        bg_rgb = dark_colors[0][3]
        
        # Find foreground (lightest color)
        light_colors = sorted(hsv_colors, key=lambda x: -x[2])
        fg_rgb = light_colors[0][3]
        
        return {
            "primary": primary_rgb,
            "secondary": secondary_rgb,
            "background": bg_rgb,
            "foreground": fg_rgb
        }
    
    def _adjust_colors(self, colors: Dict[str, Tuple[int, int, int]]) -> Dict[str, str]:
        """
        Adjust colors based on configuration (saturation, brightness).
        
        Args:
            colors: Dictionary with RGB tuples
        
        Returns:
            Dictionary with hex color strings
        """
        result = {}
        for name, (r, g, b) in colors.items():
            hex_color = rgb_to_hex(r, g, b)
            
            # Adjust saturation for accent colors
            if name in ["primary", "secondary"]:
                hex_color = adjust_color_saturation(hex_color, self.saturation_mult)
            
            # Adjust brightness
            hex_color = adjust_color_brightness(hex_color, self.brightness_mult)
            
            result[name] = hex_color
        
        return result
    
    def _get_fallback_colors(self) -> Dict[str, str]:
        """Get fallback colors from configuration."""
        fallback = self.config.get("fallback_colors", default={})
        return {
            "primary": fallback.get("primary", "#0078d4"),
            "secondary": fallback.get("secondary", "#005a9e"),
            "background": fallback.get("background", "#1e1e1e"),
            "foreground": fallback.get("foreground", "#d4d4d4")
        }

