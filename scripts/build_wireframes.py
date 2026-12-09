"""PRD에 넣는 화면 그림(와이어프레임) 3장을 SVG로 만든다.

실행: python scripts/build_wireframes.py
결과는 docs/wireframes/ 아래에 생긴다. 색과 디자인이 아니라 배치만 보여주는 그림이다.
"""
from pathlib import Path

OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "wireframes"
WIDTH = 760
LINE, FILL, TEXT, MUTED, ACCENT, NEW = "#57606a", "#f6f8fa", "#1f2328", "#656d76", "#0550ae", "#ddf4ff"
FONT = "'Malgun Gothic','Apple SD Gothic Neo',sans-serif"


def rect(x, y, w, h, fill=FILL, stroke=LINE, rx=4):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}"/>'


def text(x, y, content, size=12, color=TEXT, bold=False, anchor="start"):
    weight = ' font-weight="700"' if bold else ""
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}"{weight} text-anchor="{anchor}">{content}</text>'


def chip(x, y, w, label, active=False):
    fill, color = (TEXT, "#ffffff") if active else ("#ffffff", TEXT)
    return rect(x, y, w, 22, fill=fill, rx=11) + text(x + w / 2, y + 15, label, 11, color, anchor="middle")


def button(x, y, w, label, h=26, strong=False):
    fill, color = (ACCENT, "#ffffff") if strong else ("#ffffff", TEXT)
    return rect(x, y, w, h, fill=fill) + text(x + w / 2, y + h / 2 + 4, label, 11, color, bold=strong, anchor="middle")


def picture(x, y, w, h, label):
    cross = f'<path d="M{x} {y} L{x + w} {y + h} M{x + w} {y} L{x} {y + h}" stroke="#afb8c1"/>'
    return rect(x, y, w, h, fill="#d0d7de", rx=2) + cross + text(x + w / 2, y + h / 2 + 4, label, 11, MUTED, anchor="middle")


def callout(x, y, number):
    return f'<circle cx="{x}" cy="{y}" r="9" fill="{ACCENT}"/>' + text(x, y + 4, number, 11, "#ffffff", bold=True, anchor="middle")


def top_bar(active, follow_count=3):
    tabs = [("발견", 130), (f"타임라인 ({follow_count})", 190), ("내 목록", 290)]
    parts = [text(20, 28, "IndieLog", 15, bold=True)]
    for label, x in tabs:
        on = label.startswith(active)
        parts.append(text(x, 28, label, 12, TEXT if on else MUTED, bold=on))
        if on:
            parts.append(f'<path d="M{x} 36 h{len(label) * 11}" stroke="{TEXT}" stroke-width="2"/>')
    parts.append(text(740, 28, "마지막 수집 12월 9일 06:00", 10, MUTED, anchor="end"))
    parts.append(f'<path d="M0 44 H{WIDTH}" stroke="{LINE}"/>')
    return "".join(parts)


def frame(height, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
        f'height="{height}" font-family="{FONT}">'
        + rect(0.5, 0.5, WIDTH - 1, height - 1, fill="#ffffff", rx=8) + body + "</svg>"
    )


def card(x, y, name, is_new, following):
    parts = [rect(x, y, 226, 300, fill="#ffffff"), picture(x + 1, y + 1, 224, 126, "스크린샷")]
    if is_new:
        parts.append(rect(x + 8, y + 8, 62, 18, fill=NEW, stroke=ACCENT, rx=9))
        parts.append(text(x + 39, y + 21, "새로 올라옴", 10, ACCENT, bold=True, anchor="middle"))
    parts += [
        text(x + 12, y + 150, name, 13, bold=True),
        text(x + 12, y + 170, "소개 첫 줄이 여기에 들어갑니다", 11, MUTED),
        text(x + 12, y + 186, "둘째 줄까지만 보이고 넘치면 …", 11, MUTED),
        chip(x + 12, y + 198, 44, "액션"), chip(x + 60, y + 198, 58, "어드벤처"),
        rect(x + 12, y + 230, 58, 18, fill="#fff8c5", stroke="#9a6700", rx=3),
        text(x + 41, y + 243, "출시 예정", 10, "#7d4e00", anchor="middle"),
        text(x + 78, y + 243, "2027년 3월 5일", 11),
        text(x + 12, y + 262, "비버롹스 2026 · Steam 찜 순위", 10, MUTED),
        button(x + 12, y + 270, 98, "★ 팔로우 중" if following else "☆ 팔로우", 22, strong=following),
    ]
    if not following:
        parts.append(button(x + 116, y + 270, 98, "✕ 숨기기", 22))
    return "".join(parts)


def discover():
    columns = (20, 267, 514)
    parts = [
        top_bar("발견"),
        rect(20, 58, 180, 26, fill="#ffffff"), text(30, 75, "이름·개발사 검색", 11, MUTED),
        text(214, 75, "소스", 11, MUTED), chip(244, 60, 92, "비버롹스 2026", True), chip(342, 60, 92, "Steam 찜 순위", True),
        text(448, 75, "상태", 11, MUTED), chip(478, 60, 62, "출시 예정", True), chip(546, 60, 72, "얼리 액세스", True),
        chip(624, 60, 54, "제작 중", True),
        rect(20, 98, 720, 30, fill=NEW, stroke=ACCENT),
        text(34, 117, "새로 올라온 게임 12개", 12, bold=True), text(176, 117, "새 게임만 보기", 11, ACCENT),
        text(270, 117, "모두 확인", 11, ACCENT), text(726, 117, "정렬: 최근 올라온 순 ▾", 11, anchor="end"),
        card(columns[0], 142, "게임 이름 A", True, False), card(columns[1], 142, "게임 이름 B", True, True),
        card(columns[2], 142, "게임 이름 C", False, False),
    ]
    parts += [picture(x + 1, 457, 224, 126, "스크린샷") + rect(x, 456, 226, 143, fill="none") for x in columns]
    parts += [callout(118, 24, "1"), callout(214, 54, "2"), callout(20, 98, "3"), callout(246, 142, "4"),
              callout(20, 385, "5"), callout(20, 423, "6")]
    return frame(600, "".join(parts))


def detail():
    parts = [
        top_bar("발견"), text(20, 66, "← 발견으로", 11, ACCENT),
        picture(20, 80, 460, 259, "스크린샷 (큰 그림, 좌우로 넘김)"),
        text(34, 214, "‹", 26, "#ffffff", bold=True), text(456, 214, "›", 26, "#ffffff", bold=True),
        picture(20, 347, 86, 48, "▶ Steam ↗"),
    ]
    parts += [picture(20 + 94 * i, 347, 86, 48, f"{i}") for i in range(1, 5)]
    parts += [
        text(500, 100, "게임 이름", 18, bold=True), text(500, 122, "개발사 이름", 11, MUTED),
        rect(500, 134, 58, 18, fill="#fff8c5", stroke="#9a6700", rx=3), text(529, 147, "출시 예정", 10, "#7d4e00", anchor="middle"),
        text(566, 147, "2027년 3월 5일", 11),
        text(500, 174, "비버롹스 2026 · Steam 찜 순위", 10, MUTED),
        button(500, 188, 240, "☆ 팔로우", 34), button(500, 228, 240, "✕ 숨기기", 24),
        chip(500, 266, 44, "액션"), chip(548, 266, 58, "어드벤처"), chip(610, 266, 44, "퍼즐"),
        text(500, 310, "바로가기", 11, MUTED), button(500, 318, 240, "Steam 상점 ↗"), button(500, 348, 240, "공식 사이트 ↗"),
        button(500, 378, 240, "비버롹스 온라인 전시관 ↗"),
        text(20, 428, "소개", 13, bold=True),
        text(20, 448, "Steam의 짧은 소개 전문이 여기에 들어갑니다. 줄이지 않고 전부 보여줍니다.", 11, MUTED),
        f'<path d="M20 466 H740" stroke="#d0d7de"/>', text(20, 490, "소식", 13, bold=True),
        text(60, 490, "개발자 공지 7건 · 마지막 확인 12월 9일 06:00", 10, MUTED),
    ]
    rows = [("12월 7일", "플레이테스트 핫픽스 0.3.1"), ("12월 3일", "작은 원룸에서 세계로: 개발 이야기"), ("12월 1일", "플레이테스트 미리보기 #2")]
    for index, (date, title) in enumerate(rows):
        y = 516 + index * 40
        parts += [text(20, y, date, 11, MUTED), text(90, y, title, 12, bold=True),
                  text(90, y + 16, "공지 앞부분 140자 요약이 한 줄로 들어갑니다 …", 10, MUTED), text(740, y, "원문 ↗", 11, ACCENT, anchor="end")]
    parts += [callout(20, 80, "1"), callout(20, 347, "2"), callout(500, 188, "3"), callout(500, 318, "4"), callout(20, 478, "5")]
    return frame(640, "".join(parts))


def timeline():
    parts = [top_bar("타임라인"), text(20, 70, "팔로우한 게임 3개의 소식", 13, bold=True),
             text(740, 70, "최신이 위", 10, MUTED, anchor="end")]
    rows = [
        ("12월 9일", "게임 이름 B", "출시일 확정", "출시일이 2027년 3월 5일로 정해졌습니다", ""),
        ("12월 7일", "게임 이름 A", "개발자 공지", "플레이테스트 핫픽스 0.3.1", "공지 앞부분 140자 요약 …"),
        ("12월 3일", "게임 이름 A", "개발자 공지", "작은 원룸에서 세계로: 개발 이야기", "공지 앞부분 140자 요약 …"),
        ("12월 1일", "게임 이름 C", "출시됨", "정식 출시되었습니다", ""),
        ("11월 26일", "게임 이름 B", "개발자 공지", "베타 패치 노트 v0.114", "공지 앞부분 140자 요약 …"),
    ]
    for index, (date, game, kind, title, summary) in enumerate(rows):
        y = 90 + index * 66
        parts += [
            rect(20, y, 720, 56, fill="#ffffff"), picture(28, y + 8, 71, 40, "표지"),
            text(110, y + 20, game, 12, bold=True),
            rect(110 + len(game) * 11 + 10, y + 8, 68, 16, fill=FILL, rx=3),
            text(110 + len(game) * 11 + 44, y + 20, kind, 10, MUTED, anchor="middle"),
            text(110, y + 37, title, 12), text(110, y + 51, summary, 10, MUTED),
            text(728, y + 20, date, 10, MUTED, anchor="end"),
        ]
        if summary:
            parts.append(text(728, y + 45, "원문 ↗", 11, ACCENT, anchor="end"))
    parts += [button(320, 426, 120, "더 보기"), callout(20, 90, "1"), callout(266, 106, "2"), callout(684, 197, "3")]
    return frame(470, "".join(parts))


ARROW_DEFS = ('<defs><marker id="arr" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'
              f'<path d="M0 0 L8 4 L0 8 z" fill="{LINE}"/></marker></defs>')


def arrow(x1, y1, x2, y2):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{LINE}" stroke-width="1.5" marker-end="url(#arr)"/>'


def box(x, y, w, h, lines, fill=FILL, bold_first=True):
    parts = [rect(x, y, w, h, fill=fill, rx=6)]
    top = y + h / 2 - (len(lines) - 1) * 8 + 4
    for index, line in enumerate(lines):
        bold = bold_first and index == 0
        parts.append(text(x + w / 2, top + index * 16, line, 12 if bold else 10, TEXT if bold else MUTED, bold=bold, anchor="middle"))
    return "".join(parts)


def architecture():
    parts = [ARROW_DEFS, text(20, 26, "구조: 수집은 하루 1번, 화면은 결과 파일 하나만 읽는다", 13, bold=True)]
    sources = [("행사 전시작", "손으로 적은 파일"), ("Steam 찜 순위", "인디 1~300위"),
               ("indiegames.gg", "공개 API"), ("직접 추가", "games.json")]
    for index, (name, note) in enumerate(sources):
        y = 46 + index * 62
        parts.append(box(20, y, 150, 50, [name, note]))
        parts.append(arrow(170, y + 25, 232, 140))
    parts += [box(232, 86, 180, 110, ["수집 스크립트", "Python, GitHub Actions", "하루 1회 자동 실행"], fill=NEW),
              box(232, 250, 180, 50, ["Steam · itch.io", "게임 정보와 소식을 받음"]),
              arrow(322, 250, 322, 198),
              box(452, 100, 130, 82, ["결과 파일", "data/indielog.json"]),
              arrow(412, 141, 450, 141),
              box(622, 100, 120, 82, ["정적 페이지", "GitHub Pages"], fill=NEW),
              arrow(582, 141, 620, 141),
              box(622, 250, 120, 50, ["브라우저 저장", "팔로우·숨김·확인"]),
              arrow(682, 184, 682, 248),
              text(452, 222, "페이지는 이 파일만 읽고", 10, MUTED), text(452, 238, "다른 서버를 부르지 않는다", 10, MUTED)]
    return frame(320, "".join(parts))


def user_flow():
    parts = [ARROW_DEFS, text(20, 26, "핵심 여정: 열어서 모르던 게임을 보고 팔로우하기까지", 13, bold=True),
             f'<rect x="12" y="40" width="470" height="96" rx="8" fill="none" stroke="{ACCENT}" stroke-dasharray="5 4"/>',
             text(20, 56, "핵심 여정 (CUJ)", 10, ACCENT, bold=True)]
    main = [("1 열기", "발견 화면이 뜬다"), ("2 훑기", "스크린샷·소개·상태"), ("3 팔로우", "카드에서 바로"),
            ("4 소식 보기", "타임라인"), ("5 출시 확인", "정식 출시 소식")]
    xs = [20, 168, 316, 484, 632]
    for (name, note), x in zip(main, xs):
        parts.append(box(x, 66, 108, 56, [name, note], fill=NEW if x < 484 else FILL))
    for left, right in zip(xs, xs[1:]):
        parts.append(arrow(left + 108, 94, right - 2, 94))
    parts += [box(120, 170, 130, 44, ["상세 보기 (선택)", "스크린샷 · 소개 · 바로가기"]),
              arrow(222, 124, 190, 168),
              box(274, 170, 130, 44, ["숨기기", "관심 없음, 5초 되돌리기"]),
              arrow(236, 124, 300, 168),
              text(20, 262, "처음 여는 날은 새 게임 표시가 0개이고, 이후에는 새로 들어온 게임에 \"새로 올라옴\"이 붙는다.", 11, MUTED)]
    return frame(280, "".join(parts))


def style_guide():
    """어두운 화면의 색, 글자 크기, 카드 한 장 견본."""
    palette = [("배경", "#0f1115"), ("카드 바탕", "#181b22"), ("테두리", "#2a2f3a"), ("본문 글자", "#e6e8ee"),
               ("보조 글자", "#9aa3b2"), ("강조색", "#5aa9ff")]
    parts = [rect(0, 0, WIDTH, 440, fill="#0f1115", stroke="#2a2f3a", rx=8),
             text(24, 34, "화면 스타일 (초기 안)", 15, "#e6e8ee", bold=True)]
    for index, (name, color) in enumerate(palette):
        x = 24 + index * 120
        parts += [rect(x, 52, 104, 44, fill=color, stroke="#4a5160", rx=6),
                  text(x, 114, name, 11, "#e6e8ee"), text(x, 129, color, 10, "#9aa3b2")]
    badges = [("출시 예정", "#f2c94c"), ("얼리 액세스", "#6fcf97"), ("제작 중", "#c4c9d4"), ("출시 여부 미확인", "#9aa3b2")]
    parts.append(text(24, 168, "상태 배지: 글자와 색을 함께 쓴다 (색만으로 구분하지 않는다)", 11, "#9aa3b2"))
    x = 24
    for label, color in badges:
        width = 28 + len(label) * 12
        parts += [rect(x, 178, width, 22, fill="#181b22", stroke=color, rx=11),
                  text(x + width / 2, 193, label, 11, color, anchor="middle")]
        x += width + 10
    parts += [text(24, 232, "글자", 11, "#9aa3b2"),
              text(24, 256, "게임 이름 18px 굵게", 18, "#e6e8ee", bold=True),
              text(24, 280, "소개 · 본문 14px", 14, "#e6e8ee"),
              text(24, 300, "보조 정보(날짜, 소스) 12px", 12, "#9aa3b2"),
              text(24, 330, "글꼴: 맑은 고딕, Apple SD Gothic Neo, 그 밖의 기본 한글 글꼴", 11, "#9aa3b2"),
              text(24, 348, "간격: 카드 사이 16px, 카드 안쪽 12px, 모서리 8px", 11, "#9aa3b2")]
    cx, cy = 452, 150
    parts += [rect(cx, cy, 296, 270, fill="#181b22", stroke="#2a2f3a", rx=8),
              picture(cx + 1, cy + 1, 294, 150, "스크린샷 16:9").replace("#d0d7de", "#232833").replace("#afb8c1", "#3a4150").replace(MUTED, "#9aa3b2"),
              rect(cx + 10, cy + 10, 74, 20, fill="#0f1115", stroke="#5aa9ff", rx=10),
              text(cx + 47, cy + 24, "새로 올라옴", 10, "#5aa9ff", bold=True, anchor="middle"),
              text(cx + 12, cy + 176, "게임 이름", 18, "#e6e8ee", bold=True),
              text(cx + 12, cy + 196, "소개 첫 줄이 여기에 들어갑니다", 12, "#e6e8ee"),
              rect(cx + 12, cy + 208, 70, 20, fill="#181b22", stroke="#f2c94c", rx=10),
              text(cx + 47, cy + 222, "출시 예정", 10, "#f2c94c", anchor="middle"),
              text(cx + 92, cy + 222, "2027년 3월 5일", 11, "#9aa3b2"),
              rect(cx + 12, cy + 238, 100, 24, fill="#5aa9ff", stroke="#5aa9ff", rx=4),
              text(cx + 62, cy + 254, "★ 팔로우 중", 11, "#0f1115", bold=True, anchor="middle"),
              rect(cx + 120, cy + 238, 80, 24, fill="none", stroke="#4a5160", rx=4),
              text(cx + 160, cy + 254, "✕ 숨기기", 11, "#9aa3b2", anchor="middle"),
              text(cx, cy - 10, "카드 견본", 11, "#9aa3b2")]
    return frame_dark(440, "".join(parts))


def frame_dark(height, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
            f'height="{height}" font-family="{FONT}">' + body + "</svg>")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, build in (("discover", discover), ("detail", detail), ("timeline", timeline), ("style", style_guide), ("architecture", architecture), ("user_flow", user_flow)):
        (OUTPUT / f"{name}.svg").write_text(build(), encoding="utf-8")
        print(f"만들었습니다: {name}.svg")


if __name__ == "__main__":
    main()
