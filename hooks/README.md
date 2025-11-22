# Git Hooks for AirMedSim

This directory contains git hooks that run automated checks before code is pushed.

## Installation

Run the installation script from the project root:

```bash
./scripts/install_git_hooks.sh
```

This will copy the hooks to `.git/hooks/` and make them executable.

## Available Hooks

### pre-push

Runs before each `git push` to ensure code quality:

- **flake8**: Checks Python code quality, including:
  - **F841**: Unused variables (critical - will fail push)
  - **F401**: Unused imports (in src/ only)
  - **E722**: Bare `except` clauses (critical - will fail push)
  - Line length (max 120 characters)
  - PEP 8 style compliance

## Bypassing Hooks

**Not recommended**, but you can bypass hooks in emergencies:

```bash
git push --no-verify
```

## Hook Failures

If the pre-push hook fails:

1. **Fix the issues** - The error messages will show exactly what needs to be fixed
2. **Common fixes**:
   - F841 (unused variable): Remove the variable or prefix with `_` if intentionally unused
   - F401 (unused import): Remove the import statement
   - E722 (bare except): Replace `except:` with `except Exception:` or specific exception types
   - E501 (line too long): Break the line into multiple lines

## Configuration

Flake8 configuration is in `.flake8` at the project root.

Current settings:
- Max line length: 120 characters
- Unused variables (F841): **ENFORCED** (will fail build)
- Bare except (E722): **ENFORCED** (will fail build)
- Unused imports: Checked in src/, allowed in tests/ and examples/
- Other formatting issues: Lenient to accommodate legacy code

## Updating Hooks

If hooks are updated in the `hooks/` directory, re-run the installation script:

```bash
./scripts/install_git_hooks.sh
```
