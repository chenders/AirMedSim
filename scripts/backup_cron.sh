#!/bin/bash
# Cron wrapper for database backups with logging
# Usage: ./backup_cron.sh [daily|weekly|monthly]

BACKUP_TYPE="${1:-daily}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="/home/phx/airmed/backups/logs"

# Create log directory
mkdir -p "$LOG_DIR"

# Log file with date
LOG_FILE="$LOG_DIR/backup_${BACKUP_TYPE}_$(date +%Y%m%d).log"

# Run backup with logging
{
    echo "========================================"
    echo "Backup started: $(date)"
    echo "Type: $BACKUP_TYPE"
    echo "========================================"

    "$SCRIPT_DIR/backup_database.sh" "$BACKUP_TYPE"
    EXIT_CODE=$?

    echo ""
    echo "========================================"
    echo "Backup finished: $(date)"
    echo "Exit code: $EXIT_CODE"
    echo "========================================"

} >> "$LOG_FILE" 2>&1

# Keep only 30 days of logs
find "$LOG_DIR" -name "*.log" -mtime +30 -delete

# Exit with the same code as the backup script
exit $EXIT_CODE
