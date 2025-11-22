#!/bin/bash
# Setup git hooks for AirMedSim development
# Run this script after cloning the repository to enable pre-push quality checks

set -e

echo "Setting up git hooks for AirMedSim..."
echo ""

# Get the git root directory
GIT_ROOT=$(git rev-parse --show-toplevel)

# Create symlink for pre-push hook
if [ -f "$GIT_ROOT/.git/hooks/pre-push" ]; then
    echo "⚠️  Pre-push hook already exists. Replacing with symlink..."
    rm "$GIT_ROOT/.git/hooks/pre-push"
fi

ln -sf ../../hooks/pre-push "$GIT_ROOT/.git/hooks/pre-push"
chmod +x "$GIT_ROOT/hooks/pre-push"

echo "✅ Pre-push hook installed!"
echo ""
echo "The hook will run these checks before every push:"
echo "  • Black formatting check"
echo "  • Flake8 linting"
echo "  • Unused variables check"
echo "  • Unused imports check"
echo "  • Mypy type checking"
echo ""
echo "To bypass the hook (not recommended), use: git push --no-verify"
echo ""
