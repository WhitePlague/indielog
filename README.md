# IndieLog (인디로그)

괜찮은 출시 전 인디 게임이 올라오고, 고른 게임의 소식을 따라가는 개인용 정적 페이지.
범위와 원칙은 [PRD.md](PRD.md), 바꾼 이유는 [DECISIONS.md](DECISIONS.md)에 있다.

## 게임 직접 추가

`games.json`의 `games`에 한 항목을 추가한다. `links`만 있으면 된다.

```json
{
  "links": [
    "https://store.steampowered.com/app/4150720/",
    "https://www.youtube.com/@채널핸들",
    "https://discord.gg/초대코드"
  ],
  "name": "직접 정한 이름 (선택)",
  "status": "출시 예정 (선택)"
}
```

- `links`: Steam, indiegames.gg, itch.io는 자동 수집한다. 유튜브, 디스코드, 스토브, X 등은 바로가기로만 둔다.
- `name`: 적으면 자동으로 가져온 이름 대신 쓴다.
- `status`: `제작 중`, `출시 예정`, `얼리 액세스`, `출시됨` 중 하나. 적으면 자동 판별보다 우선한다.
- `id`: 선택. 적지 않으면 첫 번째 링크로 정한다. 첫 링크를 바꿀 예정이면 적어 둔다.

## 수집 실행

Python 3.9 이상, 설치할 것은 없다.

```
python scripts/collect.py
```

결과는 `data/indielog.json`에 저장된다. 규칙 검사는 `python -m unittest discover tests`.

## 상태 규칙

| 조건 | 상태 |
|---|---|
| Steam 링크 없음 | 제작 중 |
| Steam `coming_soon` = true | 출시 예정 |
| 판매 중이고 장르에 Early Access(70) | 얼리 액세스 |
| 그 외 | 출시됨 (보관함, 이후 수집 중단) |

출시일은 Steam이 일까지 확정해 알려 줄 때만 저장한다.
