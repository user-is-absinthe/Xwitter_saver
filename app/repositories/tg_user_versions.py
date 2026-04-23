from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tg_user_version import TgUserVersion


class TgUserVersionsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_active_by_user_id(self, tg_user_id: int) -> TgUserVersion | None:
        stmt = select(TgUserVersion).where(
            TgUserVersion.tg_user_id == tg_user_id,
            TgUserVersion.active.is_(True),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def add(self, entity: TgUserVersion) -> TgUserVersion:
        self.session.add(entity)
        await self.session.flush()
        return entity

