# IndieLog 구현 인계 문서

Claude Code에서 구현을 시작하기 위한 요약이다. 전체 PRD(v3.4)는 여기에 있다: https://claude.ai/artifact/Tnh9RRLVJz2YFoomhNnwSj

## 1. 무엇을 만드는가

IndieLog(인디로그)는 내가 고른 **출시 전 인디 게임**의 상태와 제작 로그를 한 화면에 모아 보여주는 개인용 정적 웹페이지다.

- 게임 링크를 목록 파일에 한 줄 추가하면 소개, 상태, 출시일이 자동으로 채워진다.
- Steam 개발자 공지, 유튜브 영상, itch.io 개발 일지가 날짜순 타임라인으로 쌓인다.
- 수집이 안 되는 채널(디스코드, 스토브, X)은 바로가기 링크로만 둔다.
- 한국어 전용, 로그인 없음, 사용자 1명(제작자).

## 2. 기술 구성

- GitHub 저장소 하나: 게임 목록 파일, 수집 스크립트, 수집 결과(JSON), 정적 웹페이지.
- GitHub Actions가 하루 4회(초기 안) 수집 스크립트를 실행해 결과 JSON을 갱신하고 커밋한다.
- GitHub Pages가 정적 페이지를 제공한다. 페이지는 결과 JSON만 읽는다. 외부 호출은 수집 스크립트에서만 한다.
- 페이지 안에 등록 화면은 없다. 등록은 목록 파일 편집으로 한다.

## 3. 1단계 범위 (Must)

| ID | 기능 |
|---|---|
| FR-001 | 목록 파일에 링크로 게임 등록. 한 게임에 링크 여러 개(Steam, indiegames.gg, itch.io, 유튜브, 디스코드, 스토브 등) |
| FR-002 | 링크 종류를 판별해 이름, 소개, 표지, 장르, 개발사 자동 채움 |
| FR-003 | 상태·출시일 표시(아래 규칙) |
| FR-004 | 제작 로그 수집과 타임라인(게임별, 전체) |
| FR-005 | 내 게임 목록 화면: 카드, 상태 필터, 이름 검색, 모바일 반응형 |
| FR-006 | 게임 상세 화면: 소개, 상태, 출시일, 타임라인, 채널 바로가기 |
| FR-007 | GitHub Actions 정기 수집, GitHub Pages 배포 |
| FR-008 | 모든 카드·로그 항목에 소스 이름과 원문 링크 |

Should: 발견 탭(indiegames.gg 최신 등록 게임 훑어보기).
1단계에서 하지 않는 것: 계정, 팔로우, 알림, 신작·인기작 자동 탐색, 디스코드 내용 수집.

## 4. 상태 규칙

| 조건 | 상태 | 추적 |
|---|---|---|
| Steam 링크 없음 | 제작 중 | 계속 |
| Steam `release_date.coming_soon` = true | 출시 예정 | 계속 |
| 판매 중이지만 얼리 액세스 | 얼리 액세스 | 계속 |
| 정식 출시 | 출시됨 | 보관함으로 이동, 이후 수집 중단 |

- 출시일은 날짜가 확정된 경우에만 날짜로 보여준다. 아니면 "출시 예정"으로만 표시하고 날짜를 추측하지 않는다.
- 목록 파일에 상태를 직접 적으면 그 값을 우선한다.
- 정식 출시로 바뀌면 타임라인에 "출시됨" 항목을 한 번 남긴다. 보관함에서는 출시 전 로그를 계속 볼 수 있다.

## 5. 데이터 소스 (2026-12-09 직접 호출로 확인한 것)

### Steam 뉴스 (공식 문서 있음, 키 불필요)
`GET https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid=<ID>&count=<N>`
- 응답: `appnews.newsitems[]` 의 `gid, title, url, author, contents, feedlabel, date(유닉스 초), feedname, feed_type`.
- **개발자 공지만 사용:** `feedname == "steam_community_announcements"` (feed_type 1). SteamDB 자동 글과 외부 매체 기사(feed_type 0)가 섞여 온다.
- 출시 전 공지도 온다(appid 4150720에서 확인).
- `contents`는 BBCode가 섞인 긴 본문이다. 앞부분만 요약으로 쓰고 전문은 싣지 않는다.

### Steam 앱 상세 (비공식 주소, 키 불필요)
`GET https://store.steampowered.com/api/appdetails?appids=<ID>`
- 응답: `<ID>.data` 의 `name, short_description, header_image, developers, publishers, genres[], release_date{coming_soon, date}, movies[]`.
- 출시된 게임에서 `date` 형식은 `"8 Dec, 2026"`, `"10 Oct, 2007"`.
- 가격 통화가 호출 위치에 따라 달라진다. 가격은 쓰지 않는다.

### 유튜브 채널 RSS (키 불필요)
`GET https://www.youtube.com/feeds/videos.xml?channel_id=<UC로 시작하는 채널 ID>`
- Atom 피드, 최신 15개. `entry` 의 `yt:videoId, title, link[rel=alternate], published, media:thumbnail, media:description`.
- 링크가 `/shorts/`면 쇼츠다. 일반 영상과 구분해 표시한다.
- 피드 상단의 `yt:channelId`는 `UC` 접두사가 빠져 있다. entry 쪽 값을 쓴다.
- 설명이 매우 길다. 앞부분만 쓴다.
- 채널 주소(@핸들)에서 채널 ID를 한 번 뽑아 저장해야 한다.

### indiegames.gg API (공식 문서: https://indiegames.gg/developers, 키 불필요, 분당 60회)
`GET https://indiegames.gg/api/v1/games?limit=<1~50>&cursor=<nextCursor>`
- 응답: `items[]`, `nextCursor`. 필드: `slug, name, tagline, description, url, websiteUrl, iconUrl, coverUrl, screenshots, tags, categories, trailerUrl, stores{steam, appStore, googlePlay}, gifs`.
- `stores.steam`에서 Steam 앱 ID를 뽑을 수 있다.
- 출시일 필드 없음. 상태는 `tags`의 "Early access", "Demo available", "Released"로만 표시된다.
- `q`는 이름 검색에 가깝다. 정렬·인기순 옵션은 확인하지 못했다.

### itch.io
- 신작 피드 `https://itch.io/feed/new.xml` 확인됨. 테스트·미완성 게임이 많아 발견용으로 그대로 쓰기 어렵다.
- 게임별 개발 일지: `<프로젝트 주소>/devlog.rss` (문서로만 확인).

## 6. 구현 첫날 오전에 확인할 것 (아직 미확인)

1. 출시 예정 게임의 appdetails 응답: `coming_soon: true`일 때 `date` 형식("Q1 2027", "Coming soon" 등 가능).
2. Steam에서 얼리 액세스 판별: `genres`에 Early Access 표시가 오는지.
3. Steam 한국어 응답: `&l=koreana` 옵션이 동작하는지.
4. itch.io `devlog.rss` 실제 호출, itch.io 링크만 있는 게임의 소개·표지 가져오기.
5. indiegames.gg 개별 조회 `GET /api/v1/games/<slug>` 실제 호출.
6. 유튜브 채널 주소에서 채널 ID 뽑기.

확인 결과가 예상과 다르면 "출시 예정"으로만 표시하거나 목록 파일에 직접 적는 쪽으로 물러난다.

## 7. 지켜야 할 원칙

- 원문을 복제하지 않는다. 제목, 날짜, 썸네일, 짧은 요약, 원문 링크만 보여준다.
- 호출은 게임당 하루 몇 회 수준으로 유지한다.
- 하지 않는 것: SteamDB 수집(FAQ에서 금지), Reddit 수집, 스토브 수집, 디스코드 개인 계정 자동화(약관 위반).
- 수집 실패 시 마지막 저장값을 유지하고 마지막 확인 시각을 보여준다.
- 이미 수집한 로그 항목은 중복으로 쌓지 않고, 소스가 최신 15개만 돌려줘도 이전 항목은 남긴다(Steam은 `gid`, 유튜브는 `videoId` 기준).

## 8. 제작 로그 완료 조건 (FR-004)

- 각 항목: 게임 이름, 소스 종류, 날짜, 제목, 짧은 요약, 원문 링크.
- Steam 뉴스는 개발자 공지만 기본 표시.
- 유튜브 쇼츠는 일반 영상과 구분.
- 소식이 없는 게임은 "수집된 소식 없음".
- 수집이 안 되는 채널은 피드에 나오지 않고 상세 화면에 바로가기로만 나온다.

## 9. 2일 일정

| 일차 | 작업 | 완료 기준 |
|---|---|---|
| 1일차 오전 | 6장의 확인, 저장소와 목록 파일 구조 | 게임 5개 등록 |
| 1일차 오후 | 수집 스크립트(FR-001~004) | 결과 JSON에 게임 5개의 정보와 로그 |
| 2일차 오전 | 웹 화면(FR-005, 006, 008) | 목록, 상세, 피드 확인 |
| 2일차 오후 | Actions 정기 수집과 Pages 배포(FR-007), 게임 20~30개 등록 | 자동 수집 1회 성공, 페이지 접속 |

## 10. 이후 단계 (지금 만들지 않음)

- 2단계: 디스코드 공지 연동. 게임 서버의 공지 채널을 내 서버로 "팔로우"하고, 내 서버의 내 봇이 읽어 타임라인에 넣는다. 이나리(INARI) 서버의 커뮤니티공지 채널에서 팔로우 가능함을 확인했다. 봇으로 본문을 읽는 부분은 미확인.
- 3단계: 공개 서비스 전환(약관 확인 후), 팔로우, 개발자 제보.

## 11. 테스트용 게임

- Steam 앱 ID 4150720 (Drunken Goddess Reflux): 2026-12-08 출시. 출시 전 공지 3건과 출시 공지가 있어 뉴스 필터와 "출시됨" 전환 테스트에 쓸 수 있다.
- 이나리(INARI): 플레이테스트 중인 한국 게임. Steam 링크는 직접 넣어야 한다.
