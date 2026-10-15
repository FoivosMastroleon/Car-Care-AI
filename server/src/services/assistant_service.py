from uuid import UUID
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from src.config import settings
from src.crud import conversation as conversation_crud
from src.crud import expense as expense_crud
from src.crud import maintenance_record as maintenance_record_crud
from src.models.conversation import Conversation, ChatMessage, MessageRole
from src.models.user import User
from src.models.vehicle import Vehicle
from src.schemas.conversation_schema import ConversationCreateSchema, ChatMessageCreateSchema
from src.schemas.maintenance_status_schema import MaintenanceStatusSchema
from src.schemas.pagination_schema import PaginationParams, build_page
from src.services import maintenance_status_service, vehicle_service
from src.utils import gemini_client
from src.utils.app_error import NotFoundError, TooManyRequestsError

MAX_HISTORY_MESSAGES = 20
RECENT_RECORDS_LIMIT = 10
TITLE_LENGTH = 60

BASE_INSTRUCTION = (
    "You are CarCare AI, a car maintenance assistant inside a vehicle maintenance app.\n"
    "Only help with car topics: maintenance, repairs, warning lights, running costs and driving. "
    "Politely refuse anything else.\n"
    "Reply in the language the user writes in. Keep answers short and practical.\n"
    "For safety-critical problems (brakes, steering, tyres, a red warning light) tell the user to stop driving and see a mechanic.\n"
    "Never invent service history or costs. If the data you were given does not contain something, say so."
)


def _get_conversation_with_access(db: Session, conversation_id: UUID, current_user: User) -> Conversation:
    conversation = conversation_crud.find_conversation_by_id(db, conversation_id)
    if not conversation or conversation.user_id != current_user.id:
        raise NotFoundError("Conversation not found")
    return conversation


def _check_daily_limit(db: Session, current_user: User) -> None:
    start_of_day = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    sent_today = conversation_crud.count_user_messages_since(db, current_user.id, start_of_day)
    if sent_today >= settings.AI_DAILY_MESSAGE_LIMIT:
        raise TooManyRequestsError(f"Daily limit of {settings.AI_DAILY_MESSAGE_LIMIT} AI messages reached. Try again tomorrow")


def _make_title(message: str) -> str:
    if len(message) <= TITLE_LENGTH:
        return message
    return message[:TITLE_LENGTH].rsplit(" ", 1)[0] + "..."


def _format_status(status: MaintenanceStatusSchema) -> str:
    line = f"- {status.rule_name}: {status.status.value}"
    if status.remaining_km is not None:
        line += f", {status.remaining_km} km remaining"
    if status.remaining_days is not None:
        line += f", {status.remaining_days} days remaining"
    if status.last_service_date is not None:
        line += f", last done {status.last_service_date.isoformat()}"
    return line


def _build_vehicle_context(db: Session, vehicle: Vehicle, current_user: User) -> str:
    lines = [
        "The user is asking about their vehicle. Use this data from the app:",
        f"Vehicle: {vehicle.year} {vehicle.make} {vehicle.model}, fuel: {vehicle.fuel_type}, current mileage: {vehicle.mileage} km.",
        "",
        "Maintenance status:",
    ]
    statuses = maintenance_status_service.get_maintenance_status_for_vehicle(db, vehicle.id, current_user)
    lines += [_format_status(status) for status in statuses] or ["- no maintenance rules"]

    lines += ["", f"Last {RECENT_RECORDS_LIMIT} service records:"]
    records, _ = maintenance_record_crud.find_maintenance_records_page_by_vehicle(db, vehicle.id, PaginationParams(page=1, page_size=RECENT_RECORDS_LIMIT))
    lines += [
        f"- {record.service_date.isoformat()}: {record.title} at {record.mileage_at_service} km"
        + (f", cost {record.cost}" if record.cost is not None else "")
        for record in records
    ] or ["- no service records"]

    year = date.today().year
    totals: dict[str, Decimal] = {}
    for expense in expense_crud.find_expenses_by_vehicle(db, vehicle.id):
        if expense.date.year == year:
            totals[expense.category.value] = totals.get(expense.category.value, Decimal("0")) + expense.amount
    lines += ["", f"Expenses in {year} by category:"]
    lines += [f"- {category}: {total}" for category, total in totals.items()] or ["- no expenses"]

    return "\n".join(lines)


def _build_system_instruction(db: Session, vehicle: Vehicle | None, current_user: User) -> str:
    today = f"Today is {date.today().isoformat()}."
    if vehicle is None:
        return f"{BASE_INSTRUCTION}\n{today}\nThe user has not selected a vehicle, so give general advice."
    return f"{BASE_INSTRUCTION}\n{today}\n\n{_build_vehicle_context(db, vehicle, current_user)}"


def _ask(db: Session, vehicle: Vehicle | None, history: list[ChatMessage], question: str, current_user: User) -> tuple[ChatMessage, ChatMessage]:
    _check_daily_limit(db, current_user)

    user_message = ChatMessage(role=MessageRole.user, content=question, created_at=datetime.now(timezone.utc))
    system_instruction = _build_system_instruction(db, vehicle, current_user)
    reply = gemini_client.generate_reply(system_instruction, [*history, user_message])
    assistant_message = ChatMessage(role=MessageRole.assistant, content=reply, created_at=datetime.now(timezone.utc))

    return user_message, assistant_message


def _delete_expired_conversations(db: Session) -> None:
    # Run whenever the chat is used, so old conversations disappear without a scheduled job.
    before = datetime.now(timezone.utc) - timedelta(days=settings.CHAT_RETENTION_DAYS)
    conversation_crud.delete_conversations_updated_before(db, before)


def start_conversation(db: Session, data: ConversationCreateSchema, current_user: User) -> Conversation:
    vehicle = vehicle_service.get_vehicle(db, data.vehicle_id, current_user) if data.vehicle_id else None
    user_message, assistant_message = _ask(db, vehicle, [], data.message, current_user)

    _delete_expired_conversations(db)
    conversation = Conversation(
        user_id=current_user.id,
        vehicle_id=vehicle.id if vehicle else None,
        title=_make_title(data.message),
    )
    conversation.messages.extend([user_message, assistant_message])
    return conversation_crud.create_conversation(db, conversation)


def send_message(db: Session, conversation_id: UUID, data: ChatMessageCreateSchema, current_user: User) -> tuple[ChatMessage, ChatMessage]:
    conversation = _get_conversation_with_access(db, conversation_id, current_user)
    history = conversation.messages[-MAX_HISTORY_MESSAGES:]
    user_message, assistant_message = _ask(db, conversation.vehicle, history, data.message, current_user)

    conversation.messages.extend([user_message, assistant_message])
    conversation.updated_at = datetime.now(timezone.utc)
    conversation_crud.update_conversation(db, conversation)
    return user_message, assistant_message


def get_conversations_page(db: Session, current_user: User, pagination: PaginationParams, vehicle_id: UUID | None = None) -> dict:
    _delete_expired_conversations(db)
    conversations, total = conversation_crud.find_conversations_page_by_user(db, current_user.id, pagination, vehicle_id)
    return build_page(conversations, total, pagination)


def get_conversation(db: Session, conversation_id: UUID, current_user: User) -> Conversation:
    return _get_conversation_with_access(db, conversation_id, current_user)


def delete_all_conversations(db: Session, current_user: User) -> int:
    return conversation_crud.delete_conversations_by_user(db, current_user.id)


def delete_conversation(db: Session, conversation_id: UUID, current_user: User) -> None:
    conversation = _get_conversation_with_access(db, conversation_id, current_user)
    conversation_crud.delete_conversation(db, conversation)
