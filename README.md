# Dynamic Theme Engine for Linux

A system-wide theming engine that automatically extracts accent colors from your wallpaper and applies them across GTK applications, terminals, VS Code, and docks. Changes happen in real-time without requiring logout or reboot.

## What It Does

When your wallpaper changes, this engine:

1. **Detects** the wallpaper change (Cinnamon, GNOME, KDE support)
2. **Extracts** dominant accent colors from the image
3. **Applies** colors to:
   - GTK applications (buttons, selections, progress bars, checkboxes)
   - Terminal emulators (Kitty, GNOME Terminal)
   - VS Code (status bar, activity bar, selections, buttons)
   - Dock/Plank (indicator colors)

All updates happen automatically and immediately - no restart needed.

## Quick Start

```bash
# Clone or download this repository
git clone <repository-url>
cd Lumin

# That's it! Just run the script:
./run.sh
```

The `run.sh` script automatically:
- Creates a virtual environment if needed
- Installs dependencies (Pillow, numpy)
- Starts the theme engine
- Watches for wallpaper changes

Press `Ctrl+C` to stop.

## Requirements

- Python 3.8 or higher
- Linux desktop environment (Cinnamon, GNOME, or KDE)
- Internet connection (for initial dependency installation)

The script handles everything else automatically.

## How It Works

### Architecture

The engine consists of modular components:

- `watcher.py` - Monitors wallpaper changes via GSettings/dconf
- `color_extractor.py` - Analyzes images using k-means clustering to find dominant colors
- `gtk.py` - Applies colors to GTK theme via CSS overrides
- `terminal.py` - Updates terminal color schemes
- `vscode.py` - Modifies VS Code workbench colors
- `dock.py` - Updates dock/plank theme colors
- `main.py` - Coordinates all components
- `config.py` - Manages configuration settings

### Color Extraction

Uses k-means clustering on image pixels to identify dominant colors, then filters them to:
- Avoid muddy or desaturated colors
- Ensure good contrast for readability
- Select vibrant accent colors suitable for UI theming

### Theme Application

Each target is updated independently:
- **GTK**: Injects CSS into `~/.config/gtk-3.0/gtk.css` with accent color overrides
- **Terminal**: Updates GNOME Terminal via dconf (Kitty support also available)
  - **Known Issue**: Terminal colors may require opening a new terminal window to see changes
  - Colors are written to dconf correctly, but existing terminal windows may not refresh
  - Use `python3 test_terminal.py` to diagnose terminal color update issues
- **VS Code**: Modifies `settings.json` with `workbench.colorCustomizations`
- **Dock**: Creates custom Plank theme with accent-colored indicators

## Configuration

On first run, a configuration file is created at `~/.config/dynamic-theme/config.json`.

### Basic Configuration

```json
{
  "enabled_targets": {
    "gtk": true,
    "terminal": true,
    "vscode": true,
    "dock": true
  },
  "color_settings": {
    "saturation_multiplier": 1.0,
    "brightness_multiplier": 1.0
  },
  "watcher": {
    "poll_interval": 2.0,
    "watch_method": "auto"
  }
}
```

**enabled_targets**: Turn individual themes on/off  
**color_settings**: Adjust color extraction (1.0 = normal, >1.0 = more vivid/brighter)  
**watcher.poll_interval**: Seconds between wallpaper checks (default: 2.0)  
**watcher.watch_method**: Detection method - "auto" detects your desktop environment

Edit this file to customize behavior. Changes take effect on next wallpaper change.

## Running as a Background Service

To start automatically on login, create a systemd user service:

```bash
# Create service directory
mkdir -p ~/.config/systemd/user

# Create service file (adjust path to your project location)
cat > ~/.config/systemd/user/dynamic-theme.service << EOF
[Unit]
Description=Dynamic Theme Engine
After=graphical-session.target

[Service]
Type=simple
ExecStart=$HOME/Desktop/Lumin/.venv/bin/python -m dynamic_theme.main
Restart=on-failure
RestartSec=5
Environment="DISPLAY=:0"

[Install]
WantedBy=default.target
EOF

# Enable and start
systemctl --user enable dynamic-theme.service
systemctl --user start dynamic-theme.service

# Check status
systemctl --user status dynamic-theme.service
```

Replace `$HOME/Desktop/Lumin` with your actual project path.

## Troubleshooting

### Colors not appearing after wallpaper change

1. **Restart GTK applications** - Some apps cache CSS on startup
   - Close and reopen File Manager, Settings, etc.

2. **Reload VS Code** - Press `Ctrl+Shift+P`, type "Reload Window"

3. **Terminal colors not updating** - Known issue with GNOME Terminal
   - **Solution**: Open a NEW terminal window (existing windows may not refresh)
   - Colors are written correctly to dconf, but terminal windows cache their appearance
   - Run diagnostic: `python3 test_terminal.py` to verify dconf writes are working
   - Alternative: Restart all terminal windows or log out/in

4. **Check configuration** - Verify targets are enabled:
   ```bash
   cat ~/.config/dynamic-theme/config.json
   ```

5. **Check logs** - Run `./run.sh` in terminal to see what's happening

### Wallpaper not detected

Verify GSettings is accessible:
```bash
gsettings get org.cinnamon.desktop.background picture-uri
```

If this fails, your desktop environment might not be fully supported. Try setting `watch_method` in config to `"gsettings"` or `"cinnamon"`.

### Terminal colors diagnostic

If terminal colors aren't working, run the diagnostic script:
```bash
python3 test_terminal.py
```

This will test:
- GNOME Terminal detection
- dconf access and permissions
- Color write operations
- TerminalManager functionality

**Common terminal issues:**
- dconf writes succeed but colors don't appear → Open a new terminal window
- Permission errors → Check dconf permissions
- Profile UUID not found → Verify GNOME Terminal is installed and configured

### Script fails to run

Make sure the script is executable:
```bash
chmod +x run.sh
```

If dependencies fail to install, you may need:
```bash
sudo apt install python3-full python3-venv
```

### Virtual environment issues

The script creates `.venv/` automatically. If you have issues:

```bash
# Remove old venv and let script recreate it
rm -rf .venv
./run.sh
```

## Development

### Project Structure

```
dynamic_theme/
├── watcher.py         # Wallpaper change detection
├── color_extractor.py # Color extraction from images
├── gtk.py            # GTK theme management
├── terminal.py       # Terminal color schemes
├── vscode.py         # VS Code theme updates
├── dock.py           # Dock/Plank colors
├── utils.py          # Utility functions
├── config.py         # Configuration management
└── main.py           # Main engine coordinator
```

### Adding New Theme Targets

1. Create a new module (e.g., `firefox.py`)
2. Implement a manager class with `apply_colors(colors)` method
3. Register in `main.py` in the `DynamicThemeEngine.__init__` method
4. Add target to configuration schema in `config.py`

### Testing Color Extraction

```bash
source .venv/bin/activate
python3 -c "
from dynamic_theme.color_extractor import ColorExtractor
from dynamic_theme.config import Config
c = Config()
e = ColorExtractor(c)
colors = e.extract_colors('/path/to/wallpaper.jpg')
print('Extracted colors:', colors)
"
```

## Technical Details

### Supported Desktop Environments

- **Cinnamon**: Fully supported via GSettings
- **GNOME**: Fully supported via GSettings
- **KDE**: Partial support (may need manual configuration)
- **XFCE**: May work but not fully tested

### Dependencies

- **Pillow (PIL)**: Image processing for color extraction
- **numpy**: Color analysis and clustering algorithms
- **Python 3.8+**: Required runtime

All dependencies are automatically installed by `run.sh` into the virtual environment.

### How GTK Theming Works

GTK 3 applications load CSS from `~/.config/gtk-3.0/gtk.css`. The engine:

1. Creates `dynamic-accent.css` with accent color rules using `!important` flags
2. Imports it in `gtk.css` (auto-created if missing)
3. Uses CSS selectors to override theme colors for:
   - Buttons (hover, active, focus states)
   - Text selections
   - Checkboxes and radio buttons
   - Progress bars
   - Links and text entries
   - Scrollbars and other UI elements

Some applications may need restart to pick up CSS changes.

## Known Issues

See [KNOWN_ISSUES.md](KNOWN_ISSUES.md) for details on current limitations:

- **Terminal colors**: GNOME Terminal requires opening new windows to see color changes (caching limitation)
- Terminal diagnostic script available: `python3 test_terminal.py`

## License

This project is open source. Feel free to use, modify, and distribute.

## Credits

Inspired by macOS Dynamic Accent Colors and projects like pywal.

Built for Linux power users who want cohesive, automatic system theming.
