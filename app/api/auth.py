from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.database.repositories.users import UserRepository
from app.database.repositories.sessions import SessionRepository
from app.schemas.auth import (
    LoginRequest, RegisterRequest, TokenResponse,
    RefreshTokenRequest, UserSession
)
from app.core.security import (
    verify_password, get_password_hash,
    create_access_token, create_refresh_token, verify_token
)
from app.core.config import settings
from fastapi_sso.sso.github import GithubSSO

router = APIRouter(prefix="/auth", tags=["authentication"])

# GitHub OAuth
github_sso = GithubSSO(
    client_id=settings.GITHUB_CLIENT_ID,
    client_secret=settings.GITHUB_CLIENT_SECRET,
    redirect_uri="http://localhost:8000/auth/github/callback"
)


@router.get("/github/login")
async def github_login():
    return await github_sso.get_login_redirect()


@router.get("/github/callback")
async def github_callback(request: Request, db: Session = Depends(get_db)):
    user = await github_sso.verify_and_process(request)

    user_repo = UserRepository(db)
    session_repo = SessionRepository(db)

    # Ищем пользователя по GitHub ID или email
    db_user = user_repo.get_by_github_id(user.id) or user_repo.get_by_email(user.email)

    if not db_user:
        # Создаем нового пользователя
        db_user = user_repo.create_from_github(
            github_id=user.id,
            name=user.display_name or user.email.split('@')[0],
            email=user.email,
            avatar_url=user.picture
        )

    # Создаем токены
    access_token = create_access_token(data={"sub": str(db_user.id)})
    refresh_token = create_refresh_token(data={"sub": str(db_user.id)})

    # Сохраняем сессию
    user_agent = request.headers.get("user-agent")
    session_repo.create_session(
        user_id=db_user.id,
        refresh_token=refresh_token,
        user_agent=user_agent
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )


@router.post("/register", response_model=TokenResponse)
def register(
        register_data: RegisterRequest,
        request: Request,
        db: Session = Depends(get_db)
):
    user_repo = UserRepository(db)
    session_repo = SessionRepository(db)

    # Проверяем, нет ли уже пользователя с таким email
    if user_repo.get_by_email(register_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Создаем пользователя
    db_user = user_repo.create(
        name=register_data.name,
        email=register_data.email,
        hashed_password=get_password_hash(register_data.password)
    )

    # Создаем токены
    access_token = create_access_token(data={"sub": str(db_user.id)})
    refresh_token = create_refresh_token(data={"sub": str(db_user.id)})

    # Сохраняем сессию
    user_agent = request.headers.get("user-agent")
    session_repo.create_session(
        user_id=db_user.id,
        refresh_token=refresh_token,
        user_agent=user_agent
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )


@router.post("/login", response_model=TokenResponse)
def login(
        login_data: LoginRequest,
        request: Request,
        db: Session = Depends(get_db)
):
    user_repo = UserRepository(db)
    session_repo = SessionRepository(db)

    user = user_repo.get_by_email(login_data.email)
    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    # Создаем токены
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})

    # Сохраняем сессию
    user_agent = request.headers.get("user-agent")
    session_repo.create_session(
        user_id=user.id,
        refresh_token=refresh_token,
        user_agent=user_agent
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(
        refresh_data: RefreshTokenRequest,
        request: Request,
        db: Session = Depends(get_db)
):
    session_repo = SessionRepository(db)
    user_repo = UserRepository(db)

    # Проверяем refresh token
    payload = verify_token(refresh_data.refresh_token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )

    user_id = int(payload.get("sub"))

    # Проверяем сессию в БД
    session = session_repo.get_active_session(refresh_data.refresh_token)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session not found"
        )

    # Создаем новые токены
    access_token = create_access_token(data={"sub": str(user_id)})
    refresh_token = create_refresh_token(data={"sub": str(user_id)})

    # Обновляем сессию
    user_agent = request.headers.get("user-agent")
    session_repo.update_session(
        old_refresh_token=refresh_data.refresh_token,
        new_refresh_token=refresh_token,
        user_agent=user_agent
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )


@router.post("/logout")
def logout(
        refresh_data: RefreshTokenRequest,
        db: Session = Depends(get_db)
):
    session_repo = SessionRepository(db)
    session_repo.deactivate_session(refresh_data.refresh_token)

    return {"message": "Successfully logged out"}


@router.get("/sessions", response_model=list[UserSession])
def get_my_sessions(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    session_repo = SessionRepository(db)
    sessions = session_repo.get_user_sessions(current_user.id)
    return sessions