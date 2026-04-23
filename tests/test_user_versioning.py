from aiogram.types import User
from sqlalchemy import select

from app.models.tg_user_version import TgUserVersion
from app.services.users.user_versioning import UserVersioningService


async def test_user_version_rotation(session_factory) -> None:
    async with session_factory() as session:
        service = UserVersioningService(session)
        first = User(id=1, is_bot=False, first_name="Alice", last_name=None, username="alice")
        second = User(id=1, is_bot=False, first_name="Alice", last_name=None, username="alice_new")

        initial = await service.touch_user(first)
        await session.commit()
        rotated = await service.touch_user(second)
        await session.commit()

        rows = (await session.execute(select(TgUserVersion).where(TgUserVersion.tg_user_id == 1))).scalars().all()
        assert initial.id != rotated.id
        assert len(rows) == 2
        assert sum(1 for row in rows if row.active) == 1
        assert any(row.username == "alice" and row.active is False for row in rows)
        assert any(row.username == "alice_new" and row.active is True for row in rows)

