from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.limits import rate_limit_user
from app.api.schemas import AssistantChatRequest, AssistantChatResponse
from app.core import config
from app.db.models import User
from app.db.session import get_db
from app.services import assistant

router = APIRouter(prefix="/api/v1/assistant", tags=["assistant"])


@router.post(
    "/chat",
    response_model=AssistantChatResponse,
    dependencies=[Depends(rate_limit_user("assistant", *config.ASSISTANT_LIMIT))],
)
def chat(
    body: AssistantChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssistantChatResponse:
    if not config.GEMINI_API_KEY:
        raise HTTPException(
            503,
            "Gemini is not configured. Add GEMINI_API_KEY to your local .env file.",
        )

    context = assistant.build_account_context(db, user)
    try:
        return assistant.generate_reply(body, context)
    except assistant.AssistantConfigurationError as exc:
        raise HTTPException(503, "Gemini is not configured.") from exc
    except assistant.AssistantProviderError as exc:
        raise HTTPException(
            502,
            "Gemini could not complete the request. Check the API key, model, and quota.",
        ) from exc
    except assistant.AssistantOutputError as exc:
        raise HTTPException(
            502,
            "Gemini returned an invalid suggestion. Please try again.",
        ) from exc
