from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.cached_post import CachedPost


class CachedPostsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_x_post_id(self, x_post_id: str) -> CachedPost | None:
        result = await self.session.execute(select(CachedPost).where(CachedPost.x_post_id == x_post_id))
        return result.scalar_one_or_none()

    async def add(self, entity: CachedPost) -> CachedPost:
        self.session.add(entity)
        await self.session.flush()
        return entity

