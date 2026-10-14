from decimal import Decimal

from src.schemas.base_schema import CamelModel


class UsersByRoleSchema(CamelModel):
    owner: int
    mechanic: int
    admin: int


class AdminStatsSchema(CamelModel):
    total_users: int
    new_users_last_30_days: int
    users_by_role: UsersByRoleSchema
    total_vehicles: int
    total_maintenance_records: int
    total_expenses: int
    total_expense_amount: Decimal
    system_rules: int
    custom_rules: int
    total_conversations: int
    ai_messages_today: int
