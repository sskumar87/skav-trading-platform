# Quick Reference: MacBook (Broker) + Windows (MT5) Deployment

## 🎯 Your Setup Overview

```
MacBook (Redis Broker)          Windows (MT5 Services)
├── Redis Streams              ├── MT5 Account Service 1
├── Monitoring Service         ├── MT5 Account Service 2
└── Strategy Service (opt)     ├── MT5 Account Service 3
                               ├── MT5 Account Service 4
                               └── MT5 Account Service 5

         ↕ Network Connection ↕
```

---

## MacBook Setup (5 minutes)

### 1. Install Redis

```bash
# Using Homebrew (easiest)
brew install redis
```

### 2. Configure Redis for Remote Access

```bash
# Edit config
nano /usr/local/etc/redis.conf

# Change these lines:
bind 0.0.0.0                    # Allow remote connections
requirepass YOUR_PASSWORD       # Add password for security
appendonly yes                  # Enable persistence
```

### 3. Start Redis

```bash
# Start Redis with config
redis-server /usr/local/etc/redis.conf

# Or use Homebrew service
brew services start redis
```

### 4. Get MacBook IP

```bash
# Get your IP address
ifconfig | grep "inet " | grep -v 127.0.0.1

# Example output: inet 192.168.1.100
# Remember this IP - you'll need it for Windows!
```

### 5. Test Redis

```bash
redis-cli -a YOUR_PASSWORD ping
# Should return: PONG
```

### 6. Run Services (Optional)

```bash
cd mt5_platform/services

# Terminal 1: Monitoring
python monitoring_service.py

# Terminal 2: Strategy  
python strategy_service.py
```

---

## Windows Setup (10 minutes)

### 1. Install Python & Dependencies

```powershell
# Download Python 3.9+ from python.org
# Then:
cd mt5_platform
pip install -r requirements.txt
```

### 2. Install MetaTrader5

```
Install MT5 terminals in separate folders:
- Account 1: C:\Program Files\MetaTrader 5\
- Account 2: C:\Program Files\MetaTrader 5 - Account2\
- Account 3: C:\Program Files\MetaTrader 5 - Account3\
etc.
```

### 3. Configure Platform

```powershell
# Copy config template
copy config\config.yaml.example config\config.yaml

# Edit config.yaml
notepad config\config.yaml
```

**Update these fields:**

```yaml
broker:
  host: 192.168.1.100           # ← Your MacBook IP
  password: YOUR_PASSWORD       # ← Redis password

accounts:
  - account_id: account_1
    account_number: 12345678     # ← Your MT5 account
    password: "mt5_password"     # ← Your MT5 password
    server: "Broker-Demo"        # ← Your broker server
    mt5_path: "C:\\Program Files\\MetaTrader 5\\terminal64.exe"
    enabled: true
```

### 4. Test Connection

```powershell
# Ping MacBook
ping 192.168.1.100

# Test Redis connection
python -c "import redis; r=redis.Redis(host='192.168.1.100', port=6379, password='YOUR_PASSWORD'); print(r.ping())"
# Should print: True
```

### 5. Run MT5 Services

```powershell
cd services
python launcher.py
```

---

## Testing the Setup (2 minutes)

### On Windows - Send Test Order

```powershell
cd examples
python quick_start.py
```

**Expected output:**

```
Connected to Redis broker...
Publishing order...
Order published: 1234567890-0
```

### On MacBook - Monitor Activity

```bash
# In monitoring service terminal:
[orders/new_order] NEW_ORDER from quick_start_example
[account/executions] Order executed successfully
```

---

## Daily Operations

### Starting Everything

**On MacBook:**

```bash
# Redis should auto-start with Homebrew
# If not:
brew services start redis

# Optional: Start monitoring
cd mt5_platform/services
python monitoring_service.py
```

**On Windows:**

```powershell
# Start MT5 services
cd mt5_platform\services
python launcher.py

# Or if configured as Windows Service:
# It will auto-start on Windows boot
```

### Stopping Everything

**On Windows:**

```powershell
# Press Ctrl+C in launcher terminal
# Or stop Windows Service
```

**On MacBook:**

```bash
# Press Ctrl+C in service terminals

# Stop Redis
brew services stop redis
```

---

## Troubleshooting

### ❌ Windows Can't Connect to MacBook

**Check MacBook Redis config:**

```bash
# Make sure Redis is listening on all interfaces
redis-cli CONFIG GET bind
# Should return: 0.0.0.0 (NOT 127.0.0.1)
```

**Check MacBook firewall:**

```bash
# Temporarily disable to test
sudo pfctl -d

# If works, add firewall rule for port 6379
```

### ❌ Authentication Failed

**Check password matches:**

```bash
# On MacBook
redis-cli CONFIG GET requirepass

# Should match password in Windows config.yaml
```

### ❌ Orders Not Executing

**Check MT5:**

```
1. MT5 terminal is running and logged in
2. Tools → Options → Expert Advisors → "Allow algorithmic trading" is CHECKED
3. Account has sufficient margin
4. Symbol is available
```

**Check logs:**

```powershell
# On Windows
type logs\trading_platform.log
```

---

## Important IP Addresses

```
MacBook IP: ________________  (Write your IP here)
Redis Password: ________________  (Write your password here)
```

---

## File Locations

### MacBook

```
Platform: ~/mt5_platform/
Redis Config: /usr/local/etc/redis.conf
Redis Data: /usr/local/var/db/redis/
Logs: ~/mt5_platform/logs/
```

### Windows

```
Platform: C:\mt5_platform\
Config: C:\mt5_platform\config\config.yaml
Database: C:\mt5_platform\trading_platform.db
Logs: C:\mt5_platform\logs\
```

---

## Quick Commands

### MacBook

```bash
# Check Redis status
redis-cli -a PASSWORD ping

# Monitor Redis activity
redis-cli -a PASSWORD MONITOR

# Check stream length
redis-cli -a PASSWORD XLEN orders/new_order

# View connected clients
redis-cli -a PASSWORD CLIENT LIST
```

### Windows

```powershell
# Test connection
ping 192.168.1.100

# Check pending orders
python -c "from core.broker import BrokerFactory; import asyncio; b=BrokerFactory.create_broker('redis',host='192.168.1.100',password='PASSWORD'); asyncio.run(b.connect()); print(asyncio.run(b.get_pending_count('orders/new_order')))"

# View logs
type logs\trading_platform.log | more
```

---

## Security Checklist

- [x] Redis password enabled
- [ ] MacBook has static IP (recommended)
- [ ] MacBook firewall allows port 6379
- [ ] Only Windows machine IP allowed (advanced)
- [ ] Strong Redis password (20+ characters)
- [ ] Redis data directory backed up
- [ ] config.yaml secured (contains passwords)

---

## Support

**Full Guide:** See CROSS_PLATFORM_DEPLOYMENT.md  
**Installation:** See INSTALLATION.md  
**Documentation:** See docs/ folder

---

**Quick Start Checklist:**

MacBook:
- [ ] Install Redis
- [ ] Configure for remote (bind 0.0.0.0)
- [ ] Set password
- [ ] Start Redis
- [ ] Get IP address

Windows:
- [ ] Install Python & dependencies
- [ ] Install MT5 terminals
- [ ] Edit config.yaml (MacBook IP + password)
- [ ] Test connection
- [ ] Run launcher.py

**You're ready to trade!** 📈
