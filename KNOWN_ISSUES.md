# Known Issues

## Terminal Color Updates

**Issue**: Terminal colors (GNOME Terminal) may not appear immediately after wallpaper changes.

**Symptoms**:
- Colors are extracted correctly from wallpaper
- dconf writes complete successfully (check logs)
- Terminal background/text remains unchanged in existing windows

**Root Cause**:
GNOME Terminal caches color settings when windows are first opened and does not refresh them automatically when dconf values change.

**Workarounds**:
1. **Open a new terminal window** - New windows will use the updated colors
2. **Restart all terminal windows** - Close and reopen existing terminals
3. **Log out and back in** - Forces all applications to reload settings

**Verification**:
Run the diagnostic script to verify dconf writes are working:
```bash
python3 test_terminal.py
```

If the diagnostic shows colors are being written to dconf but not appearing, this confirms the caching issue.

**Status**: Known limitation - GNOME Terminal architecture limitation, not a bug in the theme engine.

**Affected Terminals**:
- GNOME Terminal (primary issue)
- Kitty terminal (should work correctly with color reload signal)
- Tilix (may have similar caching behavior)

**Future Improvements**:
- Investigate D-Bus signals to trigger terminal refresh
- Add terminal restart option
- Support for more terminal emulators with live reload

