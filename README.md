# MySound Backend

MySound is a Django-based live podcast social network. The backend is organized into several apps, each responsible for a core feature of the platform. This project is ready for deployment or further development, with clean code and clear documentation.

---

## 📦 Backend Structure

- **apps/users/**: User management, authentication, and profiles.
- **apps/streams/**: Live audio streams and podcast sessions.
- **apps/chat/**: Real-time chat for live sessions.
- **audio_capture/**: Audio device capture and processing.

Each app contains its own README file with details about its purpose, features, and code structure:

- [`apps/users/README.md`](apps/users/README.md)
- [`apps/streams/README.md`](apps/streams/README.md)
- [`apps/chat/README.md`](apps/chat/README.md)
- [`audio_capture/README.md`](audio_capture/README.md)

---

## 🎙️ Platform Features

- **Live Podcasts:** Users can create and broadcast live podcasts, while others listen and participate as audience members.
- **User Profiles:** Each user has a customizable profile with sections for gallery, podcasts, and activity.
- **Streams:** Streams are live audio rooms with host/listener roles and real-time statistics.
- **Live Chat:** Each stream includes a chat for instant interaction between participants.
- **Moderation:** Ban system and audit logs to keep the community safe.
- **Audio Capture & Processing:** The backend includes audio processing to improve transmission quality and adapt to WebRTC requirements.
- **REST API & WebSocket:** All functionality is exposed via REST endpoints and WebSocket channels for real-time communication.

---

## ⚙️ Technologies Used

- **Framework:** Django, Django REST Framework, Django Channels
- **Database:** PostgreSQL
- **Real-Time:** Channels, Redis, WebSockets
- **Audio:** NumPy, SciPy, soundfile
- **Authentication:** JWT, API Keys
- **Testing:** Pytest, pytest-django, pytest-asyncio
- **Deployment:** Docker, Gunicorn, Nginx

---

## ⚡ Setup Instructions

1. **Clone the repository:**
   ```sh
   git clone https://github.com/yourusername/mysound-backend.git
   cd mysound-backend
   ```

2. **Create and activate a Python virtual environment:**
   ```sh
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```sh
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   - Copy `.env.local.example` to `.env` and fill in your secrets and database info.
     ```sh
     cp .env.local.example .env
     # Edit .env with your preferred editor
     ```

5. **Make sure PostgreSQL and Redis are running and accessible with the credentials provided in your `.env` file.**

6. **Apply database migrations:**
   ```sh
   python manage.py migrate
   ```

7. **Create a superuser (for admin access):**
   ```sh
   python manage.py createsuperuser
   ```

8. **(Optional) Populate the database with sample data:**
   ```sh
   python populate_db.py
   ```

9. **Run the development server:**
   ```sh
   python manage.py runserver
   ```

10. **(Optional) Run with Docker:**
    ```sh
    docker-compose up
    ```

11. **Run tests to verify installation:**
    ```sh
    pytest
    ```

For more details, see the individual app README files above.

---

## 🧪 Testing

Run all tests with:

```sh
pytest
```

All tests should pass after setup.

---

## 📚 Documentation

- Main backend documentation: this file
- App-level documentation: see each app's README
- Environment configuration: `.env.local.example` (in English)

---

## 📝 Notes

This backend is a proof of concept and is under development. It does not include a frontend, but is ready to integrate with any web or mobile client that supports WebSocket and REST.

---

## 📧 Contact

Developed by Bautista Torre Vanoni. 
For questions, suggestions, or collaboration, open an issue in the repository or contact me directly.

---

## License

See `LICENSE` for details.

