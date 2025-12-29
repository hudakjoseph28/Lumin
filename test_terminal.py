#!/usr/bin/env python3
"""
Test script for terminal color updates.

Run this to diagnose why terminal colors might not be updating:
    python3 test_terminal.py

Or use the module test function:
    python3 -m dynamic_theme.terminal
"""

import sys
import subprocess

def run_cmd(cmd):
    """Run command and return output."""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except Exception as e:
        return f"ERROR: {e}"

print("=" * 70)
print("Terminal Color Update Diagnostic Test")
print("=" * 70)

# Test 1: Check if GNOME Terminal is installed
print("\n[1] Checking for GNOME Terminal...")
gnome_term = run_cmd(["which", "gnome-terminal"])
if gnome_term:
    print(f"  ✓ Found: {gnome_term}")
else:
    print("  ✗ GNOME Terminal not found in PATH")
    sys.exit(1)

# Test 2: Get profile UUID
print("\n[2] Getting default profile UUID...")
profile_uuid = run_cmd(["gsettings", "get", "org.gnome.Terminal.ProfilesList", "default"])
if profile_uuid:
    profile_uuid = profile_uuid.strip().strip("'\"")
    print(f"  ✓ Profile UUID: {profile_uuid}")
else:
    print("  ✗ Could not get profile UUID")
    sys.exit(1)

# Test 3: Test dconf path
print("\n[3] Testing dconf path access...")
profile_path = f"/org/gnome/terminal/legacy/profiles:/:{profile_uuid}/"
dconf_list = run_cmd(["dconf", "list", profile_path])
if dconf_list and "background-color" in dconf_list:
    print(f"  ✓ dconf path accessible")
    print(f"  Available keys: {len(dconf_list.split())} keys found")
else:
    print(f"  ✗ Cannot access dconf path or missing keys")
    print(f"  Output: {dconf_list[:200] if dconf_list else 'None'}")

# Test 4: Read current colors
print("\n[4] Reading current terminal colors...")
bg_color = run_cmd(["dconf", "read", f"{profile_path}background-color"])
fg_color = run_cmd(["dconf", "read", f"{profile_path}foreground-color"])
print(f"  Current background: {bg_color}")
print(f"  Current foreground: {fg_color}")

# Test 5: Test color conversion
print("\n[5] Testing color conversion...")
test_color = "#02d8f0"
hex_color = test_color.lstrip('#')
r = int(hex_color[0:2], 16) * 257
g = int(hex_color[2:4], 16) * 257
b = int(hex_color[4:6], 16) * 257
dconf_rgb = f"'rgb({r},{g},{b})'"
print(f"  Input hex: {test_color}")
print(f"  Output dconf format: {dconf_rgb}")

# Test 6: Try writing a test color
print("\n[6] Testing dconf write (setting test background)...")
old_bg = bg_color
test_result = run_cmd(["dconf", "write", f"{profile_path}background-color", dconf_rgb])
if test_result == "" or "ERROR" not in test_result:
    print("  ✓ Write command executed (no errors)")
    
    # Read back
    import time
    time.sleep(0.3)
    new_bg = run_cmd(["dconf", "read", f"{profile_path}background-color"])
    print(f"  Read back: {new_bg}")
    
    if new_bg and dconf_rgb.strip("'\"") in new_bg:
        print("  ✓ Color was successfully written!")
        
        # Restore old color
        if old_bg and "ERROR" not in old_bg:
            print(f"  Restoring original background: {old_bg}")
            run_cmd(["dconf", "write", f"{profile_path}background-color", old_bg])
    else:
        print("  ✗ Color write did not take effect")
else:
    print(f"  ✗ Write command failed: {test_result}")

# Test 7: Check if terminal manager can update
print("\n[7] Testing TerminalManager class...")
try:
    from dynamic_theme.terminal import TerminalManager
    from dynamic_theme.config import Config
    
    config = Config()
    manager = TerminalManager(config)
    
    print(f"  ✓ TerminalManager initialized")
    print(f"  Detected terminals: {manager._detected_terminals}")
    
    if manager._detected_terminals.get("gnome_terminal"):
        test_colors = {
            "primary": "#02d8f0",
            "secondary": "#00c4e6",
            "background": "#004b83",
            "foreground": "#12e6f5"
        }
        print(f"\n  Applying test colors via manager...")
        manager._apply_gnome_terminal_colors(test_colors)
        print("  ✓ Manager applied colors (check terminal to verify)")
    else:
        print("  ✗ GNOME Terminal not detected by manager")
        
except Exception as e:
    print(f"  ✗ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
print("Diagnostic complete!")
print("\nNext steps:")
print("  1. Open a NEW terminal window to see if colors changed")
print("  2. If colors didn't change, check the errors above")
print("  3. Try running the engine again: ./run.sh")
print("=" * 70)

