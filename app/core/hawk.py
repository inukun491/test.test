from typing import Optional

from hawk_python_sdk import Hawk

from app.core.config import settings

_hawk: Optional[Hawk] = None

def init_hawk() -> Optional[Hawk]:
    global _hawk
    if not settings.HAWK_TOKEN:
        _hawk = None
        return None

    if settings.HAWK_COLLECTOR_ENDPOINT:
        _hawk = Hawk(
            {
                "token": settings.HAWK_TOKEN,
                "collector_endpoint": settings.HAWK_COLLECTOR_ENDPOINT,
            }
        )
    else:
        _hawk = Hawk(settings.HAWK_TOKEN)

    return _hawk

def get_hawk() -> Optional[Hawk]:
    return _hawk
