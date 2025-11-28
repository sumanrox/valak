#!/bin/bash
# Quick installation and test script for remoteshell.py

echo "=== RemoteShell Setup ==="
echo

# Check Python version
echo "[1/5] Checking Python..."
python3 --version || { echo "Error: Python 3 not found"; exit 1; }
echo "✓ Python available"
echo

# Install dependencies
echo "[2/5] Installing dependencies..."
pip3 install -q requests urllib3 || { echo "Error: Failed to install dependencies"; exit 1; }
echo "✓ Dependencies installed"
echo

# Make executable
echo "[3/5] Making remoteshell.py executable..."
chmod +x remoteshell.py
echo "✓ Made executable"
echo

# Run tests
echo "[4/5] Running test suite..."
python3 -m pytest test_remoteshell.py -q --tb=short || { echo "Warning: Some tests failed"; }
echo "✓ Tests completed"
echo

# Show help
echo "[5/5] Testing help output..."
python3 remoteshell.py --help > /dev/null 2>&1 && echo "✓ Script working correctly"
echo

echo "=== Setup Complete ==="
echo
echo "Quick start examples:"
echo "  python3 remoteshell.py https://target.com/shell.php"
echo "  python3 remoteshell.py https://target.com/shell.php -c 'whoami'"
echo "  python3 remoteshell.py https://target.com/shell.php -m POST -e base64"
echo
echo "See README_remoteshell.md for full documentation"
