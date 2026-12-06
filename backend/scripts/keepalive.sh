# BountyCode Backend Keep-Alive Configuration
# ============================================
# Pings the Render backend every 10 seconds to prevent inactivity sleep
#
# USAGE:
#   Add this cron job to your crontab or Render cron job settings:
#
#   */1 * * * * /usr/bin/curl -s -o /dev/null -w "%{http_code}" https://YOUR_APP_NAME.onrender.com/api/v1/health
#
#   OR use the included cron_keepalive.sh script
#
# NOTE: Render free tier instances spin down after inactivity.
# This keep-alive ensures your backend stays responsive.

# ============================================================================
# CONFIGURATION
# ============================================================================

# Replace with your actual Render app URL
BOUNTYCODE_API_URL=https://bountycode.onrender.com

# Health check endpoint (must exist in your backend)
HEALTH_ENDPOINT=/api/v1/health

# Full health check URL
HEALTH_URL=${BOUNTYCODE_API_URL}${HEALTH_ENDPOINT}

# Timeout for each request (seconds)
TIMEOUT=10

# Maximum retries on failure
MAX_RETRIES=3

# Delay between retries (seconds)
RETRY_DELAY=5

# Log file for keep-alive activity
LOG_FILE=/var/log/bountycode-keepalive.log

# ============================================================================
# KEEP-ALIVE SCRIPT
# ============================================================================

keep_alive() {
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    local attempt=1
    local success=false

    while [ $attempt -le $MAX_RETRIES ]; do
        local http_code=$(curl -s -o /dev/null -w "%{http_code}" \
            --connect-timeout $TIMEOUT \
            --max-time $TIMEOUT \
            "$HEALTH_URL" 2>/dev/null)

        if [ "$http_code" = "200" ] || [ "$http_code" = "201" ]; then
            echo "[$timestamp] ✅ Health check passed: HTTP $http_code" >> "$LOG_FILE"
            success=true
            break
        else
            echo "[$timestamp] ⚠️  Health check failed: HTTP $http_code (attempt $attempt/$MAX_RETRIES)" >> "$log_file"
            if [ $attempt -lt $MAX_RETRIES ]; then
                sleep $RETRY_DELAY
            fi
        fi
        attempt=$((attempt + 1))
    done

    if [ "$success" != "true" ]; then
        echo "[$timestamp] ❌ Health check failed after $MAX_RETRIES attempts" >> "$log_file"
    fi
}

# Run keep-alive
keep_alive
