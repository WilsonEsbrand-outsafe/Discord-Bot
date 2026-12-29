"""12/29 규완님: 1408836309971243251 서버는 농사 상점 스레드를 자동으로 열지 않고, 1437279939270410281 채팅방의 상점 스레드는 지운다."""
import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import services.economy_db as edb

edb.DB_PATH = Path(tempfile.mkdtemp()) / "tshopoff.sqlite3"

import discord  # noqa: E402
import cogs.farm as C  # noqa: E402

G, CH = 1408836309971243251, 1437279939270410281
ME = 777


def _thread(tid, parent, name="농사 상점", owner=ME):
    th = MagicMock(spec=discord.Thread, id=tid, parent_id=parent.id, owner_id=owner)
    th.name, th.parent = name, parent
    th.delete = AsyncMock()
    return th


def test_shop_off_deletes_and_never_recreates():
    async def flow():
        bot = MagicMock()
        cog = C.Farm(bot)
        chat = MagicMock(spec=discord.TextChannel, id=CH)
        chat.is_news = MagicMock(return_value=False)
        other = MagicMock(spec=discord.TextChannel, id=999)
        rec = _thread(5001, chat)
        old = _thread(5002, chat)                           # 보관된 옛 상점
        user_th = _thread(5003, chat, name="잡담", owner=1)  # 다른 스레드는 그대로
        elsewhere = _thread(5004, other)
        chat.threads = [rec, user_th]

        async def archived(limit=None):
            for t in (old,):
                yield t
        chat.archived_threads = archived
        guild = MagicMock(id=G, me=MagicMock(id=ME))
        guild.get_thread = MagicMock(return_value=rec)
        guild.get_channel = MagicMock(return_value=chat)
        await cog.db.set_shop_thread(G, rec.id, 1, 1)
        C.SHOPS[G], C.SHOP_MSGS[G] = rec.id, (1, 1)
        bot.guilds = [guild]
        await C.Farm.shop_loop.coro(cog)
        assert rec.delete.await_count == 1 and old.delete.await_count == 1
        assert user_th.delete.await_count == 0 and elsewhere.delete.await_count == 0
        assert G not in C.SHOPS and G not in await cog.db.shop_threads()
        assert await cog.ensure_shop(guild) is None   # 다시 만들지 않는다
        await C.Farm.shop_loop.coro(cog)              # 다음 바퀴엔 아무것도 안 한다
        assert rec.delete.await_count == 1
    asyncio.run(flow())


def test_lobby_news_off():
    """12/29 '대선관련도 없애': 같은 서버는 대선 뉴스 스레드를 지우고 다시 만들지 · 올리지 않는다."""
    import cogs.lobby as LC

    async def flow():
        bot = MagicMock()
        cog = LC.Lobby(bot)
        chat = MagicMock(spec=discord.TextChannel, id=CH)
        chat.is_news = MagicMock(return_value=False)
        rec = _thread(6001, chat, name="대선 뉴스")
        mine = _thread(6002, chat, name="잡담", owner=1)
        chat.threads = [rec, mine]

        async def archived(limit=None):
            if False:
                yield None
        chat.archived_threads = archived
        guild = MagicMock(id=G, me=MagicMock(id=ME))
        guild.get_thread = MagicMock(return_value=rec)
        guild.get_channel = MagicMock(return_value=chat)
        cog.threads[G] = rec.id
        await cog.clear_news(guild)
        assert rec.delete.await_count == 1 and mine.delete.await_count == 0 and G not in cog.threads
        assert await cog.news_thread(guild) is None
    asyncio.run(flow())
