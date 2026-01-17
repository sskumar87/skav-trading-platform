# SKAV Trading Platform - Documentation Index

## Quick Navigation

### 🚀 Getting Started
- [Getting Started Guide](guides/GETTING_STARTED.md) - Your first SKAV program
- [Installation](deployment/INSTALLATION.md) - Setup instructions
- [Quick Start](deployment/QUICK_START_CROSS_PLATFORM.md) - Fast deployment

### 🏗️ Architecture
- [System Architecture](architecture/SYSTEM_ARCHITECTURE.md) - Complete system design
- [Redis Streams Guide](architecture/REDIS_STREAMS_GUIDE.md) - Deep dive into messaging
- [Pub/Sub vs Streams](architecture/PUBSUB_VS_STREAMS.md) - Architecture comparison

### 📖 API Reference
- [Broker API](api/BROKER_API.md) - Message broker interface
- [Schemas API](api/SCHEMAS_API.md) - Message type definitions

### 🚀 Deployment
- [Installation Guide](deployment/INSTALLATION.md) - Complete setup
- [Cross-Platform Deployment](deployment/CROSS_PLATFORM_DEPLOYMENT.md) - Mac + Windows
- [Quick Start Guide](deployment/QUICK_START_CROSS_PLATFORM.md) - Fast reference

---

## Documentation by Role

### For Developers

**New to SKAV?**
1. [Getting Started](guides/GETTING_STARTED.md)
2. [Broker API](api/BROKER_API.md)
3. [Schemas API](api/SCHEMAS_API.md)

**Building Services?**
1. [System Architecture](architecture/SYSTEM_ARCHITECTURE.md)
2. [Broker API](api/BROKER_API.md)
3. Service repositories (mt5-service, strategy-service)

### For DevOps

**Deploying?**
1. [Installation Guide](deployment/INSTALLATION.md)
2. [Cross-Platform Deployment](deployment/CROSS_PLATFORM_DEPLOYMENT.md)
3. [Redis Streams Guide](architecture/REDIS_STREAMS_GUIDE.md)

**Monitoring?**
1. [System Architecture - Monitoring](architecture/SYSTEM_ARCHITECTURE.md#monitoring-and-observability)
2. monitoring-service repository

### For Architects

**Understanding the System?**
1. [System Architecture](architecture/SYSTEM_ARCHITECTURE.md)
2. [Redis Streams Guide](architecture/REDIS_STREAMS_GUIDE.md)
3. [Pub/Sub vs Streams](architecture/PUBSUB_VS_STREAMS.md)

---

## Documentation by Topic

### Messaging

- [System Architecture - Message Flow](architecture/SYSTEM_ARCHITECTURE.md#message-flow)
- [Redis Streams Guide](architecture/REDIS_STREAMS_GUIDE.md)
- [Broker API](api/BROKER_API.md)
- [Schemas API](api/SCHEMAS_API.md)

### Consumer Groups

- [System Architecture - Consumer Groups](architecture/SYSTEM_ARCHITECTURE.md#consumer-groups-strategy)
- [Redis Streams Guide - Consumer Groups](architecture/REDIS_STREAMS_GUIDE.md)
- [Getting Started - Consumer Groups](guides/GETTING_STARTED.md#understanding-consumer-groups)

### Reliability

- [System Architecture - Reliability](architecture/SYSTEM_ARCHITECTURE.md#reliability-features)
- [Redis Streams Guide - Delivery Guarantees](architecture/REDIS_STREAMS_GUIDE.md)
- [Pub/Sub vs Streams](architecture/PUBSUB_VS_STREAMS.md)

### Deployment

- [Installation Guide](deployment/INSTALLATION.md)
- [Cross-Platform Deployment](deployment/CROSS_PLATFORM_DEPLOYMENT.md)
- [Quick Start](deployment/QUICK_START_CROSS_PLATFORM.md)

### Performance

- [System Architecture - Performance](architecture/SYSTEM_ARCHITECTURE.md#performance-characteristics)
- [Redis Streams Guide - Performance](architecture/REDIS_STREAMS_GUIDE.md)

### Security

- [System Architecture - Security](architecture/SYSTEM_ARCHITECTURE.md#security-considerations)
- [Cross-Platform Deployment - Security](deployment/CROSS_PLATFORM_DEPLOYMENT.md#security-recommendations)

---

## Examples

### Code Examples

Located in `examples/` directory:
- Basic publisher/subscriber
- Typed message handling
- Consumer groups
- Error handling
- Health monitoring

### Real-World Usage

See service repositories:
- **mt5-service** - Order execution example
- **strategy-service** - Signal generation example
- **monitoring-service** - Event logging example

---

## API Documentation

### Core Classes

**BrokerFactory**
- [API Reference](api/BROKER_API.md#brokerfactory)
- Create broker instances

**MessageBroker**
- [API Reference](api/BROKER_API.md#messagebroker)
- Abstract broker interface

**RedisStreamsBroker**
- [API Reference](api/BROKER_API.md#redisstreambroker)
- Redis Streams implementation

### Message Types

**Trading Messages**
- [NewOrderMessage](api/SCHEMAS_API.md#newordermessage)
- [ModifyOrderMessage](api/SCHEMAS_API.md#modifyordermessage)
- [CancelOrderMessage](api/SCHEMAS_API.md#cancelordermessage)
- [ClosePositionMessage](api/SCHEMAS_API.md#closepositionmessage)

**Status Messages**
- [OrderExecutionMessage](api/SCHEMAS_API.md#orderexecutionmessage)
- [AccountStatusMessage](api/SCHEMAS_API.md#accountstatusmessage)

**Strategy Messages**
- [TradingSignalMessage](api/SCHEMAS_API.md#tradingsignalmessage)

**System Messages**
- [ErrorMessage](api/SCHEMAS_API.md#errormessage)
- [HealthCheckMessage](api/SCHEMAS_API.md#healthcheckmessage)
- [TickDataMessage](api/SCHEMAS_API.md#tickdatamessage)

---

## Architecture Documentation

### Core Concepts

- **Event-Driven Design** - [System Architecture](architecture/SYSTEM_ARCHITECTURE.md#architecture-principles)
- **Microservices Pattern** - [System Architecture](architecture/SYSTEM_ARCHITECTURE.md#architecture-principles)
- **Consumer Groups** - [System Architecture](architecture/SYSTEM_ARCHITECTURE.md#consumer-groups-strategy)

### Components

- **Redis Streams Broker** - [System Architecture](architecture/SYSTEM_ARCHITECTURE.md#redis-streams-broker)
- **Message Schemas** - [System Architecture](architecture/SYSTEM_ARCHITECTURE.md#message-schemas)

### Reliability

- **Message Persistence** - [System Architecture](architecture/SYSTEM_ARCHITECTURE.md#message-persistence)
- **Delivery Guarantees** - [System Architecture](architecture/SYSTEM_ARCHITECTURE.md#delivery-guarantees)
- **Automatic Failover** - [System Architecture](architecture/SYSTEM_ARCHITECTURE.md#automatic-failover)
- **Idempotency** - [System Architecture](architecture/SYSTEM_ARCHITECTURE.md#idempotency)

---

## Deployment Documentation

### Installation

- **Prerequisites** - [Installation](deployment/INSTALLATION.md)
- **Python Setup** - [Installation](deployment/INSTALLATION.md)
- **Redis Setup** - [Installation](deployment/INSTALLATION.md)

### Cross-Platform

- **Mac + Windows** - [Cross-Platform Deployment](deployment/CROSS_PLATFORM_DEPLOYMENT.md)
- **Network Configuration** - [Cross-Platform Deployment](deployment/CROSS_PLATFORM_DEPLOYMENT.md#network-configuration)
- **Security** - [Cross-Platform Deployment](deployment/CROSS_PLATFORM_DEPLOYMENT.md#security-recommendations)

### Quick Reference

- **5-Minute Setup** - [Quick Start](deployment/QUICK_START_CROSS_PLATFORM.md)
- **Common Commands** - [Quick Start](deployment/QUICK_START_CROSS_PLATFORM.md#quick-commands)
- **Troubleshooting** - [Quick Start](deployment/QUICK_START_CROSS_PLATFORM.md#troubleshooting)

---

## Troubleshooting

### Common Issues

- **Connection Problems** - [Getting Started - Common Issues](guides/GETTING_STARTED.md#common-issues)
- **Message Delivery** - [System Architecture - Troubleshooting](architecture/SYSTEM_ARCHITECTURE.md#troubleshooting)
- **Performance Issues** - [Redis Streams Guide](architecture/REDIS_STREAMS_GUIDE.md)

### Debug Tools

- **Health Checks** - [Getting Started - Health Monitoring](guides/GETTING_STARTED.md#health-monitoring)
- **Stream Inspection** - [Broker API - Monitoring](api/BROKER_API.md)
- **Redis CLI** - [System Architecture - Troubleshooting](architecture/SYSTEM_ARCHITECTURE.md#troubleshooting)

---

## Contributing

See main repository for contribution guidelines.

---

## Related Repositories

### Services

- **mt5-service** - MetaTrader5 integration
- **strategy-service** - Trading strategies
- **monitoring-service** - Observability

### Main Platform

- **skav-trading-platform** - This repository (core)

---

## Version History

- **v1.0.0** - Initial release
  - Redis Streams broker
  - Message schemas
  - Consumer groups
  - Automatic failover

---

## Support

- **Issues**: [GitHub Issues](https://github.com/YOUR_ORG/skav-trading-platform/issues)
- **Discussions**: [GitHub Discussions](https://github.com/YOUR_ORG/skav-trading-platform/discussions)
- **Documentation**: This documentation index

---

## Quick Links

### Most Used

- [Getting Started](guides/GETTING_STARTED.md)
- [Broker API](api/BROKER_API.md)
- [Installation](deployment/INSTALLATION.md)
- [System Architecture](architecture/SYSTEM_ARCHITECTURE.md)

### Deep Dives

- [Redis Streams Guide](architecture/REDIS_STREAMS_GUIDE.md)
- [Pub/Sub vs Streams Comparison](architecture/PUBSUB_VS_STREAMS.md)
- [Cross-Platform Deployment](deployment/CROSS_PLATFORM_DEPLOYMENT.md)

---

**Documentation Version:** 1.0.0  
**Last Updated:** January 2026  
**SKAV Trading Platform** - Built with ❤️ for reliable trading automation
