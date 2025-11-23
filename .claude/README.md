# Claude Code Configuration

This directory contains Claude Code-specific configuration for the AirMedSim project.

## Structure

- `commands/` - Custom slash commands for Claude Code
- `prompts/` - Reusable prompt templates
- `settings.json` - **Shared settings** (committed to git) - contains hooks for automatic formatting
- `settings.local.json` - **Local settings** (gitignored) - contains personal permissions and overrides

## Automatic Code Formatting Hooks

The project is configured with PostToolUse hooks that automatically format code after Claude edits or creates files:

### Python Files (`.py`)
- **Formatter**: Black
- **Command**: `poetry run black <file>`
- **Triggers**: After any `Write`, `Edit`, or `MultiEdit` operation on Python files
- **Purpose**: Ensures all Python code adheres to Black's opinionated formatting style

### Frontend Files (`.ts`, `.tsx`, `.js`, `.jsx`, `.json`, `.css`, `.scss`, `.html`, `.md`, `.yml`, `.yaml`)
- **Formatter**: Prettier
- **Command**: `npx prettier --write <file>`
- **Triggers**: After any `Write`, `Edit`, or `MultiEdit` operation on frontend files in `web/frontend/`
- **Purpose**: Maintains consistent formatting across JavaScript, TypeScript, and other frontend code

### Benefits
- Prevents formatting-related CI/CD failures
- Ensures code consistency across all Claude-generated code
- Eliminates manual formatting steps
- Matches the pre-push hook requirements (Black and Prettier checks)

### Configuration
Hooks are configured in `settings.json` (shared with all developers) under the `hooks.PostToolUse` section. The hooks run silently and won't interrupt the workflow if formatting fails.

Personal permissions can be configured in `settings.local.json` (gitignored), which won't affect other developers.

## Usage

Refer to Claude Code documentation for how to create custom commands and prompts.