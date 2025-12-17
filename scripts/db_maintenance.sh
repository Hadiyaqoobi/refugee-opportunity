#!/bin/bash
# ============================================
# Database Maintenance Script
# Handles backup, cleanup, and optimization
# ============================================

set -e

DB_PATH="${DB_PATH:-backend/opportunity_connect.db}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

# Create backup
backup() {
    log "Creating database backup..."
    
    mkdir -p ${BACKUP_DIR}
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    BACKUP_FILE="${BACKUP_DIR}/backup_${TIMESTAMP}.db"
    
    # Create backup using SQLite
    sqlite3 ${DB_PATH} ".backup '${BACKUP_FILE}'"
    
    # Compress
    gzip ${BACKUP_FILE}
    
    log "${GREEN}Backup created: ${BACKUP_FILE}.gz${NC}"
    
    # Calculate size
    SIZE=$(ls -lh ${BACKUP_FILE}.gz | awk '{print $5}')
    log "Backup size: ${SIZE}"
}

# Cleanup old backups
cleanup_backups() {
    log "Cleaning up old backups (older than ${RETENTION_DAYS} days)..."
    
    find ${BACKUP_DIR} -name "backup_*.db.gz" -mtime +${RETENTION_DAYS} -delete
    
    REMAINING=$(ls -1 ${BACKUP_DIR}/*.gz 2>/dev/null | wc -l)
    log "${GREEN}Cleanup complete. ${REMAINING} backups remaining.${NC}"
}

# Optimize database
optimize() {
    log "Optimizing database..."
    
    # Vacuum to reclaim space
    sqlite3 ${DB_PATH} "VACUUM;"
    log "[OK] VACUUM complete"
    
    # Analyze for query optimization
    sqlite3 ${DB_PATH} "ANALYZE;"
    log "[OK] ANALYZE complete"
    
    # Integrity check
    INTEGRITY=$(sqlite3 ${DB_PATH} "PRAGMA integrity_check;")
    if [ "$INTEGRITY" == "ok" ]; then
        log "${GREEN}[OK] Integrity check passed${NC}"
    else
        log "${YELLOW}⚠️ Integrity issues: ${INTEGRITY}${NC}"
    fi
    
    # Show database size
    SIZE=$(ls -lh ${DB_PATH} | awk '{print $5}')
    log "Database size: ${SIZE}"
}

# Show statistics
stats() {
    log "Database Statistics:"
    echo ""
    
    echo "Table row counts:"
    for table in users opportunities user_opportunities email_log scraper_runs analytics_events; do
        COUNT=$(sqlite3 ${DB_PATH} "SELECT COUNT(*) FROM ${table};" 2>/dev/null || echo "0")
        printf "  %-20s %s\n" "${table}:" "${COUNT}"
    done
    
    echo ""
    echo "Database file size: $(ls -lh ${DB_PATH} | awk '{print $5}')"
    
    echo ""
    echo "Recent activity:"
    sqlite3 ${DB_PATH} "SELECT 'Users registered today:', COUNT(*) FROM users WHERE DATE(created_at) = DATE('now');"
    sqlite3 ${DB_PATH} "SELECT 'Opportunities today:', COUNT(*) FROM opportunities WHERE DATE(scraped_at) = DATE('now');"
    sqlite3 ${DB_PATH} "SELECT 'Emails sent today:', COUNT(*) FROM email_log WHERE DATE(sent_at) = DATE('now');"
}

# Cleanup old data
cleanup_data() {
    log "Cleaning up old data..."
    
    # Deactivate old opportunities (90 days)
    DEACTIVATED=$(sqlite3 ${DB_PATH} "
        UPDATE opportunities 
        SET is_active = 0 
        WHERE scraped_at < datetime('now', '-90 days') AND is_active = 1;
        SELECT changes();
    ")
    log "Deactivated ${DEACTIVATED} old opportunities"
    
    # Delete old analytics events (180 days)
    DELETED=$(sqlite3 ${DB_PATH} "
        DELETE FROM analytics_events 
        WHERE created_at < datetime('now', '-180 days');
        SELECT changes();
    ")
    log "Deleted ${DELETED} old analytics events"
    
    log "${GREEN}Data cleanup complete${NC}"
}

# Export data
export_data() {
    FORMAT=${1:-csv}
    OUTPUT_DIR="${BACKUP_DIR}/exports"
    mkdir -p ${OUTPUT_DIR}
    
    TIMESTAMP=$(date +%Y%m%d)
    
    log "Exporting data to ${FORMAT}..."
    
    for table in users opportunities; do
        OUTPUT_FILE="${OUTPUT_DIR}/${table}_${TIMESTAMP}.${FORMAT}"
        
        if [ "$FORMAT" == "csv" ]; then
            sqlite3 -header -csv ${DB_PATH} "SELECT * FROM ${table};" > ${OUTPUT_FILE}
        elif [ "$FORMAT" == "json" ]; then
            sqlite3 -json ${DB_PATH} "SELECT * FROM ${table};" > ${OUTPUT_FILE}
        fi
        
        log "Exported ${table} to ${OUTPUT_FILE}"
    done
    
    log "${GREEN}Export complete${NC}"
}

# Show help
help() {
    echo "Database Maintenance Script"
    echo ""
    echo "Usage: $0 <command>"
    echo ""
    echo "Commands:"
    echo "  backup           Create database backup"
    echo "  cleanup-backups  Remove old backups"
    echo "  optimize         Optimize database (vacuum, analyze)"
    echo "  stats            Show database statistics"
    echo "  cleanup-data     Remove old data"
    echo "  export [format]  Export data (csv or json)"
    echo "  all              Run backup, cleanup, and optimize"
    echo ""
}

# Run all maintenance tasks
all() {
    backup
    cleanup_backups
    cleanup_data
    optimize
    stats
}

# Main
case "$1" in
    backup)
        backup
        ;;
    cleanup-backups)
        cleanup_backups
        ;;
    optimize)
        optimize
        ;;
    stats)
        stats
        ;;
    cleanup-data)
        cleanup_data
        ;;
    export)
        export_data "$2"
        ;;
    all)
        all
        ;;
    *)
        help
        ;;
esac
