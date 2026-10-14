from google import genai

from src.config import settings
from src.models.conversation import ChatMessage, MessageRole
from src.utils.app_error import ServiceUnavailableError

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        if not settings.GEMINI_API_KEY:
            raise ServiceUnavailableError("The AI assistant is not configured")
        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


def _to_turn(message: ChatMessage) -> dict:
    turn_type = "user_input" if message.role == MessageRole.user else "model_output"
    return {"type": turn_type, "content": [{"type": "text", "text": message.content}]}


def generate_reply(system_instruction: str, history: list[ChatMessage]) -> str:
    client = _get_client()
    try:
        interaction = client.interactions.create(
            model=settings.GEMINI_MODEL,
            system_instruction=system_instruction,
            input=[_to_turn(message) for message in history],
            store=False,
            generation_config={"thinking_level": "minimal"},
        )
    except Exception as e:
        if getattr(e, "status_code", None) == 429:
            raise ServiceUnavailableError("The AI assistant has reached its usage limit. Try again later") from e
        raise ServiceUnavailableError("The AI assistant is currently unavailable") from e

    reply = interaction.output_text
    if not reply:
        raise ServiceUnavailableError("The AI assistant returned an empty response")
    return reply
