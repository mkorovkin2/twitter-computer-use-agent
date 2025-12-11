#!/bin/bash

echo "=========================================="
echo "Twitter Agent - Permission Setup"
echo "=========================================="
echo ""
echo "This agent needs two macOS permissions:"
echo ""
echo "1. 📸 Screen Recording"
echo "   - To take screenshots of Twitter feed"
echo ""
echo "2. 🖱️  Accessibility"
echo "   - To click and type (mouse/keyboard control)"
echo ""
echo "=========================================="
echo ""
echo "Setting up permissions..."
echo ""

# Open System Preferences to the right place
echo "Opening System Preferences..."
echo ""
echo "Please enable these permissions for your Terminal app:"
echo ""
echo "1. Go to: Security & Privacy → Privacy → Screen Recording"
echo "   ✓ Check the box next to Terminal (or your terminal app)"
echo ""
echo "2. Go to: Security & Privacy → Privacy → Accessibility"
echo "   ✓ Check the box next to Terminal (or your terminal app)"
echo ""
echo "You may need to restart Terminal after enabling permissions."
echo ""

# Try to open System Preferences
open "x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture"

echo ""
echo "Press Enter after you've enabled the permissions..."
read

echo ""
echo "✅ Testing permissions..."
echo ""

# Test screen recording
screencapture -x /tmp/test_screenshot.png 2>/dev/null
if [ $? -eq 0 ]; then
    echo "✅ Screen Recording: Working!"
    rm /tmp/test_screenshot.png 2>/dev/null
else
    echo "❌ Screen Recording: Not enabled"
fi

# Test accessibility
osascript -e 'tell application "System Events" to return "ok"' 2>/dev/null
if [ $? -eq 0 ]; then
    echo "✅ Accessibility: Working!"
else
    echo "❌ Accessibility: Not enabled"
    echo ""
    echo "If you just enabled it, try closing and reopening Terminal."
fi

echo ""
echo "=========================================="
echo "Setup complete!"
echo "=========================================="
echo ""
echo "Now you can run: python twitter_agent.py"
echo ""

