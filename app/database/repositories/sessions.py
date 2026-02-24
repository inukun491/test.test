from datetime import datetime, timedelta
from typing import List, Optional
from app.services.cache_service import cache_service
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class SessionRepository:
    def __init__(self, db=None):  # db is optional now since we use Redis
        self.db = db

    async def create_session(self, user_id: int, refresh_token: str, user_agent: str = None):
        session_data = {
            'user_id': user_id,
            'refresh_token': refresh_token,
            'user_agent': user_agent,
            'created_at': datetime.utcnow().isoformat(),
            'expires_at': (datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)).isoformat(),
            'is_active': True
        }

        success = await cache_service.set_session(refresh_token, session_data)
        if success:
            # Also update user's sessions list
            await self._update_user_sessions(user_id, session_data)
            logger.info(f"Created session in Redis for user {user_id}")

        return session_data if success else None

    async def get_active_session(self, refresh_token: str) -> Optional[dict]:
        session = await cache_service.get_session(refresh_token)
        if session and session.get('is_active'):
            # Check if session is not expired
            expires_at = datetime.fromisoformat(session['expires_at'])
            if expires_at > datetime.utcnow():
                logger.info(f"Retrieved active session from Redis for token: {refresh_token[:10]}...")
                return session
        return None

    async def get_user_sessions(self, user_id: int) -> List[dict]:
        sessions = await cache_service.get_user_sessions(user_id)
        active_sessions = []

        for session in sessions:
            if session.get('is_active'):
                expires_at = datetime.fromisoformat(session['expires_at'])
                if expires_at > datetime.utcnow():
                    active_sessions.append(session)

        logger.info(f"Retrieved {len(active_sessions)} active sessions from Redis for user {user_id}")
        return active_sessions

    async def deactivate_session(self, refresh_token: str) -> bool:
        session = await self.get_active_session(refresh_token)
        if session:
            session['is_active'] = False
            success = await cache_service.set_session(refresh_token, session)
            if success:
                await self._update_user_sessions(session['user_id'])
                logger.info(f"Deactivated session in Redis for token: {refresh_token[:10]}...")
            return success
        return False

    async def update_session(self, old_refresh_token: str, new_refresh_token: str, user_agent: str = None) -> bool:
        session = await self.get_active_session(old_refresh_token)
        if session:
            # Delete old session
            await cache_service.delete_session(old_refresh_token)

            # Create new session
            session['refresh_token'] = new_refresh_token
            session['user_agent'] = user_agent
            session['created_at'] = datetime.utcnow().isoformat()
            session['expires_at'] = (datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)).isoformat()

            success = await cache_service.set_session(new_refresh_token, session)
            if success:
                await self._update_user_sessions(session['user_id'])
                logger.info(f"Updated session in Redis from {old_refresh_token[:10]}... to {new_refresh_token[:10]}...")
            return success
        return False

    async def _update_user_sessions(self, user_id: int, new_session: dict = None):
        current_sessions = await cache_service.get_user_sessions(user_id)

        if new_session:
            # Add or update session in list
            session_found = False
            for i, session in enumerate(current_sessions):
                if session.get('refresh_token') == new_session.get('refresh_token'):
                    current_sessions[i] = new_session
                    session_found = True
                    break

            if not session_found:
                current_sessions.append(new_session)

        # Filter out expired sessions
        current_sessions = [s for s in current_sessions
                            if datetime.fromisoformat(s['expires_at']) > datetime.utcnow()]

        await cache_service.set_user_sessions(user_id, current_sessions)