# Users App

Manages user authentication, registration, profiles, bans, audit logs, API keys, and sessions.

## Main Features
- JWT authentication and registration endpoints
- Automatic profile creation and updates via Django signals
- User profile sections (gallery, podcasts, activity)
- Ban management and audit logging
- API key management for external integrations

## Structure
- `models.py`: User, UserProfile, Ban, AuditLog, APIKey, Session, ProfileSection
- `views.py`: API endpoints for user management and profile updates
- `signals.py`: Automatic profile and stream creation, audit logging
- `serializers.py`: Data validation and transformation for API endpoints
- `middleware.py`: Custom permission checks (e.g., ban status)
