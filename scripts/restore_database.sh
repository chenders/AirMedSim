#!/bin/bash
# Restore database from backup
# Usage: ./restore_database.sh <backup_file>

set -e

BACKUP_FILE="$1"
BACKUP_DIR="/home/phx/airmed/backups"
DB_CONTAINER="airmedsim-db"
DB_NAME="airmedsim"
DB_USER="airmedsim"

# Show usage if no argument provided
if [ -z "$BACKUP_FILE" ]; then
    echo "Usage: $0 <backup_file>"
    echo ""
    echo "Available backups:"
    echo ""
    echo "Daily backups:"
    ls -lh "$BACKUP_DIR/daily/"*.dump 2>/dev/null || echo "  (none)"
    echo ""
    echo "Weekly backups:"
    ls -lh "$BACKUP_DIR/weekly/"*.dump 2>/dev/null || echo "  (none)"
    echo ""
    echo "Monthly backups:"
    ls -lh "$BACKUP_DIR/monthly/"*.dump 2>/dev/null || echo "  (none)"
    exit 1
fi

# Check if backup file exists
if [ ! -f "$BACKUP_FILE" ]; then
    echo "ERROR: Backup file not found: $BACKUP_FILE"
    exit 1
fi

# Check if container is running
if ! docker ps --format '{{.Names}}' | grep -q "^${DB_CONTAINER}$"; then
    echo "ERROR: Container $DB_CONTAINER is not running"
    exit 1
fi

# Show backup info
BACKUP_SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
BACKUP_DATE=$(stat -c %y "$BACKUP_FILE" 2>/dev/null || stat -f %Sm "$BACKUP_FILE" 2>/dev/null)
echo ""
echo "Restore Details:"
echo "  File: $BACKUP_FILE"
echo "  Size: $BACKUP_SIZE"
echo "  Date: $BACKUP_DATE"
echo ""
echo "WARNING: This will OVERWRITE the current database!"
echo "All existing data in '$DB_NAME' will be replaced."
echo ""

# Require explicit confirmation
read -p "Type 'RESTORE' to confirm: " confirm
if [ "$confirm" != "RESTORE" ]; then
    echo "Aborted - confirmation not provided"
    exit 1
fi

echo ""
echo "Starting restore at $(date)"

# Restore using pg_restore
# --clean: Drop existing objects before restoring
# --if-exists: Don't error if objects don't exist
# --no-owner: Don't set ownership (use current user)
cat "$BACKUP_FILE" | docker exec -i "$DB_CONTAINER" pg_restore \
    -U "$DB_USER" \
    -d "$DB_NAME" \
    --clean \
    --if-exists \
    --no-owner \
    --verbose 2>&1 | tail -20

echo ""
echo "Restore completed at $(date)"
echo ""
echo "Verify the restore by running:"
echo "  docker exec $DB_CONTAINER psql -U $DB_USER -d $DB_NAME -c '\\dt'"
