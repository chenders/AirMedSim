#!/bin/bash
# Format frontend files with Prettier
# Called from Claude Code hooks

FILE_PATH="$1"

# Check if file is in web/frontend directory
case "$FILE_PATH" in
  */web/frontend/*)
    ;;
  *)
    exit 0
    ;;
esac

# Check if file has a supported extension
case "$FILE_PATH" in
  *.ts|*.tsx|*.js|*.jsx|*.json|*.css|*.scss|*.html|*.md|*.yml|*.yaml)
    cd "$(dirname "$0")/../web/frontend" && npx prettier --write "$FILE_PATH" 2>/dev/null || true
    ;;
esac
