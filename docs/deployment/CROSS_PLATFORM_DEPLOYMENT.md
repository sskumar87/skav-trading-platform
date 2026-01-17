# Cross-Platform Deployment Guide

## Architecture: MacBook (Broker) + Windows (MT5 Services)

### Overview

```
┌─────────────────────────────────┐
│     MacBook (Linux/Mac)         │
│                                 │
│  ✓ Redis Streams Broker         │
│  ✓ Monitoring Service           │
│  ✓ Strategy Service (optional)  │
│  ✓ PostgreSQL (optional)        │
│                                 │
│  IP: 192.168.1.100 (example)    │
└────────────┬────────────────────┘
             │
             │ Network
             │
┌────────────┴────────────────────┐
│     Windows Machine             │
│                                 │
│  ✓ MT5 Account Service #1       │
│  ✓ MT5 Account Service #2       │
│  ✓ MT5 Account Service #3       │
│  ✓ MT5 Account Service #4       │
│  ✓ MT5 Account Service #5       │
│                                 │
│  (Each connected to Redis       │
│   on MacBook)                   │
└─────────────────────────────────┘
```

---

## MacBook Setup (Broker Host)

### 1. Install Redis on MacBook

```bash
# Using Homebrew (recommended)
brew install redis

# Or using Docker
docker-compose up -d redis
```

### 2. Configure Redis for Remote Access

**Edit Redis configuration:**

```bash
# If installed via Homebrew
nano /usr/local/etc/redis.conf

# If using Docker, edit config/redis.conf
```

**Critical changes:**

```conf
# CHANGE: Allow connections from any IP (not just localhost)
bind 0.0.0.0

# RECOMMENDED: Set password for security
requirepass your_secure_password_here

# Ensure persistence is enabled
appendonly yes
appendfsync everysec

# Optional: Limit memory
maxmemory 2gb
maxmemory-policy noeviction
```

### 3. Start Redis

```bash
# Homebrew installation
brew services start redis

# Or with custom config
redis-server /usr/local/etc/redis.conf

# Docker installation
cd config
docker-compose up -d redis
```

### 4. Configure Firewall

```bash
# Allow Redis port (6379) through macOS firewall
# System Preferences → Security & Privacy → Firewall → Firewall Options
# Or use command line:

sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add /usr/local/bin/redis-server
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --unblock /usr/local/bin/redis-server
```

### 5. Get MacBook IP Address

```bash
# Get IP address
ifconfig | grep "inet " | grep -v 127.0.0.1

# Example output: inet 192.168.1.100
# This is your REDIS_HOST for Windows machines
```

### 6. Test Redis Connectivity

```bash
# On MacBook, test local connection
redis-cli ping
# Should return: PONG

# Test with password (if set)
redis-cli -a your_secure_password_here ping
# Should return: PONG
```

### 7. Install Python Dependencies on MacBook

```bash
cd mt5_platform
pip install -r requirements.txt
```

### 8. Run Services on MacBook

**Option A: Run Monitoring Service**

```bash
cd services
python monitoring_service.py
```

**Option B: Run Strategy Service**

```bash
cd services
python strategy_service.py
```

**Option C: Run Both**

```bash
# Terminal 1
python monitoring_service.py

# Terminal 2  
python strategy_service.py
```

**Note:** MT5 Account Services CANNOT run on MacBook (MT5 is Windows-only)

---

## Windows Setup (MT5 Services)

### 1. Install Python on Windows

```powershell
# Download Python 3.9+ from python.org
# During installation: CHECK "Add Python to PATH"

# Verify installation
python --version
```

### 2. Install MetaTrader5

For each account:

```powershell
# Install MT5 in separate directories
# Account 1: C:\Program Files\MetaTrader 5\
# Account 2: C:\Program Files\MetaTrader 5 - Account2\
# Account 3: C:\Program Files\MetaTrader 5 - Account3\
# etc.

# Login to each terminal manually (first time)
# Enable Algo Trading in each terminal:
# Tools → Options → Expert Advisors → Allow algorithmic trading
```

### 3. Extract Platform on Windows

```powershell
# Copy mt5_platform.tar.gz to Windows machine
# Extract using 7-Zip or:
tar -xzf mt5_platform.tar.gz
cd mt5_platform
```

### 4. Install Python Dependencies on Windows

```powershell
pip install -r requirements.txt
```

### 5. Configure for Remote Redis

**Edit `config/config.yaml`:**

```yaml
broker:
  type: redis
  host: 192.168.1.100        # ← MacBook IP address
  port: 6379
  password: your_secure_password_here  # ← If you set one
  db: 0
  max_stream_length: 10000
  claim_min_idle_time: 60000

accounts:
  - account_id: account_1
    account_number: 12345678
    password: "mt5_password"
    server: "Broker-Demo"
    mt5_path: "C:\\Program Files\\MetaTrader 5\\terminal64.exe"
    enabled: true
  
  - account_id: account_2
    account_number: 87654321
    password: "mt5_password"
    server: "Broker-Demo"
    mt5_path: "C:\\Program Files\\MetaTrader 5 - Account2\\terminal64.exe"
    enabled: true
  
  # Add more accounts as needed
```

### 6. Test Connection from Windows to MacBook

```powershell
# Test network connectivity
ping 192.168.1.100

# Test Redis connection (install redis-cli or use Python)
python -c "import redis; r=redis.Redis(host='192.168.1.100', port=6379, password='your_password'); print(r.ping())"
# Should print: True
```

### 7. Run MT5 Services on Windows

**Option A: Use Launcher (Recommended)**

```powershell
cd services
python launcher.py
```

**Option B: Run Individual Services**

```powershell
# One per account
python mt5_account_service.py
```

---

## Network Configuration

### Find Your MacBook IP

**MacBook:**

```bash
# Wi-Fi
ipconfig getifaddr en0

# Ethernet
ipconfig getifaddr en1

# Or use ifconfig
ifconfig | grep "inet " | grep -v 127.0.0.1
```

### Static IP (Recommended for Production)

**On MacBook:**

1. System Preferences → Network
2. Select your connection (Wi-Fi/Ethernet)
3. Click "Advanced" → TCP/IP
4. Configure IPv4: Manually
5. Set IP: 192.168.1.100 (example)
6. Subnet Mask: 255.255.255.0
7. Router: 192.168.1.1 (your router IP)

**Why static IP?** So you don't have to update Windows config if MacBook IP changes.

### Port Forwarding (If on Different Networks)

If MacBook and Windows are on different networks:

1. Configure port forwarding on router
2. Forward external port 6379 to MacBook IP:6379
3. Use router's external IP on Windows config

**Security Warning:** Only do this with Redis password enabled and strong firewall rules!

---

## Security Considerations

### 1. Enable Redis Password

**On MacBook (`redis.conf`):**

```conf
requirepass your_very_secure_password_here_use_strong_one
```

**On Windows (`config.yaml`):**

```yaml
broker:
  password: your_very_secure_password_here_use_strong_one
```

### 2. Use Redis ACL (Redis 6+)

**On MacBook:**

```bash
# Create user for Windows services
redis-cli
> ACL SETUSER mt5_services on >password ~* +@all
> ACL SAVE
```

**On Windows:**

```yaml
broker:
  password: password
  username: mt5_services  # Add username field
```

### 3. Firewall Rules

**MacBook:**

```bash
# Only allow Redis port from Windows machine IP
sudo pfctl -e  # Enable firewall
# Add rule to allow only Windows IP
```

**Windows:**

```powershell
# Allow outbound connections to MacBook IP:6379
# Windows Defender Firewall → Advanced Settings → Outbound Rules
```

### 4. VPN (Optional but Recommended)

Use VPN between MacBook and Windows for encrypted traffic:

- WireGuard
- OpenVPN
- Tailscale

---

## Testing the Setup

### 1. On MacBook - Start Redis

```bash
# Start Redis
redis-server /usr/local/etc/redis.conf

# Or with Docker
docker-compose up -d redis

# Verify it's listening on all interfaces
lsof -i :6379
# Should show redis listening on *:6379
```

### 2. On MacBook - Start Monitoring

```bash
cd mt5_platform/services
python monitoring_service.py
```

Output should show:

```
Connected to Redis Streams at 192.168.1.100:6379
Consumer group: monitor_group, Consumer name: monitor_...
Subscribed to topics: [...]
```

### 3. On Windows - Test Connection

```powershell
# Test connectivity
python -c "from core.broker import BrokerFactory; import asyncio; broker = BrokerFactory.create_broker('redis', host='192.168.1.100', port=6379, password='your_password'); asyncio.run(broker.connect())"
```

Should print:

```
Connected to Redis Streams at 192.168.1.100:6379
```

### 4. On Windows - Start MT5 Services

```powershell
cd mt5_platform\services
python launcher.py
```

Output should show:

```
Starting MT5 Trading Platform
Connected to Redis Streams at 192.168.1.100:6379
Created service for account: account_1
Created service for account: account_2
All services started successfully
```

### 5. On Windows - Test Order Placement

```powershell
cd ..\examples
python quick_start.py
```

Should see orders being published and executed!

### 6. On MacBook - Monitor Activity

```bash
# In monitoring service terminal, you should see:
[orders/new_order] NEW_ORDER from quick_start_example
[account/executions] Order executed successfully
```

---

## Troubleshooting

### Issue: Windows Can't Connect to MacBook Redis

**Check:**

```bash
# On MacBook - Verify Redis is listening
lsof -i :6379
netstat -an | grep 6379

# Should show: *:6379 (not 127.0.0.1:6379)
```

**Fix:**

```conf
# In redis.conf, ensure:
bind 0.0.0.0  # NOT 127.0.0.1
```

### Issue: Connection Timeout

**Check firewall:**

```bash
# On MacBook - temporarily disable firewall to test
sudo pfctl -d

# If works, re-enable and add rule
sudo pfctl -e
```

**Check network:**

```powershell
# On Windows - ping MacBook
ping 192.168.1.100

# Test port
telnet 192.168.1.100 6379
# Should connect (not "Connection refused")
```

### Issue: Authentication Failed

**Check password:**

```bash
# On MacBook
redis-cli
> CONFIG GET requirepass

# Should match password in Windows config.yaml
```

### Issue: Slow Connection

**Check network latency:**

```powershell
# On Windows
ping 192.168.1.100 -n 100

# Should be <10ms on local network
# If >50ms, check network infrastructure
```

---

## Performance Optimization

### 1. Use Wired Connection

Wi-Fi latency varies (5-50ms)
Ethernet is stable (~1ms)

### 2. Disable Wi-Fi Power Saving

**MacBook:**

System Preferences → Battery → Power Adapter → Prevent Mac from sleeping

**Windows:**

Control Panel → Power Options → Change Plan Settings → Disable sleep

### 3. Redis Persistence Settings

For lower latency (but less durability):

```conf
# In redis.conf
appendfsync no  # Instead of everysec

# Trade-off: Faster, but could lose last few seconds on crash
```

### 4. Network QoS

Configure router to prioritize Redis traffic (port 6379)

---

## Production Deployment Checklist

- [ ] MacBook has static IP address
- [ ] Redis password enabled
- [ ] Redis persistence (AOF) enabled
- [ ] Firewall configured (only allow Windows IP)
- [ ] MacBook auto-starts Redis on boot
- [ ] Windows config.yaml has correct MacBook IP
- [ ] Test connection from Windows to MacBook
- [ ] Monitoring service running on MacBook
- [ ] MT5 services running on Windows
- [ ] All MT5 terminals logged in and running
- [ ] Test order placement end-to-end
- [ ] Setup automated backups (MacBook Redis data)
- [ ] Document MacBook IP and credentials securely

---

## Auto-Start Configuration

### MacBook - Auto-start Redis

**Using Homebrew:**

```bash
brew services start redis
# Will auto-start on boot
```

**Using launchd:**

```bash
# Create plist file
sudo nano /Library/LaunchDaemons/com.redis.server.plist
```

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.redis.server</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/local/bin/redis-server</string>
        <string>/usr/local/etc/redis.conf</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
</dict>
</plist>
```

```bash
sudo launchctl load /Library/LaunchDaemons/com.redis.server.plist
```

### Windows - Auto-start MT5 Services

**Using Task Scheduler:**

1. Open Task Scheduler
2. Create Basic Task
3. Name: "MT5 Trading Platform"
4. Trigger: At startup
5. Action: Start a program
6. Program: `C:\Python39\python.exe`
7. Arguments: `C:\mt5_platform\services\launcher.py`
8. Start in: `C:\mt5_platform\services`
9. Check: "Run with highest privileges"

**Or using NSSM:**

```powershell
# Download NSSM from https://nssm.cc/

nssm install MT5Platform "C:\Python39\python.exe" "C:\mt5_platform\services\launcher.py"
nssm set MT5Platform AppDirectory "C:\mt5_platform\services"
nssm set MT5Platform AppStdout "C:\mt5_platform\logs\service.log"
nssm set MT5Platform AppStderr "C:\mt5_platform\logs\error.log"
nssm start MT5Platform
```

---

## Monitoring the Deployment

### On MacBook

```bash
# Check Redis stats
redis-cli INFO stats

# Monitor real-time activity
redis-cli MONITOR

# Check stream lengths
redis-cli XLEN orders/new_order

# Check connected clients (should see Windows connections)
redis-cli CLIENT LIST
```

### On Windows

```powershell
# Check service status
# If using NSSM:
nssm status MT5Platform

# View logs
type C:\mt5_platform\logs\service.log
```

### Both Machines

```bash
# Check pending messages
redis-cli -h 192.168.1.100 -a password XPENDING orders/new_order account_1

# Query database
sqlite3 trading_platform.db "SELECT COUNT(*) FROM executions WHERE status='EXECUTED'"
```

---

## Summary

### MacBook Runs:
✅ Redis Streams broker (core)
✅ Monitoring service
✅ Strategy service (optional)
✅ Database for monitoring

### Windows Runs:
✅ MT5 Account Services (all instances)
✅ MetaTrader5 terminals

### Configuration Changes Required:
✅ MacBook: Redis bind to 0.0.0.0
✅ MacBook: Redis password enabled
✅ Windows: config.yaml with MacBook IP
✅ Both: Firewall rules

### No Code Changes Required:
✅ The platform already supports remote Redis
✅ Just configuration changes needed
✅ Works seamlessly across network

**You're ready for cross-platform deployment!** 🚀
