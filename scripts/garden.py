"""Draw the public GitHub contribution calendar as a self-contained animated SVG."""
from datetime import date, timedelta
from html.parser import HTMLParser
from math import hypot, sin
from pathlib import Path
import re
import sys
import time
from urllib.request import Request, urlopen
from xml.etree import ElementTree

URL = 'https://github.com/users/SakuraZubuki/contributions'
OUTPUT = Path(__file__).resolve().parents[1] / 'assets' / 'garden.svg'
DAY = timedelta(days=1)


class Calendar(HTMLParser):
    """Read the public cells and their accessible counts, not the signed-in view."""

    def __init__(self):
        super().__init__()
        self.cells = {}
        self.counts = {}
        self.tip = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'td' and 'data-date' in a and 'data-level' in a:
            self.cells[date.fromisoformat(a['data-date'])] = (int(a['data-level']), a['id'])
        elif tag == 'tool-tip':
            self.tip = a.get('for')

    def handle_data(self, text):
        if self.tip and (m := re.match(r'([0-9,]+) contributions? on ', text.strip())):
            self.counts[self.tip] = int(m[1].replace(',', ''))

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.tip = None

    def days(self):
        days = {d: (level, self.counts[key] if level else 0)
                for d, (level, key) in sorted(self.cells.items())}
        if not (360 <= len(days) <= 372 and (max(days)-min(days)).days + 1 == len(days)
                and all(0 <= level <= 4 and bool(level) == bool(count) for level, count in days.values())):
            raise ValueError('Incomplete contribution calendar, leaving the last good file intact')
        return days


def load_days():
    if len(sys.argv) > 1:  # Optional HTML snapshot for offline rendering.
        html = Path(sys.argv[1]).read_text(encoding='utf-8')
    else:
        request = Request(URL, headers={'User-Agent': 'SakuraZubuki-profile', 'Accept-Language': 'en'})
        for attempt in range(3):
            try:
                with urlopen(request, timeout=20) as response:
                    html = response.read().decode('utf-8')
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
    parser = Calendar()
    parser.feed(html)
    return parser.days()


def itinerary(columns, blooms):
    """Walk each week once. Visit every blossom, alternating direction on tall runs."""
    # The travel distance sets both the speed of the snake and the bloom times.
    track = [(0, -96, 139)]
    visits = {}

    def move(x, y):
        dist, px, py = track[-1]
        track.append((dist + hypot(x - px, y - py), x, y))

    for i, x in enumerate(columns):
        rows = sorted(blooms.get(i, []))
        last_y = track[-1][2]
        if rows:
            if abs(last_y - rows[-1]) < abs(last_y - rows[0]):
                rows.reverse()
            for y in rows:
                move(x, y)
                visits[x, y] = track[-1][0]
        else:
            target = 141 + 32*sin(i*0.55)
            move(x, round(max(last_y-15, min(last_y+15, target))))
    move(1090, 140)
    return track, visits


def animation(track):
    steps = []
    for dist, x, y in track:
        steps.append(f'{100*dist/track[-1][0]:.4f}%{{transform:translate({x}px,{y}px)}}')
    return '\n'.join(steps)


STYLE = """
    svg { --paper:#fff8fb; --ink:#713455; --muted:#90546e; --tile:#f3e3ed;
          --one:#ffa8bf; --two:#f878a1; --three:#dc4382; --four:#a61d63; --glow:#f4ebff }
    @media (prefers-color-scheme:dark) {
      svg { --paper:#191728; --ink:#ffd4e4; --muted:#d3b3d5; --tile:#352c46;
            --one:#ad6096; --two:#ed83b4; --three:#ffabc2; --four:#ffe2e9; --glow:#252345 }
    }
    text { font: 15px 'PingFang SC','Microsoft YaHei',sans-serif; fill:var(--muted) }
    .total { font-size:17px }
    .heading { fill:var(--ink); font-weight:600; font-size:21px; letter-spacing:1px }
    .level1 { fill:var(--one) } .level2 { fill:var(--two) }
    .level3 { fill:var(--three) } .level4 { fill:var(--four) }
    .tile { fill:var(--tile) }
    @media (max-width:560px) {
      text { font-size:24px }
      .heading { font-size:29px }
      .total { font-size:25px }
    }
    .petal { transform-box:fill-box; transform-origin:center }
    .snake { display:none }
    @keyframes bloom {
      0%,@full%,100% {transform:scale(1);opacity:1}
      @hit% {transform:scale(1.18);opacity:1}
      @hide%,@hold% {transform:scale(0);opacity:0}
      @open% {transform:scale(1.15);opacity:1}
    }
    @media (prefers-reduced-motion:no-preference) {
      .snake {display:inline; animation:travel var(--loop) linear infinite; animation-delay:var(--lag)}
      .petal {animation:bloom var(--loop) ease-in-out var(--touch) infinite both}
    }
"""

ART = """
    <linearGradient id="wash" x2="1" y2="0.3">
      <stop stop-color="var(--paper)"/><stop offset=".65" stop-color="var(--paper)"/>
      <stop offset="1" stop-color="var(--glow)"/>
    </linearGradient>
    <rect id="tile" class="tile" x="-6" y="-6" width="12" height="12" rx="3.8"/>
    <path id="p" d="M0 0 C-3.4-1.4-5.7-8.7-1.8-8.7L0-7.4 1.8-8.7C5.7-8.7 3.4-1.4 0 0"/>
    <g id="flower">
      <use xlink:href="#p"/><use xlink:href="#p" transform="rotate(72)"/>
      <use xlink:href="#p" transform="rotate(144)"/><use xlink:href="#p" transform="rotate(216)"/>
      <use xlink:href="#p" transform="rotate(288)"/>
      <circle r="2.15" fill="#fff1bc"/><circle r=".95" fill="#d77756"/>
    </g>
    <g id="face">
      <path d="M7 2L14 2l2-2m-2 2 2 2" fill="none" stroke="#ed457e" stroke-width="1.8" stroke-linecap="round"/>
      <rect x="-10" y="-9" width="21" height="18" rx="8.7" fill="#ff81af" stroke="#c83b75" stroke-width="1.4"/>
      <path d="M-6-5Q-3-8 1-6.5" fill="none" stroke="#ffc5dd" stroke-width="1.7" stroke-linecap="round"/>
      <ellipse cx="-2" cy="-1" rx="1.5" ry="2" fill="#542240"/>
      <ellipse cx="6" cy="-1" rx="1.5" ry="2" fill="#542240"/>
      <path d="M0 2q2 2.5 4 0" fill="none" stroke="#73243c" stroke-width="1.2" stroke-linecap="round"/>
      <ellipse cx="-5" cy="2" rx="2.1" ry="1.3" fill="#fd4f82"/>
    </g>
"""


def draw(days):
    first, end = min(days), max(days)
    sunday = first - DAY*((first.weekday()+1) % 7)
    n = (end-sunday).days//7+1
    xs = [round(59 + i*885/(n-1), 1) for i in range(n)]
    tiles, flowers, blooms, months = [], [], {}, []
    for d, (level, _) in days.items():
        week, row = divmod((d-sunday).days, 7)
        x, y = xs[week], 90+17*row
        if d.day == 1 and week < n-1:
            months.append(f'<text x="{x-5}" y="65">{d.month}月</text>')
        tiles.append(f'<use xlink:href="#tile" x="{x}" y="{y}"/>')
        if level:
            blooms.setdefault(week, []).append(y)
            flowers.append((x, y, level))
    track, visits = itinerary(xs, blooms)
    speed = 78  # SVG units per second
    duration = track[-1][0]/speed
    # An equal loop on the snake and each flower keeps every lap synchronized.
    style = STYLE
    for name, seconds in [('hit', 0.04), ('hide', 0.13), ('hold', 1.95), ('open', 2.68), ('full', 3.1)]:
        style = style.replace('@'+name+'%', f'{100*seconds/duration:.4f}%')
    count = sum(value for _, value in days.values())
    summary = f'{count} 次贡献 · 活跃 {len(flowers)} 天'
    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
  width="1000" height="246" viewBox="0 0 1000 246" role="img" aria-labelledby="title" style="--loop:{duration:.5f}s">
  <title id="title">樱花贡献日历 · {summary}</title>
  <style>{style}
    @keyframes travel {{
{animation(track)}
    }}
  </style>
  <defs>{ART}  </defs>
  <rect width="1000" height="246" rx="18" fill="url(#wash)"/>
  <use xlink:href="#flower" class="level2" transform="translate(34 30) scale(1.48) rotate(16)"/>
  <text x="56" y="37" class="heading">樱花贡献日历</text>
  <text x="966" y="36" text-anchor="end" class="total">{summary}</text>
  <text x="23" y="112">一</text><text x="23" y="146">三</text><text x="23" y="180">五</text>
  <text x="24" y="232">{first:%Y.%m.%d} — {end:%Y.%m.%d}</text>
  <text x="795" y="232">少</text><text x="950" y="232">多</text>
  <use xlink:href="#tile" x="835" y="225"/>''']
    for level in range(1, 5):
        parts.append(f'<use xlink:href="#flower" class="level{level}" x="{835+level*23}" y="225"/>')
    parts.extend(months + tiles)
    # Begin with the head inside the grid, followed by a tapered pink tail.
    start = 3.03
    for x, y, level in flowers:
        delay = visits[x, y]/speed-start-0.12
        parts.append(f'<g transform="translate({x} {y})"><use xlink:href="#flower" class="level{level} petal" style="--touch:{delay:.5f}s"/></g>')
    for i in range(9, -1, -1):
        color = ['#ff74a5', '#ff8cb5', '#ff9dbf'][i%3]
        piece = f'<circle r="{7.6-i*.47:.2f}" fill="{color}"/>' if i else '<use xlink:href="#face"/>'
        parts.append(f'<g class="snake" style="--lag:{i*8.3/speed-start:.5f}s">{piece}</g>')
    parts.append('</svg>')
    return '\n'.join(parts)+'\n'


if __name__ == '__main__':
    content = draw(load_days())
    ElementTree.fromstring(content)
    OUTPUT.write_text(content, encoding='utf-8')
