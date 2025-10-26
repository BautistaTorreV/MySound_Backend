# Chat App

Provides real-time chat functionality for each live stream, including moderation and system notifications.

## Main Features
- Real-time messaging between stream participants
- System notifications for user join/leave/ban events
- Chat moderation and ban management

## Structure
- `models.py`: ChatRoom, ChatUser, ChatMessage, ChatBan
- `views.py`: API endpoints for chat management
- `signals.py`: Automatic system messages for chat events
- `consumers.py`: Django Channels consumers for chat WebSocket events
