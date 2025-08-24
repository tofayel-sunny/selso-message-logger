# Selso Message Logger - Engineering Documentation

## 📋 Table of Contents
1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Technology Stack](#technology-stack)
4. [Database Schema](#database-schema)
5. [Cloud Function Configuration](#cloud-function-configuration)
6. [Pub/Sub Integration](#pubsub-integration)
7. [Local Development](#local-development)
8. [Deployment](#deployment)
9. [Testing](#testing)
10. [Security](#security)
11. [Monitoring & Logging](#monitoring--logging)
12. [Troubleshooting](#troubleshooting)

## 🎯 Overview

The Selso Message Logger is a Google Cloud Function that serves as the central message logging and storage service for the Selso platform. It consumes messages from Google Cloud Pub/Sub, normalizes them, and stores them in a PostgreSQL database with comprehensive metadata and analytics capabilities.

**Key Features:**
- Pub/Sub message consumption and processing
- Comprehensive message schema with multi-platform support
- AI and human message tracking
- Advanced filtering and labeling system
- Sentiment analysis and language detection support
- Real-time message logging and analytics
- Scalable PostgreSQL storage

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Messaging       │    │ Google Pub/Sub  │    │ Message Logger  │
│ Gateway         │    │                 │    │ (Cloud Function)│
│                 │    │ • message.incoming│   │                 │
│ • WhatsApp      │───►│ • Event Queue   │───►│ • Message Consume│
│ • Webhook       │    │ • Topic Mgmt    │    │ • Data Normalize│
│ • Message Send  │    └─────────────────┘    │ • Database Store│
└─────────────────┘              │            └─────────────────┘
                                 │                      │
                                 │                      ▼
                                 │            ┌─────────────────┐
                                 │            │ PostgreSQL      │
                                 │            │ (Cloud SQL)     │
                                 │            │                 │
                                 └───────────►│ • message_logger_db│
                                              │ • messages table │
                                              │ • Indexes & Triggers│
                                              └─────────────────┘
```

## 🛠️ Technology Stack

| Component | Technology | Version |
|-----------|------------|---------|
| **Runtime** | Python 3.9 | Cloud Functions |
| **Framework** | Functions Framework | 3.5.0 |
| **Database** | PostgreSQL (Cloud SQL) | 14+ |
| **Pub/Sub** | Google Cloud Pub/Sub | 2.18.4 |
| **ORM** | psycopg2-binary | 2.9.10 |
| **Deployment** | Google Cloud Functions | - |

## 🗄️ Database Schema

### Database Configuration
- **Instance**: `selso-auth-db` (Cloud SQL)
- **Database**: `message_logger_db`
- **User**: `logger_user`
- **Connection**: Direct IP connection (34.143.179.71)

### Messages Table Schema

```sql
CREATE TABLE messages (
    id SERIAL PRIMARY KEY,
    platform VARCHAR(50) NOT NULL CHECK (platform IN ('whatsapp', 'telegram', 'facebook', 'instagram', 'email', 'sms', 'web_chat', 'mobile_app')),
    sender_id VARCHAR(255) NOT NULL,
    sender_type VARCHAR(20) NOT NULL DEFAULT 'human' CHECK (sender_type IN ('human', 'ai', 'system', 'merchant')),
    message_text TEXT,
    message_format VARCHAR(20) NOT NULL DEFAULT 'text' CHECK (message_format IN ('text', 'voice', 'image', 'video', 'document', 'location', 'contact', 'sticker', 'audio', 'file')),
    media_url TEXT,
    media_metadata JSONB,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metadata JSONB DEFAULT '{}',
    processed_by_ai BOOLEAN DEFAULT FALSE,
    ai_session_id VARCHAR(100),
    conversation_id VARCHAR(100),
    merchant_id BIGINT,
    store_id BIGINT,
    message_direction VARCHAR(10) NOT NULL DEFAULT 'inbound' CHECK (message_direction IN ('inbound', 'outbound')),
    message_status VARCHAR(20) DEFAULT 'received' CHECK (message_status IN ('received', 'processed', 'delivered', 'read', 'failed', 'pending')),
    priority VARCHAR(10) DEFAULT 'normal' CHECK (priority IN ('low', 'normal', 'high', 'urgent')),
    labels TEXT[] DEFAULT '{}',
    comments TEXT,
    sentiment_score DECIMAL(3,2),
    language VARCHAR(10),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### Indexes
```sql
-- Performance indexes
CREATE INDEX idx_messages_timestamp ON messages(timestamp);
CREATE INDEX idx_messages_merchant_id ON messages(merchant_id);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_ai_session ON messages(ai_session_id);

-- GIN indexes for JSON and array fields
CREATE INDEX idx_messages_labels ON messages USING GIN(labels);
CREATE INDEX idx_messages_metadata ON messages USING GIN(metadata);
```

### Triggers
```sql
-- Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_messages_updated_at 
    BEFORE UPDATE ON messages 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();
```

### Permissions
```sql
-- User permissions
GRANT CONNECT ON DATABASE message_logger_db TO logger_user;
GRANT USAGE ON SCHEMA public TO logger_user;
GRANT INSERT, SELECT, UPDATE, DELETE ON messages TO logger_user;
GRANT USAGE, SELECT ON SEQUENCE messages_id_seq TO logger_user;

-- Security: Revoke public access
REVOKE ALL ON messages FROM public;
REVOKE ALL ON SEQUENCE messages_id_seq FROM public;
```

## ☁️ Cloud Function Configuration

### Function Details
- **Function Name**: `message-logger`
- **Runtime**: Python 3.9
- **Trigger**: Pub/Sub Topic `message.incoming`
- **Memory**: 256MB
- **Timeout**: 540 seconds
- **Region**: asia-southeast1

### Environment Variables
```bash
DB_HOST=34.143.179.71
DB_USER=logger_user
DB_PASSWORD=Loggerpass14$
DB_NAME=message_logger_db
```

### Function Entry Point
```python
def log_message(event, context):
    """Cloud Function triggered by a Pub/Sub message."""
    # Main function logic
```

## 🔄 Pub/Sub Integration

### Topic Configuration
- **Topic Name**: `message.incoming`
- **Subscription**: Automatic via Cloud Function trigger
- **Message Format**: JSON payload from messaging-gateway

### Message Processing Flow
1. **Receive**: Pub/Sub message with base64 encoded data
2. **Decode**: Base64 decode and JSON parse
3. **Normalize**: Transform to database schema format
4. **Store**: Insert into PostgreSQL database
5. **Response**: Return success/failure status

### Message Structure (Input)
```json
{
  "platform": "whatsapp",
  "senderId": "8801988005005",
  "text": "Hello, this is a test message",
  "timestamp": "2025-08-23T22:18:51.283Z"
}
```

### Normalized Output
```json
{
  "platform": "whatsapp",
  "sender_id": "8801988005005",
  "sender_type": "human",
  "message_text": "Hello, this is a test message",
  "message_format": "text",
  "timestamp": "2025-08-23T22:18:51.283Z",
  "message_direction": "inbound",
  "message_status": "received"
}
```

## 💻 Local Development

### Prerequisites
- Python 3.9+
- Google Cloud SDK
- PostgreSQL client
- Functions Framework

### Setup Instructions

1. **Clone and Navigate**
   ```bash
   cd message-logger
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Environment Variables**
   ```bash
   export DB_HOST="34.143.179.71"
   export DB_USER="logger_user"
   export DB_PASSWORD="Loggerpass14$"
   export DB_NAME="message_logger_db"
   ```

4. **Run Functions Framework**
   ```bash
   functions-framework --target=log_message --port=8080
   ```

### Local Testing
```bash
# Test with sample message
curl -X POST http://localhost:8080 \
  -H "Content-Type: application/json" \
  -d '{
    "data": "eyJwbGF0Zm9ybSI6IndoYXRzYXBwIiwic2VuZGVySWQiOiI4ODAxOTg4MDA1MDA1IiwidGV4dCI6IlRlc3QgbWVzc2FnZSIsInRpbWVzdGFtcCI6IjIwMjUtMDgtMjNUMjI6MTg6NTEuMjgzWiJ9"
  }'
```

## 🚀 Deployment

### Production Environment
- **Platform**: Google Cloud Functions
- **Region**: asia-southeast1
- **Runtime**: Python 3.9
- **Trigger**: Pub/Sub Topic

### Deployment Commands
```bash
# Deploy Cloud Function
gcloud functions deploy message-logger \
  --runtime=python39 \
  --trigger-topic=message.incoming \
  --entry-point=log_message \
  --region=asia-southeast1 \
  --memory=256MB \
  --timeout=540s \
  --set-env-vars DB_HOST=34.143.179.71,DB_USER=logger_user,DB_PASSWORD=Loggerpass14$,DB_NAME=message_logger_db \
  --allow-unauthenticated
```

### Environment Configuration
```bash
# Set environment variables
gcloud functions deploy message-logger \
  --set-env-vars DB_HOST=34.143.179.71,DB_USER=logger_user,DB_PASSWORD=Loggerpass14$,DB_NAME=message_logger_db
```

## 🧪 Testing

### Test Credentials
```json
{
  "test_database": {
    "host": "34.143.179.71",
    "database": "message_logger_db",
    "user": "logger_user",
    "password": "Loggerpass14$"
  },
  "test_message": {
    "platform": "whatsapp",
    "senderId": "8801988005005",
    "text": "Test message for integration",
    "timestamp": "2025-08-23T22:18:51.283Z"
  }
}
```

### Test Cases

#### 1. Database Connection Test
```bash
# Test database connectivity
psql -h 34.143.179.71 -U logger_user -d message_logger_db -c "SELECT COUNT(*) FROM messages;"
```

#### 2. Cloud Function Test
```bash
# Test function with sample data
echo '{"data": "eyJwbGF0Zm9ybSI6IndoYXRzYXBwIiwic2VuZGVySWQiOiI4ODAxOTg4MDA1MDA1IiwidGV4dCI6IlRlc3QgbWVzc2FnZSIsInRpbWVzdGFtcCI6IjIwMjUtMDgtMjNUMjI6MTg6NTEuMjgzWiJ9"}' | \
gcloud functions call message-logger --region=asia-southeast1
```

#### 3. Pub/Sub Integration Test
```bash
# Publish test message to topic
gcloud pubsub topics publish message.incoming \
  --message='{"platform": "whatsapp", "senderId": "8801988005005", "text": "Test message", "timestamp": "2025-08-23T22:18:51.283Z"}'
```

#### 4. Database Verification Test
```bash
# Check if message was logged
echo "SELECT id, platform, sender_id, message_text, timestamp FROM messages ORDER BY created_at DESC LIMIT 3;" | \
gcloud sql connect selso-auth-db --user=postgres --database=message_logger_db --quiet
```

### Running Tests Locally
```bash
# Start functions framework
functions-framework --target=log_message --port=8080

# Test with curl
curl -X POST http://localhost:8080 \
  -H "Content-Type: application/json" \
  -d '{
    "data": "eyJwbGF0Zm9ybSI6IndoYXRzYXBwIiwic2VuZGVySWQiOiI4ODAxOTg4MDA1MDA1IiwidGV4dCI6IlRlc3QgbWVzc2FnZSIsInRpbWVzdGFtcCI6IjIwMjUtMDgtMjNUMjI6MTg6NTEuMjgzWiJ9"
  }'
```

## 🔒 Security

### Security Features
- **Environment Variables**: Database credentials stored securely
- **Database Permissions**: Minimal required permissions for logger_user
- **Network Security**: Cloud SQL authorized networks configuration
- **Input Validation**: JSON payload validation and sanitization
- **Error Handling**: Graceful error handling without exposing internals

### Database Security
- **User Isolation**: Dedicated database user with minimal permissions
- **Public Access**: Revoked all public access to tables and sequences
- **Connection Security**: IP-based access control (temporary: 0.0.0.0/0 for testing)

### Best Practices
- Use Cloud SQL Proxy for production (recommended)
- Implement connection pooling for high-volume scenarios
- Regular security audits and credential rotation
- Monitor database access logs

## 📊 Monitoring & Logging

### Cloud Logging
- Automatic log collection via Cloud Functions
- Structured logging for better analysis
- Error tracking and alerting

### Function Metrics
- Invocation count and duration
- Error rates and types
- Memory usage and cold starts
- Database connection success rates

### Database Monitoring
- Connection pool status
- Query performance metrics
- Storage usage and growth
- Index usage statistics

### Log Examples
```python
print(f"Received message from Pub/Sub: {message_data}")
print(f"Message logged to database successfully with ID: {message_id}")
print(f"Error while connecting to PostgreSQL: {error}")
```

## 📚 Git Repository & Version Control

### Repository Information
- **Repository URL**: Part of main selso repository
- **Branch Strategy**: `main` branch for production
- **Access**: Private repository with team access
- **Documentation**: Comprehensive engineering and product documentation included

### Repository Structure
```
message-logger/
├── main.py                    # Cloud Function entry point
├── requirements.txt           # Python dependencies
├── ENGINEERING_DOCUMENTATION.md  # Technical documentation
├── PRODUCT_DOCUMENTATION.md      # Product documentation
└── .gitignore                # Git ignore rules
```

### Development Workflow
1. **Feature Development**: Create feature branches from `main`
2. **Code Review**: Submit pull requests for review
3. **Testing**: Local testing with Functions Framework
4. **Deployment**: Manual deployment to Cloud Functions

## 🔧 Troubleshooting

### Common Issues

#### 1. Database Connection Errors
```bash
# Check database connectivity
psql -h 34.143.179.71 -U logger_user -d message_logger_db -c "SELECT 1;"

# Verify Cloud SQL instance status
gcloud sql instances describe selso-auth-db
```

#### 2. Cloud Function Deployment Issues
```bash
# Check function status
gcloud functions describe message-logger --region=asia-southeast1

# View function logs
gcloud functions logs read message-logger --region=asia-southeast1
```

#### 3. Pub/Sub Trigger Issues
```bash
# Verify topic exists
gcloud pubsub topics list

# Check subscription
gcloud pubsub subscriptions list
```

#### 4. Permission Issues
```bash
# Test database permissions
psql -h 34.143.179.71 -U logger_user -d message_logger_db -c "INSERT INTO messages (platform, sender_id, message_text) VALUES ('test', 'test', 'test');"
```

### Debug Commands
```bash
# Check environment variables
echo $DB_HOST
echo $DB_USER
echo $DB_NAME

# Test database connection
psql -h 34.143.179.71 -U logger_user -d message_logger_db -c "SELECT version();"

# Check function logs
gcloud functions logs read message-logger --region=asia-southeast1 --limit=50
```

### Log Locations
- **Local**: Console output
- **Production**: Cloud Logging
- **Database**: PostgreSQL logs (Cloud SQL)

## 📞 Support & Contacts

### Engineering Team
- **Backend Lead**: [Contact Info]
- **DevOps**: [Contact Info]
- **Database Administrator**: [Contact Info]

### Emergency Contacts
- **On-call Engineer**: [Contact Info]
- **System Administrator**: [Contact Info]

---

**Last Updated**: August 23, 2025  
**Version**: 1.0.0  
**Document Maintainer**: Engineering Team
