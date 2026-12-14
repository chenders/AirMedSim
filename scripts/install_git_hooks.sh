#!/bin/bash
# Install git hooks for AirMedSim development
# This script sets up pre-push hooks to run code quality checks

set -e

HOOKS_DIR="$(git rev-parse --git-common-dir)/hooks"
PROJECT_HOOKS_DIR="hooks"

echo "Installing AirMedSim git hooks..."
echo ""

# Check if we're in a git repository
if ! git rev-parse --git-dir >/dev/null 2>&1; then
    echo "❌ Error: Not in a git repository"
    echo "Please run this script from the project root directory"
    exit 1
fi

# Create hooks directory if it doesn't exist
mkdir -p "$HOOKS_DIR"

# Install pre-push hook
if [ -f "$PROJECT_HOOKS_DIR/pre-push" ]; then
    echo "📦 Installing pre-push hook..."
    # Copy (never symlink): a symlink resolves into the working tree, so the
    # PII/PHI gate would vanish on any branch checked out without it.
    rm -f "$HOOKS_DIR/pre-push"
    cp "$PROJECT_HOOKS_DIR/pre-push" "$HOOKS_DIR/pre-push"
    chmod +x "$HOOKS_DIR/pre-push"
    cp scripts/pii_scan.py "$HOOKS_DIR/pii_scan.py"
    echo "✅ Pre-push hook installed"
else
    echo "❌ Error: hooks/pre-push not found"
    exit 1
fi

echo ""
echo "✅ Git hooks installed successfully!"
echo ""
echo "The following checks will run before each push:"
echo "  • PII/PHI scan of every pushed commit (blocks the push)"
echo "  • black (code formatting)"
echo "  • flake8 (code quality, unused imports, style)"
echo "  • pyflakes (unused variables in tests)"
echo "  • mypy (type checking)"
echo "  • vulture (dead code detection)"
echo ""
echo "To bypass hooks (not recommended):"
echo "  git push --no-verify"
echo ""
