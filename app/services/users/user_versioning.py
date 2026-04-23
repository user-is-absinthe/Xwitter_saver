from __future__ import annotations

from aiogram.types import User
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tg_user_version import TgUserVersion
from app.repositories.tg_user_versions import TgUserVersionsRepository
from app.utils.time import utcnow


class UserVersioningService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = TgUserVersionsRepository(session)

    async def touch_user(self, user: User) -> TgUserVersion:
        now = utcnow()
        current = await self.repo.get_active_by_user_id(user.id)
        new_values = (user.first_name, user.last_name, user.username)
        if current is None:
            entity = TgUserVersion(
                tg_user_id=user.id,
                first_name=user.first_name,
                last_name=user.last_name,
                username=user.username,
                active=True,
                valid_from=now,
                lastupdated=now,
                created_at=now,
            )
            return await self.repo.add(entity)

        old_values = (current.first_name, current.last_name, current.username)
        if old_values == new_values:
            current.lastupdated = now
            await self.session.flush()
            return current

        current.active = False
        current.valid_to = now
        current.lastupdated = now
        await self.session.flush()
        entity = TgUserVersion(
            tg_user_id=user.id,
            first_name=user.first_name,
            last_name=user.last_name,
            username=user.username,
            active=True,
            valid_from=now,
            lastupdated=now,
            created_at=now,
        )
        return await self.repo.add(entity)
