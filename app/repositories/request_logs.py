from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.request_log import RequestLog


class RequestLogsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, entity: RequestLog) -> RequestLog:
        self.session.add(entity)
        await self.session.flush()
        return entity
