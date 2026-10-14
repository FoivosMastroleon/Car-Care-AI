from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from src.crud import stats as stats_crud
from src.models.maintenance_rule import RuleScope
from src.models.user import RoleEnum
from src.schemas.stats_schema import AdminStatsSchema, UsersByRoleSchema


def get_admin_stats(db: Session) -> AdminStatsSchema:
    now = datetime.now(timezone.utc)
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    by_role = stats_crud.count_users_by_role(db)

    return AdminStatsSchema(
        total_users=stats_crud.count_users(db),
        new_users_last_30_days=stats_crud.count_users_since(db, now - timedelta(days=30)),
        users_by_role=UsersByRoleSchema(
            owner=by_role.get(RoleEnum.owner, 0),
            mechanic=by_role.get(RoleEnum.mechanic, 0),
            admin=by_role.get(RoleEnum.admin, 0),
        ),
        total_vehicles=stats_crud.count_vehicles(db),
        total_maintenance_records=stats_crud.count_maintenance_records(db),
        total_expenses=stats_crud.count_expenses(db),
        total_expense_amount=Decimal(stats_crud.sum_expense_amount(db)).quantize(Decimal("0.01")),
        system_rules=stats_crud.count_rules_by_scope(db, RuleScope.system),
        custom_rules=stats_crud.count_rules_by_scope(db, RuleScope.custom),
        total_conversations=stats_crud.count_conversations(db),
        ai_messages_today=stats_crud.count_user_messages_since(db, start_of_day),
    )
