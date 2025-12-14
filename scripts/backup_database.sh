#!/bin/bash
# Database backup script with 30-day retention
# Usage: ./backup_database.sh [daily|weekly|monthly]

set -e

BACKUP_TYPE="${1:-daily}"
BACKUP_DIR="/home/phx/airmed/backups"
DB_CONTAINER="airmedsim-db"
DB_NAME="airmedsim"
DB_USER="airmedsim"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Retention periods (in days)
DAILY_RETENTION=7
WEEKLY_RETENTION=28
MONTHLY_RETENTION=90

# Validate backup type
if [[ ! "$BACKUP_TYPE" =~ ^(daily|weekly|monthly)$ ]]; then
    echo "Usage: $0 [daily|weekly|monthly]"
    exit 1
fi

# Create backup directories
mkdir -p "$BACKUP_DIR"/{daily,weekly,monthly,logs}

# Generate backup filename
BACKUP_FILE="$BACKUP_DIR/$BACKUP_TYPE/${DB_NAME}_${BACKUP_TYPE}_${TIMESTAMP}.dump"

echo "Starting $BACKUP_TYPE backup at $(date)"
echo "Container: $DB_CONTAINER"
echo "Database: $DB_NAME"

# Check if container is running
if ! docker ps --format '{{.Names}}' | grep -q "^${DB_CONTAINER}$"; then
    echo "ERROR: Container $DB_CONTAINER is not running"
    exit 1
fi

# Create backup using pg_dump custom format (compressed)
echo "Creating backup: $BACKUP_FILE"
docker exec "$DB_CONTAINER" pg_dump -U "$DB_USER" -Fc "$DB_NAME" > "$BACKUP_FILE"

# Verify backup was created and is not empty
if [ -s "$BACKUP_FILE" ]; then
    BACKUP_SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    echo "Backup created successfully: $BACKUP_FILE ($BACKUP_SIZE)"
else
    echo "ERROR: Backup failed or file is empty"
    rm -f "$BACKUP_FILE"
    exit 1
fi

# Cleanup old backups based on type
echo "Cleaning up old $BACKUP_TYPE backups..."
case "$BACKUP_TYPE" in
    daily)
        DELETED=$(find "$BACKUP_DIR/daily" -name "*.dump" -mtime +$DAILY_RETENTION -delete -print | wc -l)
        echo "Deleted $DELETED backups older than $DAILY_RETENTION days"
        ;;
    weekly)
        DELETED=$(find "$BACKUP_DIR/weekly" -name "*.dump" -mtime +$WEEKLY_RETENTION -delete -print | wc -l)
        echo "Deleted $DELETED backups older than $WEEKLY_RETENTION days"
        ;;
    monthly)
        DELETED=$(find "$BACKUP_DIR/monthly" -name "*.dump" -mtime +$MONTHLY_RETENTION -delete -print | wc -l)
        echo "Deleted $DELETED backups older than $MONTHLY_RETENTION days"
        ;;
esac

# Show current backup status
echo ""
echo "Current backup inventory:"
echo "  Daily:   $(find "$BACKUP_DIR/daily" -name "*.dump" 2>/dev/null | wc -l) backups"
echo "  Weekly:  $(find "$BACKUP_DIR/weekly" -name "*.dump" 2>/dev/null | wc -l) backups"
echo "  Monthly: $(find "$BACKUP_DIR/monthly" -name "*.dump" 2>/dev/null | wc -l) backups"

echo ""
echo "Backup completed at $(date)"
