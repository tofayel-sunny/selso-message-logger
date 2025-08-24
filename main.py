import base64
import json
import os
import psycopg2
from datetime import datetime
from typing import Dict, Any

# Database connection details from environment variables
DB_HOST = os.environ.get('DB_HOST', '34.143.179.71')
DB_USER = os.environ.get('DB_USER', 'logger_user')
DB_PASSWORD = os.environ.get('DB_PASSWORD', 'Loggerpass14$')
DB_NAME = os.environ.get('DB_NAME', 'message_logger_db')

def log_message(event, context):
    """Cloud Function triggered by a Pub/Sub message."""
    try:
        # Decode the Pub/Sub message
        pubsub_message = base64.b64decode(event['data']).decode('utf-8')
        message_data = json.loads(pubsub_message)
        
        print(f"Received message from Pub/Sub: {message_data}")
        
        # Normalize and prepare the message data
        normalized_data = normalize_message_data(message_data)
        
        # Connect to PostgreSQL and save the message
        conn = None
        try:
            conn = psycopg2.connect(
                host=DB_HOST, 
                database=DB_NAME, 
                user=DB_USER, 
                password=DB_PASSWORD
            )
            cursor = conn.cursor()
            
            # Insert the message with the new schema
            sql = """
                INSERT INTO messages (
                    platform, sender_id, sender_type, message_text, message_format,
                    media_url, media_metadata, timestamp, metadata, processed_by_ai,
                    ai_session_id, conversation_id, merchant_id, store_id,
                    message_direction, message_status, priority, labels, comments,
                    sentiment_score, language
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                ) RETURNING id
            """
            
            cursor.execute(sql, (
                normalized_data.get('platform'),
                normalized_data.get('sender_id'),
                normalized_data.get('sender_type', 'human'),
                normalized_data.get('message_text'),
                normalized_data.get('message_format', 'text'),
                normalized_data.get('media_url'),
                json.dumps(normalized_data.get('media_metadata', {})),
                normalized_data.get('timestamp'),
                json.dumps(normalized_data.get('metadata', {})),
                normalized_data.get('processed_by_ai', False),
                normalized_data.get('ai_session_id'),
                normalized_data.get('conversation_id'),
                normalized_data.get('merchant_id'),
                normalized_data.get('store_id'),
                normalized_data.get('message_direction', 'inbound'),
                normalized_data.get('message_status', 'received'),
                normalized_data.get('priority', 'normal'),
                normalized_data.get('labels', []),
                normalized_data.get('comments'),
                normalized_data.get('sentiment_score'),
                normalized_data.get('language')
            ))
            
            message_id = cursor.fetchone()[0]
            conn.commit()
            
            print(f"Message logged to database successfully with ID: {message_id}")
            return {
                'status': 'success',
                'message_id': message_id,
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except (Exception, psycopg2.Error) as error:
            print(f"Error while connecting to or logging to PostgreSQL: {error}")
            if conn:
                conn.rollback()
            raise error
        finally:
            if conn:
                cursor.close()
                conn.close()
                
    except Exception as e:
        print(f"Error processing message: {e}")
        raise e

def normalize_message_data(message_data: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize incoming message data to match our schema."""
    
    # Extract basic information
    platform = message_data.get('platform', 'whatsapp')
    sender_id = message_data.get('senderId', message_data.get('sender_id'))
    message_text = message_data.get('text', message_data.get('message_text', ''))
    timestamp = message_data.get('timestamp', datetime.utcnow().isoformat())
    
    # Determine message format based on content
    message_format = 'text'
    media_url = None
    media_metadata = {}
    
    # Check for different message types
    if 'image' in message_data:
        message_format = 'image'
        media_url = message_data.get('image', {}).get('url')
        media_metadata = message_data.get('image', {})
    elif 'video' in message_data:
        message_format = 'video'
        media_url = message_data.get('video', {}).get('url')
        media_metadata = message_data.get('video', {})
    elif 'audio' in message_data:
        message_format = 'audio'
        media_url = message_data.get('audio', {}).get('url')
        media_metadata = message_data.get('audio', {})
    elif 'document' in message_data:
        message_format = 'document'
        media_url = message_data.get('document', {}).get('url')
        media_metadata = message_data.get('document', {})
    elif 'location' in message_data:
        message_format = 'location'
        media_metadata = message_data.get('location', {})
    elif 'contact' in message_data:
        message_format = 'contact'
        media_metadata = message_data.get('contact', {})
    
    # Determine sender type
    sender_type = 'human'
    if message_data.get('ai_created') or message_data.get('ai_session_id'):
        sender_type = 'ai'
    elif message_data.get('system_message'):
        sender_type = 'system'
    
    # Extract additional metadata
    metadata = {
        'original_data': message_data,
        'source': 'pubsub',
        'function_version': '2.0'
    }
    
    # Add any additional fields from the original message
    if 'metadata' in message_data:
        metadata.update(message_data['metadata'])
    
    return {
        'platform': platform,
        'sender_id': sender_id,
        'sender_type': sender_type,
        'message_text': message_text,
        'message_format': message_format,
        'media_url': media_url,
        'media_metadata': media_metadata,
        'timestamp': timestamp,
        'metadata': metadata,
        'processed_by_ai': message_data.get('processed_by_ai', False),
        'ai_session_id': message_data.get('ai_session_id'),
        'conversation_id': message_data.get('conversation_id'),
        'merchant_id': message_data.get('merchant_id'),
        'store_id': message_data.get('store_id'),
        'message_direction': message_data.get('message_direction', 'inbound'),
        'message_status': message_data.get('message_status', 'received'),
        'priority': message_data.get('priority', 'normal'),
        'labels': message_data.get('labels', []),
        'comments': message_data.get('comments'),
        'sentiment_score': message_data.get('sentiment_score'),
        'language': message_data.get('language', 'en')
    }