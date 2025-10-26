# Streams App

Handles live audio streams (podcasts), stream configuration, statistics, and participant management.

## Main Features
- Stream creation and management (host/listener roles)
- Real-time statistics and configuration for each stream
- WebSocket integration for live audio and events
- Participant tracking and moderation

## Structure
- `models.py`: Stream, StreamConfig, StreamStats, Participant
- `views.py`: API endpoints for stream lifecycle and configuration
- `consumers.py`: Django Channels consumers for WebSocket audio and events
- `signals.py`: Stream-related signals and statistics updates
