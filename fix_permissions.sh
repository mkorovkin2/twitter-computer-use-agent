#!/bin/bash

echo "=========================================="
echo "FIX ACCESSIBILITY PERMISSIONS"
echo "=========================================="
echo ""
echo "The agent can't control mouse/keyboard!"
echo ""
echo "You need to grant Accessibility permissions."
echo ""
echo "STEPS:"
echo ""
echo "1. Open System Preferences"
echo "2. Go to: Security & Privacy → Privacy → Accessibility"
echo "3. Click the lock 🔒 to make changes"
echo "4. Enable for:"
echo "   ✓ Terminal (or iTerm/your terminal app)"
echo "   ✓ Python (if it appears in the list)"
echo ""
echo "5. RESTART TERMINAL completely (Cmd+Q then reopen)"
echo ""
echo "Opening System Preferences now..."
echo ""

open "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"

echo "Press Enter after you've enabled the permissions and restarted Terminal..."
read

echo ""
echo "Testing permissions..."
echo ""

python3 << 'EOF'
import pyautogui
import sys

try:
    pos = pyautogui.position()
    print(f"✅ Mouse position detected: {pos}")
    
    pyautogui.moveRel(1, 1)
    new_pos = pyautogui.position()
    
    if pos == new_pos:
        print("❌ Mouse didn't move - permissions still not working")
        print("   Make sure you RESTARTED Terminal!")
        sys.exit(1)
    else:
        print("✅ Mouse moved successfully!")
        pyautogui.moveRel(-1, -1)
        print("✅ Permissions are working!")
        sys.exit(0)
except Exception as e:
    print(f"❌ Error: {e}")
    sys.exit(1)
EOF

if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "✅ ALL GOOD! You can now run the agent."
    echo "=========================================="
    echo ""
    echo "Run: python twitter_agent.py"
else
    echo ""
    echo "=========================================="
    echo "❌ Still not working"
    echo "=========================================="
    echo ""
    echo "Try these steps:"
    echo "1. Quit Terminal COMPLETELY (Cmd+Q)"
    echo "2. Reopen Terminal"
    echo "3. Run this script again"
    echo ""
    echo "If it still doesn't work:"
    echo "- Remove Terminal from Accessibility list"
    echo "- Add it back again"
    echo "- Restart Terminal"
fi

echo ""

