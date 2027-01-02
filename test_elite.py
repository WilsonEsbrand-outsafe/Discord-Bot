# test_elite.py — 2.5 명문 구단(스쿼드 B) · 시설 · 꾸미기 · 송금 조건 · 점검 보상 상자 · 단계 배포
# 실행: venv/Scripts/python.exe test_elite.py
import asyncio
import random
import sqlite3
import tempfile
import time
from pathlib import Path

import services.club_db as cdb
import services.economy_db as edb
import services.player_market_db as pmdb

TMP = Path(tempfile.mkdtemp()) / "t.sqlite3"
edb.DB_PATH = cdb.DB_PATH = pmdb.DB_PATH = TMP

import release  # noqa: E402

D = 86400
A, B, V = 1, 2, 3   # 새 유저 둘 · 2.5 전부터 있던 유저


def sql(q, *a):
    con = sqlite3.connect(TMP)
    rows = con.execute(q, a).fetchall()
    con.commit(); con.close()
    return rows


async def _flow():
    now = int(time.time())
    con = sqlite3.connect(TMP)
    con.execute("CREATE TABLE wallets (user_id INTEGER PRIMARY KEY, balance INTEGER NOT NULL DEFAULT 0)")
    con.execute("INSERT INTO wallets VALUES (?, 0)", (V,))
    con.commit(); con.close()
    db, pm, clubs = edb.EconomyDB(), pmdb.PlayerMarketDB(), cdb.ClubDB()
    for u in (A, B):
        await clubs.create_club(u, f"FC{u}", now)
        await db.claim_daily(u, 0, now)

    # 명문 구단: 선수는 언제 만들어도 같다 · 10개
    t1, t2 = cdb.elite_team("royal"), cdb.elite_team("royal")
    assert t1["lineup"] == t2["lineup"] and len(t1["lineup"]) == 11 and t1["rating"] > 70
    assert len(await clubs.elite_list()) == 10
    price = cdb.ELITE_SIZES["미드"][0]
    assert (await clubs.buy_elite(A, "ideal", now))["reason"] == "balance"
    await db.add_balance(A, price * 3)
    r = await clubs.buy_elite(A, "ideal", now)
    assert r["ok"] and r["cost"] == price and r["prev_owner"] is None
    assert (await clubs.buy_elite(A, "ruhr", now))["reason"] == "one"      # 한 사람 한 구단
    assert (await clubs.buy_elite(A, "ideal", now))["reason"] == "mine"
    # B 가 1.5배로 빼앗는다 → 돈은 A 에게
    await db.add_balance(B, price * 2)
    a_bal = await db.get_balance(A)
    r = await clubs.buy_elite(B, "ideal", now)
    assert r["ok"] and r["cost"] == price * 3 // 2 and r["prev_owner"] == A
    assert await db.get_balance(A) == a_bal + price * 3 // 2
    c = next(x for x in await clubs.elite_list() if x["key"] == "ideal")
    assert c["owner_id"] == B and c["cost"] == round(price * 1.5 * 1.5)

    # 하루 수입: 산 날은 없고 다음 날부터 지난 날만큼
    assert await clubs.settle_elite_income(now) == []
    b_bal = await db.get_balance(B)
    paid = await clubs.settle_elite_income(now + 2 * D)
    assert paid == [{"owner_id": B, "key": "ideal", "days": 2, "amount": 2 * cdb.ELITE_SIZES["미드"][1]}]
    assert await db.get_balance(B) == b_bal + paid[0]["amount"]
    assert await clubs.settle_elite_income(now + 2 * D) == []

    # 스쿼드 B: 고르면 경기 팀이 명문 구단 · 빼앗기면 자동으로 A
    assert (await clubs.set_squad(A, True))["reason"] == "no_elite"
    assert (await clubs.set_squad(B, True))["ok"]
    m = await clubs.match_team(B)
    assert m["squad"] == "B" and m["name"] == "암스테르담 아이디얼" and m["filled"] == 11
    assert (await clubs.match_team(A))["name"] == "FC1"
    await db.add_balance(A, price * 10)
    await clubs.buy_elite(A, "ideal", now)
    assert (await clubs.match_team(B))["name"] == "FC2"
    # 2.10.1 혼자 매각: 낸 돈의 70% · 주인 없음 · 가격은 기본 가격 · 스쿼드 B 였으면 A 로
    assert (await clubs.sell_elite(B))["reason"] == "none"
    assert (await clubs.set_squad(A, True))["ok"]
    paid_a = next(x for x in await clubs.elite_list() if x["key"] == "ideal")["price"]
    a_bal = await db.get_balance(A)
    r = await clubs.sell_elite(A)
    assert r["ok"] and r["pay"] == int(paid_a * 0.7) and await db.get_balance(A) == a_bal + r["pay"]
    c = next(x for x in await clubs.elite_list() if x["key"] == "ideal")
    assert c["owner_id"] is None and c["cost"] == price
    assert (await clubs.match_team(A))["name"] == "FC1"
    assert await clubs.settle_elite_income(now + 5 * D) == []

    # 시설: 레벨마다 비용 · 최대 5 · 효과
    await db.set_balance(A, 0)
    assert (await clubs.upgrade_facility(A, "youth"))["reason"] == "balance"
    await db.add_balance(A, sum(cdb.FACILITY_COSTS))
    for lv in range(1, 6):
        assert (await clubs.upgrade_facility(A, "youth"))["level"] == lv
    assert (await clubs.upgrade_facility(A, "youth"))["reason"] == "max"
    assert await db.get_balance(A) == 0
    assert (await clubs.facilities(A))["youth"] == 5
    await db.add_balance(A, 10_000_000)
    info, _ = cdb.prospect_input("유스", "대한민국", "ST", 9, "1-1")

    class R(random.Random):
        def randint(self, a, b):
            return b if (a, b) == (75, 94) else a
    p = await clubs.create_prospect(A, info, now, rng=R())
    assert p["ok"] and p["pot"] == 99                                         # 94 + 유스 5
    # 경기장: 적중 상금 +4% / Lv
    await db.add_balance(B, cdb.FACILITY_COSTS[0])
    await clubs.upgrade_facility(B, "stadium")
    r = await clubs.record_official(B, A, 2, 0, now, 10_000, "W", 2.0)
    assert r["delta"] == 10_400

    # 꾸미기
    await db.set_balance(B, cdb.EMBLEM_PRICE)
    assert (await clubs.decorate(B, "emblem", "🦁"))["ok"]
    assert (await clubs.decorate(B, "emblem", "🦁"))["reason"] == "same"
    assert (await clubs.decorate(B, "stadium", "드림 아레나"))["reason"] == "balance"
    t = await clubs.get_team(B)
    assert t["emblem"] == "🦁" and t["stadium"] is None

    # 송금 조건: 새 유저만 · 기존 유저는 없음
    assert await db.transfer_locks(V) == []
    locks = {x["name"]: x for x in await db.transfer_locks(A)}
    assert locks["출석 7일"]["value"] == 1 and len(locks) == 4
    sql("UPDATE daily_claims SET total_days=7 WHERE user_id=?", A)
    sql("UPDATE club_official SET w=10 WHERE user_id=?", A)
    await db.mark_tutorial(A, now)
    for k, *_ in edb.ROOKIE_MISSIONS:
        sql("INSERT OR IGNORE INTO rookie_claims(user_id, mission, ts) VALUES(?, ?, 0)", A, k)
    assert await db.transfer_locks(A) == []

    # 쿠폰 → 상자 → 카드 하나
    t = edb.COUPONS["PATCH25"][1] - 86400   # 쿠폰 기한 안 (10/8까지)
    assert (await db.redeem_coupon(A, "patch25", t))["items"] == {"box": 1}
    assert (await db.redeem_coupon(A, "PATCH25", t))["reason"] == "used"
    r = await db.open_box(A, 1, rng=random.Random(3))
    item, qty = r["cards"][1]
    assert r["ok"] and sorted(k for k, _ in r["cards"]) == sorted(edb.BOX_REWARDS) and qty == 1
    inv = (await db.inventory(A))[0]
    assert inv.get("box", 0) == 0 and inv[item] >= qty
    assert (await db.open_box(A, 0))["reason"] == "none"

def test_flow():
    asyncio.run(_flow())


def test_release():
    T, other = release.TEST_GUILD, 1374213619793006704
    if release.RELEASE_TS is None:   # 공개 시각 미정: 테스트 서버만 · 점검 없음
        assert release.preview(T) and not release.preview(other) and not release.maintenance()
        ts = 2_000_000_000
        release.RELEASE_TS, release.MAINTENANCE = ts, (ts - 300, ts + 300)
    before, after = release.RELEASE_TS - 1000, release.RELEASE_TS + 1000
    assert release.preview(T, before) and not release.preview(other, before) and release.preview(other, after)
    new310 = set() if release.released_310(before) else release.PREVIEW_310   # 3.1.0 새 명령어는 공개 전까지 다른 서버에서 빠진다
    new360 = release.PREVIEW_360   # 3.6.0 새 명령어 (/2군) 는 RELEASE_360_TS 전까지 다른 서버에서 빠진다
    new360 = new360 | release.PREVIEW_371 | release.PREVIEW_372 | {"tts"}   # /tts 는 TTS_GUILDS 밖에서 빠진다 · 3.7.1 /봇구단 · 3.7.2 /원석 도 공개 전엔 빠진다
    assert release.hidden_commands(other, before) - new360 == release.PREVIEW_ONLY | new310
    assert release.hidden_commands(other, after) - release.PREVIEW_310 - new360 == release.LEGACY_ONLY
    assert release.hidden_commands(T, before) == release.LEGACY_ONLY | release.LEGACY_2101 | release.LEGACY_311   # 없어지는 명령어는 테스트 서버부터
    # 3.1.1: /구단 으로 합친 명령어는 테스트 서버에서 먼저 빠지고, RELEASE_311_TS 전까지 다른 서버엔 남는다
    if release.RELEASE_311_TS is None:
        assert release.LEGACY_311 <= release.hidden_commands(T) and not release.LEGACY_311 & release.hidden_commands(other)
    else:
        assert release.LEGACY_311 <= release.hidden_commands(other, release.RELEASE_311_TS)
    # 2.10.1: 공개 전엔 다른 서버에 예전 명령어가 남고, RELEASE_2101_TS 뒤엔 모든 서버에서 빠진다
    if release.RELEASE_2101_TS is None:
        assert release.preview_2101(T) and not release.preview_2101(other)
        assert not release.LEGACY_2101 & release.hidden_commands(other, after)
    else:
        t = release.RELEASE_2101_TS
        assert not release.preview_2101(other, t - 1) and release.preview_2101(other, t)
        assert release.LEGACY_2101 <= release.hidden_commands(other, t)
    start, end = release.MAINTENANCE   # 점검 창 (2.82: 공개 시각과 따로 — 2.8 공개 뒤 짧은 점검)
    assert start < end
    assert release.maintenance(start) and release.maintenance(end - 1)
    assert not release.maintenance(start - 1) and not release.maintenance(end)


if __name__ == "__main__":
    test_flow()
    test_release()
    print("OK: elite")
