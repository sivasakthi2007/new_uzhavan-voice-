"""Audit trail helper for critical business mutations."""
import json
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.entities import AuditLog, User


def record_audit_log(
    db: Session,
    entity_type: str,
    entity_id: int,
    action: str,
    actor: User,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    """Append an immutable business audit record in the current transaction."""
    db.add(
        AuditLog(
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            actor_user_id=actor.id,
            actor_role=actor.role,
            actor_name=actor.full_name,
            details_json=json.dumps(details or {}, ensure_ascii=False),
        )
    )
