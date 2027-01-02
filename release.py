# release.py — 단계 배포: 새 패치는 테스트 서버에 먼저, 다른 서버는 RELEASE_TS(정기점검)에 한꺼번에.
# 다음 패치 때: PREVIEW_ONLY(새 명령어) · LEGACY_ONLY(없어질 명령어) · RELEASE_TS 를 바꾼다.
# 지금: 3.1.0 — 10/23 16:30 KST 모든 서버 공개 (점검 16:30 ~ 16:35) · 2.10.1 — 10/22 10:00 KST (점검 10:00 ~ 10:05) · 2.9.1 은 10/21 14:15 KST · 2.8 은 2026-10-20 00:00 KST 공개 완료
#       (2.5 는 2026-10-02 00:00 · 2.6 은 2026-10-03 12:00 · 2.7 은 2026-10-12 17:00 KST 공개 완료)
import calendar  # RELEASE_TS = calendar.timegm((년, 월, 일, 시(UTC), 분, 0)) · None = 아직 테스트 서버에만
import contextvars
import time
from typing import Optional

TEST_GUILD = 757761125403066419   # 2026-11-11 부터 (그 전엔 1374213619793006704)
RELEASE_TS: Optional[int] = calendar.timegm((2026, 10, 19, 15, 0, 0))   # 2.8 공개: 2026-10-20 00:00 KST
MAINT_OPEN_END = calendar.timegm((2100, 1, 1, 0, 0, 0))   # 끝 시각을 정하지 않은 무기한 점검
MAINTENANCE = (calendar.timegm((2026, 11, 26, 3, 30, 0)), calendar.timegm((2026, 11, 26, 3, 40, 0)))   # 11/26 12:30 ~ 12:40 KST — 4.0.1 점검
# 3.7.4 점검은 11/04 14:10 ~ 14:15 KST 였다
# 3.7.2 점검은 11/03 09:20 ~ 10:05 KST 였다 (연장 → 3.7.3 공개하고 끝)
# 3.7.1 점검은 11/02 10:50 ~ 11:00 KST 였다
# 3.7.1 전 긴급 점검은 11/02 10:00 ~ 10:4x KST (무기한으로 걸었다가 3.7.1 배포 때 풀었다)
# 3.7.0 정기점검은 11/02 09:40 ~ 09:45 KST (00:40 ~ 00:45 UTC) 였다
# 3.6.0 정기점검은 10/29 13:25 ~ 13:30 KST (04:25 ~ 04:30 UTC) 였다
# (2.8 점검은 RELEASE_TS ± 600초였다. 공개를 다시 단계 배포할 땐 MAINTENANCE 를 RELEASE_TS 에 맞춘다)

PREVIEW_ONLY: set[str] = {"낚시", "낚시시세", "양궁", "던전", "오늘", "게임"}   # 공개 전엔 테스트 서버에만 보이는 명령어 (2.8 새 명령어는 만들 때마다 추가)
LEGACY_ONLY: set[str] = set()    # 공개 전까지만 다른 서버에 남는 명령어


def _now(now: Optional[float]) -> float:
    return time.time() if now is None else now


def released(now: Optional[float] = None) -> bool:
    return RELEASE_TS is not None and _now(now) >= RELEASE_TS


def preview(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    """이 서버에 새 패치가 적용됐나 (테스트 서버는 언제나)."""
    return guild_id == TEST_GUILD or released(now)


# 2.9.1 — 서버마다 나눌 수 있는 것(낚시 · 토토 화면 · 튜토리얼)은 테스트 서버에 먼저, 나눌 수 없는 것
# (일반 선수 나이 · 은퇴, 토토 무효 처리 — 모든 서버가 같이 쓰는 데이터)은 RELEASE_291_TS 부터 켠다. None = 아직
RELEASE_291_TS: Optional[int] = calendar.timegm((2026, 10, 21, 5, 15, 0))   # 2026-10-21 14:15 KST (점검 시작과 함께)


def released_291(now: Optional[float] = None) -> bool:
    return RELEASE_291_TS is not None and _now(now) >= RELEASE_291_TS


def preview_291(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_291(now)


# 2.10.1 — 테스트 서버 먼저. 서버마다 나눌 수 있는 것(던전 · 상점 · 화면 · 구단/유망주/명문 메뉴 · 낚시/내베팅 공개)은
# preview_2101(guild), 모든 서버가 같이 쓰는 것(이적시장 24시간 · 스폰서 재계약 중단)은 RELEASE_2101_TS 부터. None = 아직
RELEASE_2101_TS: Optional[int] = calendar.timegm((2026, 10, 22, 1, 0, 0))   # 2026-10-22 10:00 KST (점검 시작과 함께)
LEGACY_2101: set[str] = {"시장", "매각", "구단명변경", "구단꾸미기", "구단삭제", "유망주생성", "유망주은퇴", "유망주삭제",
                         "영구결번", "스폰서", "스폰서계약"}   # 2.10.1 로 없어지는 명령어 — 공개 전까지 다른 서버엔 남는다


def released_2101(now: Optional[float] = None) -> bool:
    return RELEASE_2101_TS is not None and _now(now) >= RELEASE_2101_TS


def preview_2101(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_2101(now)


# 2.10.2 — 테스트 서버 먼저. preview_2102(guild): 베팅 금액 입력 뒤 응답 고정(UFC 베팅 실패 수정). None = 아직
RELEASE_2102_TS: Optional[int] = calendar.timegm((2026, 10, 22, 4, 10, 0))   # 2026-10-22 13:10 KST 무점검 공개 (버그 수정)


def released_2102(now: Optional[float] = None) -> bool:
    return RELEASE_2102_TS is not None and _now(now) >= RELEASE_2102_TS


def preview_2102(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_2102(now)


# 3.1.0 — 테스트 서버 먼저. preview_310(guild): 명령어 화면에 키코(축구 봇 캐릭터) 디자인 — 로고 파랑 · 키코 푸터 · 한마디. None = 아직
RELEASE_310_TS: Optional[int] = calendar.timegm((2026, 10, 23, 7, 30, 0))   # 2026-10-23 16:30 KST (점검 시작과 함께)


def released_310(now: Optional[float] = None) -> bool:
    return RELEASE_310_TS is not None and _now(now) >= RELEASE_310_TS


def preview_310(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_310(now)


PREVIEW_310: set[str] = {"드리블"}   # 3.1.0 새 명령어 — 공개 전엔 테스트 서버에만 보인다
PREVIEW_360: set[str] = {"2군", "유스경기"}     # 3.6.0 새 명령어 — 공개 전엔 테스트 서버에만 보인다
TTS_GUILDS: set[int] = {TEST_GUILD}   # /tts 를 쓸 수 있는 서버 (패치노트에 넣지 않는 기능 — 공개할 땐 서버 ID 를 여기에 더한다)


# 3.1.1 — 테스트 서버 먼저. preview_311(guild): /구단 화면에서 편성 · 감독 · 의료진 · 시설을 바로 바꾼다. None = 아직
RELEASE_311_TS: Optional[int] = calendar.timegm((2026, 10, 24, 21, 30, 0))   # 3.2.0 공개: 2026-10-25 06:30 KST (점검 시작과 함께)


def released_311(now: Optional[float] = None) -> bool:
    return RELEASE_311_TS is not None and _now(now) >= RELEASE_311_TS


def preview_311(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_311(now)


LEGACY_311: set[str] = {"감독", "시설", "의료진", "선발", "주장", "포메이션", "자동편성"}   # 3.1.1 /구단 으로 합친 명령어


# 3.2.1 — 테스트 서버 먼저. preview_321(guild): /토토 UFC 목록에 ESPN 대진표에 실제로 잡힌 대진(두 선수 모두)만 · 야구 · 농구. None = 아직
RELEASE_321_TS: Optional[int] = calendar.timegm((2026, 10, 26, 0, 20, 0))   # 3.3.0 공개: 2026-10-26 09:20 KST (점검 시작과 함께)


def released_321(now: Optional[float] = None) -> bool:
    return RELEASE_321_TS is not None and _now(now) >= RELEASE_321_TS


def preview_321(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_321(now)


# 3.4.0 — 테스트 서버 먼저. preview_340(guild): 남은 시간 5초마다 글자로 · 낚시(새 물고기 · 랜덤 시세 · 확률 · 낚싯대 내구도 · 장비 상향 ·
# 요리 확률) · F1 토토 순위 배당 완화 · 구단 경영 화면 · 유망주 강화. None = 아직
RELEASE_340_TS: Optional[int] = calendar.timegm((2026, 10, 26, 4, 20, 0))   # 3.4.0 공개: 2026-10-26 13:20 KST (점검 시작과 함께)


def released_340(now: Optional[float] = None) -> bool:
    return RELEASE_340_TS is not None and _now(now) >= RELEASE_340_TS


def preview_340(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_340(now)



# 3.4.1 — 테스트 서버 먼저. preview_341(guild): 페널티킥 1배(골 · 선방)를 줄이고 2배 · 5배를 늘림. None = 아직
RELEASE_341_TS: Optional[int] = calendar.timegm((2026, 10, 26, 7, 30, 0))   # 3.4.1 공개: 2026-10-26 16:30 KST (점검 시작과 함께)


def released_341(now: Optional[float] = None) -> bool:
    return RELEASE_341_TS is not None and _now(now) >= RELEASE_341_TS


def preview_341(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_341(now)


# 3.5.0 — 테스트 서버 먼저. preview_350(guild): 파산 탕감 0% 10% · 30~70% 75% · 100% 15%. None = 아직
RELEASE_350_TS: Optional[int] = calendar.timegm((2026, 10, 27, 3, 20, 0))   # 3.5.0 공개: 2026-10-27 12:20 KST (점검 시작과 함께)


def released_350(now: Optional[float] = None) -> bool:
    return RELEASE_350_TS is not None and _now(now) >= RELEASE_350_TS


def preview_350(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_350(now)


# 3.6.0 — 테스트 서버 먼저. preview_360(guild): 유망주 판수 제한 · 같은 상대 감소 없앰 · 1배 더 줄이기 · 스카우트 보상 ·
# 낚시 크기 랭킹 · 공식경기 스킵 · 주간 랭킹 · 2군 등. None = 아직
RELEASE_360_TS: Optional[int] = calendar.timegm((2026, 10, 29, 4, 25, 0))   # 3.6.0 공개: 2026-10-29 13:25 KST (점검 시작과 함께)


def released_360(now: Optional[float] = None) -> bool:
    return RELEASE_360_TS is not None and _now(now) >= RELEASE_360_TS


def preview_360(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_360(now)


# 3.7.0 — 테스트 서버 먼저. preview_370(guild): 어항 신선도 · 낚싯대 재구매 내구도 · 공식경기 상금 · 명문 구단 직접 수령 ·
# 스테로이드 확률 · 유스 리롤권. 모든 서버가 같이 쓰는 것(명문 구단 자동 지급 끄기)은 RELEASE_370_TS 부터. None = 아직
RELEASE_370_TS: Optional[int] = calendar.timegm((2026, 11, 2, 0, 40, 0))   # 2026-11-02 09:40 KST (점검 시작과 함께 공개)


def released_370(now: Optional[float] = None) -> bool:
    return RELEASE_370_TS is not None and _now(now) >= RELEASE_370_TS


def preview_370(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_370(now)


# 지금 처리 중인 상호작용의 서버 — bot.py 가 / 명령어 · 버튼 · 메뉴마다 넣는다 (DB 안쪽처럼 서버를 넘겨받지 못하는 곳용).
# 백그라운드 작업에선 None.
GUILD: contextvars.ContextVar[Optional[int]] = contextvars.ContextVar("guild", default=None)


def ctx_360() -> bool:
    """3.6.0 이 공개된 서버에서 온 상호작용인가 (2군 · 1군 아마추어 최소 OVR — 구단 명단을 만드는 DB 안쪽에서 쓴다)."""
    return preview_360(GUILD.get())


def maintenance(now: Optional[float] = None) -> bool:
    return MAINTENANCE is not None and MAINTENANCE[0] <= _now(now) < MAINTENANCE[1]


def hidden_commands(guild_id: Optional[int], now: Optional[float] = None) -> set[str]:
    """이 서버의 / 목록에서 뺄 명령어."""
    out = set(LEGACY_ONLY if preview(guild_id, now) else PREVIEW_ONLY)
    out = out | LEGACY_2101 if preview_2101(guild_id, now) else out
    out = out | LEGACY_311 if preview_311(guild_id, now) else out
    out = out if preview_360(guild_id, now) else out | PREVIEW_360
    out = out if preview_371(guild_id, now) else out | PREVIEW_371
    out = out if preview_372(guild_id, now) else out | PREVIEW_372
    out = out | LEGACY_374 if preview_374(guild_id, now) else out
    out = out if preview_381(guild_id, now) else out | PREVIEW_381
    out = out if preview_382(guild_id, now) else out | PREVIEW_382
    out = out if preview_lobby(guild_id, now) else out | PREVIEW_LOBBY
    out = out if preview_384(guild_id, now) else out | PREVIEW_384
    out = out if preview_392(guild_id, now) else out | PREVIEW_392
    out = out | LEGACY_392 if preview_392(guild_id, now) else out
    out = out if guild_id in TTS_GUILDS else out | {"tts"}
    return out if preview_310(guild_id, now) else out | PREVIEW_310


# 3.7.1 — 테스트 서버 먼저. /봇구단(버튼으로 바로 사고팔기). None = 아직
RELEASE_371_TS: Optional[int] = calendar.timegm((2026, 11, 2, 1, 50, 0))   # 2026-11-02 10:50 KST (점검 시작과 함께 공개)
PREVIEW_371: set[str] = {"봇구단"}


def released_371(now: Optional[float] = None) -> bool:
    return RELEASE_371_TS is not None and _now(now) >= RELEASE_371_TS


def preview_371(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_371(now)


# 3.7.2 — 테스트 서버 먼저. /스카우트 = 돈 대신 💎 원석 5종 (services/gems.py) · /원석(시세 · 환전 · 세공). None = 아직
RELEASE_372_TS: Optional[int] = calendar.timegm((2026, 11, 3, 0, 20, 0))   # 2026-11-03 09:20 KST (점검 시작과 함께 공개)
PREVIEW_372: set[str] = {"원석"}


def released_372(now: Optional[float] = None) -> bool:
    return RELEASE_372_TS is not None and _now(now) >= RELEASE_372_TS


def preview_372(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_372(now)


def ctx_372() -> bool:
    """3.7.2 이 공개된 서버에서 온 상호작용인가 (경기장 효과 — DB 안쪽 · 문구에서 쓴다)."""
    return preview_372(GUILD.get())


# 3.7.3 — 테스트 서버 먼저. /스카우트 원석은 한 번에 한 종류 × 여러 개. None = 아직
RELEASE_373_TS: Optional[int] = calendar.timegm((2026, 11, 3, 0, 20, 0))   # 3.7.3 연장 점검 중 공개 (배포 즉시)


def released_373(now: Optional[float] = None) -> bool:
    return RELEASE_373_TS is not None and _now(now) >= RELEASE_373_TS


def preview_373(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_373(now)


def ctx_373() -> bool:
    return preview_373(GUILD.get())


def ctx_370() -> bool:
    """3.7.0 이 공개된 서버에서 온 상호작용인가 (선수 1명 1주인 · 봇 구단 매물 — DB 안쪽에서 쓴다)."""
    return preview_370(GUILD.get())


# 3.7.4 — 테스트 서버 먼저. 파산 신청 쿨타임 30분 · 변호사로 한 번 더 해도 돌던 쿨타임은 그대로 ·
# /스카우트를 3.7.0 전 원래대로 (원석은 가방의 💵 원석 환전금으로 · /원석 없앰). None = 아직
RELEASE_374_TS: Optional[int] = calendar.timegm((2026, 11, 4, 5, 10, 0))   # 2026-11-04 14:10 KST (점검 시작과 함께 공개)
LEGACY_374: set[str] = {"원석"}   # 3.7.4 공개 서버에선 / 목록에서 뺀다


def released_374(now: Optional[float] = None) -> bool:
    return RELEASE_374_TS is not None and _now(now) >= RELEASE_374_TS


def preview_374(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_374(now)


# 3.8.1 — 테스트 서버 먼저. 명문 구단: 인수 제안 (적정 인수 금액 이상이면 바로 · 구단주가 금액을 정함) ·
# 2군 쿠폰 테스트는 잔액이 마이너스여도 · 낚시 확률 대폭 상향 · /농사 · 토토 당첨금은 쌓아 두고 /내베팅에서 받기. None = 아직
RELEASE_381_TS: Optional[int] = calendar.timegm((2026, 11, 12, 6, 20, 0))   # 2026-11-12 15:20 KST (점검 시작과 함께 공개)
# 11/12 규완님: 농사 베타 테스트는 15:00 KST 에 끝 — 테스트 서버도 그때부터 공개(15:20)까지 /농사 를 막는다.
# 공개 때 베타 농사 기록은 지우고(farm_beta_* 표에 백업) 베타 참여자에게 보상 (services/farm.py beta_reset)
FARM_BETA_END_TS: int = calendar.timegm((2026, 11, 12, 6, 0, 0))
PREVIEW_381: set[str] = {"농사"}   # 3.8.1 새 명령어 — 공개 전엔 테스트 서버에만 보인다


def released_381(now: Optional[float] = None) -> bool:
    return RELEASE_381_TS is not None and _now(now) >= RELEASE_381_TS


def preview_381(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_381(now)


def farm_381(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    """/농사 를 쓸 수 있나: 공개 뒤엔 모든 서버, 공개 전엔 베타 테스트가 끝나기 전(FARM_BETA_END_TS)의 테스트 서버만."""
    return released_381(now) or (guild_id == TEST_GUILD and _now(now) < FARM_BETA_END_TS)


def farm_beta_over(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    """테스트 서버에서 베타 테스트는 끝났고 아직 공개 전인가 (막는 안내 문구용)."""
    return guild_id == TEST_GUILD and not farm_381(guild_id, now)


# 3.8.2 — 테스트 서버 먼저. 봇 화면의 '·' 표기 없애기, 농장 코인 하나로 합치기, 농사 에너지 2배, 작물 추가, 농장 스레드 지우면 다시 열기,
# 명문 구단과 농장의 적정 인수(바로 인수) 없애기, 리그 중간 순위 크게 흔들기, 농사 상자 대폭 상향. None = 아직
RELEASE_382_TS: Optional[int] = calendar.timegm((2026, 11, 17, 7, 30, 0))   # 2026-11-17 16:30 KST (점검 시작과 함께 공개)
PREVIEW_382: set[str] = set()
# 11/17 규완님 '/로비는 다음 패치 때 업데이트' — /로비 는 3.8.2 공개에서 빼고 테스트 서버에만. None = 아직
RELEASE_LOBBY_TS: Optional[int] = calendar.timegm((2026, 11, 21, 1, 0, 0))   # 2026-11-21 10:00 KST — 3.9.1 점검 시작과 함께 (RELEASE_384_TS 와 같게)
PREVIEW_LOBBY: set[str] = {"로비"}


def released_382(now: Optional[float] = None) -> bool:
    return RELEASE_382_TS is not None and _now(now) >= RELEASE_382_TS


def preview_382(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_382(now)


def released_lobby(now: Optional[float] = None) -> bool:
    return RELEASE_LOBBY_TS is not None and _now(now) >= RELEASE_LOBBY_TS


def preview_lobby(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_lobby(now)


# 2026-11-11 규완님: 관리자 계정 — 모든 순위 · 집계에서 뺀다 (3.8.1 — 공개 전엔 테스트 서버에서만)
RANK_EXCLUDE: frozenset[int] = frozenset({673864024030445569})


def rank_sql(col: str, on: bool) -> str:
    """순위 쿼리에 붙이는 ' AND col NOT IN (관리자)' — on 이 아니면 빈 문자열."""
    return f" AND {col} NOT IN ({','.join(map(str, sorted(RANK_EXCLUDE)))})" if on and RANK_EXCLUDE else ""


def tester(bot, user_id: int) -> bool:
    """서버를 모르는 백그라운드 일(정산 등)에서 — 테스트 서버에 있는 사람인가."""
    get = getattr(bot, "get_guild", None)
    g = get(TEST_GUILD) if get else None
    return g is not None and g.get_member(int(user_id)) is not None


def toto_hold_381(bot, user_id: int, now: Optional[float] = None) -> bool:
    """3.8.1: 토토 당첨금을 지갑에 바로 넣지 않고 쌓아 두나 (공개 전엔 테스트 서버 사람만)."""
    return released_381(now) or tester(bot, user_id)


# 3.8.3 — 공개 전엔 테스트 서버에서만
RELEASE_383_TS: Optional[int] = calendar.timegm((2026, 11, 17, 8, 40, 0))   # 2026-11-17 17:40 KST (무점검, 바로 공개)


def released_383(now: Optional[float] = None) -> bool:
    return RELEASE_383_TS is not None and _now(now) >= RELEASE_383_TS


def preview_383(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_383(now)


# 3.8.4 — 공개 전엔 테스트 서버에서만: /로비 첫 버전(주간 대선) + 투표 · 베팅 · 탄핵, 농사 숫돌 주괴 · 씨앗 인챈트 · 낫 +15, 수능 버닝 이벤트.
# /로비 는 RELEASE_LOBBY_TS (위) 로 따로 연다 — 3.8.4 공개 때 같은 시각으로 맞춘다. None = 아직
RELEASE_384_TS: Optional[int] = calendar.timegm((2026, 11, 21, 1, 0, 0))   # 2026-11-21 10:00 KST — 3.9.1 점검 시작과 함께 공개
PREVIEW_384: set[str] = {"버닝"}   # 3.9.1 수능 버닝 미션 화면


def released_384(now: Optional[float] = None) -> bool:
    return RELEASE_384_TS is not None and _now(now) >= RELEASE_384_TS


def preview_384(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_384(now)


def ctx_384() -> bool:
    """3.9.1 (코드 이름 384) 이 공개된 서버에서 온 상호작용인가 — 출석 · 스카우트 · 훈련 · 직관 · 낚시 보상 배수 (DB 안쪽에서 쓴다)."""
    return preview_384(GUILD.get())


# 3.9.2 (코드 이름 392) — 11/23 규완님 '돈 가치 살리기' + 농사 개편. 공개 전엔 테스트 서버에서만. None = 아직
# 보상 배수 10배 · 낚시 원래대로 · 송금 수수료 · 큰 돈 세금 · 농사 환전 · 인챈트 · 동물 한도 · 유지비 · 아르바이트생 …
RELEASE_392_TS: Optional[int] = calendar.timegm((2026, 11, 26, 3, 30, 0))   # 2026-11-26 12:30 KST — 4.0.1 점검 시작과 함께 공개 (11/26 규완님)
PREVIEW_392: set[str] = set()
LEGACY_392: set[str] = {"달팽이", "조정", "양궁", "ufc", "농구", "야구"}   # 11/23 규완님 '삭제해줘'
LEGACY_392 |= {"2군", "유스경기", "봇구단"}   # 11/25 규완님 '2군, 유스 없애든 단순화하든 하자' · '/봇구단도 없애자'


def released_392(now: Optional[float] = None) -> bool:
    return RELEASE_392_TS is not None and _now(now) >= RELEASE_392_TS


def preview_392(guild_id: Optional[int], now: Optional[float] = None) -> bool:
    return guild_id == TEST_GUILD or released_392(now)


def ctx_392() -> bool:
    """3.9.2 가 공개된 서버에서 온 상호작용인가 (DB 안쪽에서 쓴다)."""
    return preview_392(GUILD.get())
