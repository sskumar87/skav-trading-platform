# Installation Guide

## Quick Install

### Option 1: From Archive (Recommended)

```bash
# Extract the archive
tar -xzf mt5_platform.tar.gz
cd mt5_platform

# Install dependencies
pip install -r requirements.txt

# Or install as package
pip install -e .
```

### Option 2: From Source

```bash
# Clone repository
git clone https://github.com/yourusername/mt5-trading-platform.git
cd mt5-trading-platform

# Install dependencies
pip install -r requirements.txt

# Install package
pip install -e .
```

## Step-by-Step Setup

### 1. Python Environment

```bash
# Check Python version (3.9+ required)
python --version

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Redis Setup

**Option A: Docker (Easiest)**
```bash
cd config
docker-compose up -d redis

# Verify Redis is running
redis-cli ping
# Should return: PONG
```

**Option B: Native Windows**
```bash
# Download Redis for Windows
# https://github.com/microsoftarchive/redis/releases

# Or use Memurai (Redis-compatible)
# https://www.memurai.com/

# Start Redis
redis-server config/redis.conf
```

**Option C: Linux**
```bash
# Install Redis
sudo apt-get install redis-server

# Copy config
sudo cp config/redis.conf /etc/redis/redis.conf

# Restart Redis
sudo systemctl restart redis
```

### 3. MetaTrader5 Setup

For each MT5 account:

```bash
# 1. Download MT5 from your broker
# 2. Install in separate directories:
#    - Account 1: C:\Program Files\MetaTrader 5\
#    - Account 2: C:\Program Files\MetaTrader 5 - Account2\
#    - Account 3: C:\Program Files\MetaTrader 5 - Account3\

# 3. Login to each terminal manually (first time)
# 4. Enable Algo Trading: Tools -> Options -> Expert Advisors -> Allow algorithmic trading
```

### 4. Configuration

```bash
# Copy configuration template
cp config/config.yaml.example config/config.yaml

# Edit configuration
notepad config/config.yaml  # Windows
nano config/config.yaml     # Linux/Mac
```

**Minimal Configuration:**
```yaml
broker:
  type: redis
  host: localhost
  port: 6379
  max_stream_length: 10000
  claim_min_idle_time: 60000

accounts:
  - account_id: demo_1
    account_number: 12345678
    password: "your_mt5_password"
    server: "YourBroker-Demo"
    mt5_path: "C:\\Program Files\\MetaTrader 5\\terminal64.exe"
    enabled: true
```

### 5. Verify Installation

```bash
# Test Redis connection
python -c "from core.broker import BrokerFactory; import asyncio; asyncio.run(BrokerFactory.create_broker('redis').connect())"

# Test MT5 connection
python -c "import MetaTrader5 as mt5; print('MT5 version:', mt5.version())"

# Run quick start example
cd examples
python quick_start.py
```

## Directory Structure After Installation

```
mt5_platform/
├── core/               # Core modules
│   ├── __init__.py
│   ├── broker.py      # Redis Streams broker
│   ├── schemas.py     # Message definitions
│   └── README.md
│
├── services/          # Service implementations
│   ├── __init__.py
│   ├── mt5_account_service.py
│   ├── strategy_service.py
│   ├── monitoring_service.py
│   ├── launcher.py
│   └── README.md
│
├── config/            # Configuration files
│   ├── config.yaml           # Your config (create from .example)
│   ├── config.yaml.example
│   ├── redis.conf
│   └── docker-compose.yml
│
├── examples/          # Usage examples
│   └── quick_start.py
│
├── docs/              # Documentation
│   └── *.md
│
├── tests/             # Tests (to be implemented)
│
├── requirements.txt   # Python dependencies
├── setup.py          # Package setup
├── README.md         # Main documentation
├── LICENSE           # MIT License
└── .gitignore
```

## First Run

### Test with Demo Account

```bash
# 1. Start Redis
docker-compose -f config/docker-compose.yml up -d redis

# 2. Start Monitoring (Terminal 1)
cd services
python monitoring_service.py

# 3. Start MT5 Service (Terminal 2)
python launcher.py

# 4. Test Order (Terminal 3)
cd ../examples
python quick_start.py
```

**Expected Output:**
```
# Monitoring service shows:
[orders/new_order] NEW_ORDER from quick_start_example
[account/executions] Order executed successfully: ticket=12345, price=1.1000

# MT5 service shows:
Processing message abc123 from orders/new_order
Order executed successfully: ticket=12345, price=1.1000
```

## Troubleshooting Installation

### Issue: pip install fails

```bash
# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies one by one
pip install MetaTrader5
pip install redis
pip install PyYAML
# ... etc
```

### Issue: Redis connection refused

```bash
# Check if Redis is running
redis-cli ping

# Check Redis port
netstat -an | grep 6379

# Check Redis logs
docker logs mt5_redis
```

### Issue: MT5 initialization failed

```python
# Test MT5 manually
import MetaTrader5 as mt5

# Initialize
if not mt5.initialize("C:\\Program Files\\MetaTrader 5\\terminal64.exe"):
    print(f"Error: {mt5.last_error()}")
else:
    print("Success!")
    
# Login
if not mt5.login(12345678, password="your_password", server="Broker-Demo"):
    print(f"Error: {mt5.last_error()}")
else:
    print("Logged in!")
```

### Issue: Import errors

```bash
# Make sure you're in the right directory
cd mt5_platform

# Or install as package
pip install -e .

# Then imports work from anywhere
python -c "from core.broker import BrokerFactory"
```

## Development Setup

### Install Dev Dependencies

```bash
pip install -e ".[dev]"
```

### Setup Pre-commit Hooks

```bash
# Install pre-commit
pip install pre-commit

# Setup hooks
pre-commit install
```

### Run Tests

```bash
pytest tests/
```

### Code Formatting

```bash
# Format code
black .

# Check linting
flake8 .

# Type checking
mypy .
```

## Docker Installation (Linux/Mac)

### Full Docker Setup

```bash
cd config

# Start all services except MT5 (requires Windows)
docker-compose up -d redis monitoring strategy

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

### Windows + Docker Hybrid

```bash
# Start Redis and monitoring in Docker
docker-compose up -d redis monitoring

# Run MT5 services natively on Windows
cd ../services
python launcher.py
```

## Production Installation

### 1. Setup System User

```bash
# Create dedicated user (Linux)
sudo useradd -m -s /bin/bash mt5trader
sudo su - mt5trader

# Install in user directory
cd ~
tar -xzf mt5_platform.tar.gz
cd mt5_platform
pip install --user -r requirements.txt
```

### 2. Configure as Service (Windows)

```bash
# Install NSSM
# Download from https://nssm.cc/

# Install service
nssm install MT5Platform "C:\Python39\python.exe" "C:\mt5_platform\services\launcher.py"

# Configure
nssm set MT5Platform AppDirectory "C:\mt5_platform"
nssm set MT5Platform AppStdout "C:\mt5_platform\logs\service.log"
nssm set MT5Platform AppStderr "C:\mt5_platform\logs\error.log"

# Start service
nssm start MT5Platform
```

### 3. Configure as Service (Linux)

```bash
# Create systemd service
sudo nano /etc/systemd/system/mt5-monitoring.service
```

```ini
[Unit]
Description=MT5 Monitoring Service
After=network.target redis.service

[Service]
Type=simple
User=mt5trader
WorkingDirectory=/home/mt5trader/mt5_platform
ExecStart=/usr/bin/python3 services/monitoring_service.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start
sudo systemctl enable mt5-monitoring
sudo systemctl start mt5-monitoring
```

### 4. Setup Backups

```bash
# Daily backup script
cat > backup.sh << 'EOF'
#!/bin/bash
DATE=$(date +%Y%m%d)
tar -czf backups/mt5_platform_$DATE.tar.gz \
    config/config.yaml \
    trading_platform.db \
    logs/
EOF

chmod +x backup.sh

# Add to cron
crontab -e
# Add: 0 2 * * * /home/mt5trader/mt5_platform/backup.sh
```

## Uninstallation

```bash
# Stop services
docker-compose down  # If using Docker

# Or stop Windows service
nssm stop MT5Platform
nssm remove MT5Platform

# Remove virtual environment
deactivate
rm -rf venv/

# Remove installation
cd ..
rm -rf mt5_platform/

# Remove Redis data (optional)
rm -rf /var/lib/redis/
```

## Getting Help

If you encounter issues:

1. Check the [Troubleshooting Guide](docs/DEPLOYMENT_GUIDE.md#troubleshooting)
2. Review [Documentation](docs/)
3. Check [GitHub Issues](https://github.com/yourusername/mt5-trading-platform/issues)
4. Ask in community forums

## Next Steps

After installation:

1. Read [README.md](README.md) for platform overview
2. Follow [DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) for setup
3. Try [examples/quick_start.py](examples/quick_start.py)
4. Customize your strategies
5. Deploy to production

**Happy Trading!** 📈
