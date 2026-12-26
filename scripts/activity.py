"""Update only the dated metrics in the local profile card."""
import re
from datetime import date, timedelta
from pathlib import Path
from urllib.request import urlopen


def metrics(html):
    total = re.search(r'id="js-contribution-activity-description"[^>]*>\s*([\d,]+)\s+contributions?', html)
    counts = dict(re.findall(r'<tool-tip [^>]*for="(contribution-day-component-[^"]+)"[^>]*>(No|[\d,]+) contributions? on ', html))
    days = {}
    for tag in re.findall(r'<td [^>]*data-date="[^"]+"[^>]*>', html):
        attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        value = counts[attrs['id']]
        days[date.fromisoformat(attrs['data-date'])] = 0 if value == 'No' else int(value.replace(',', ''))
    if not total or len(days) < 365:
        raise ValueError("Incomplete public GitHub calendar")
    end = max(days)
    recent = [days[end - timedelta(days=i)] for i in range(13, -1, -1)]
    return int(total[1].replace(',', '')), end, recent


def render(total, end, recent):
    lines = [
        f'<text x="32" y="134" font-size="62" font-weight="700" letter-spacing="-2">{total:,}</text>',
        '<text x="34" y="170" font-size="23" fill="#dbeaff">Contributions · 1 year</text>',
        f'<text x="34" y="205" font-size="21" fill="#aed0ff">Through {end:%b %d, %Y}</text>',
    ]
    peak = max(1, max(recent))
    for index, count in enumerate(recent):
        height = max(4, round(116 * count / peak))
        fill = 'url(#bars)' if count else '#52678c'
        if count and count == peak:
            fill = '#ffdb78'
        lines.append(f'<rect x="{344 + index * 28}" y="{169-height}" width="18" height="{height}" rx="9" fill="{fill}"><title>{count} contributions</title></rect>')
    return '\n'.join(lines)


if __name__ == '__main__':
    with urlopen("https://github.com/users/Chrixtia/contributions", timeout=30) as response:
        data = metrics(response.read().decode())
    path = Path(__file__).resolve().parents[1] / "assets/activity.svg"
    start, end = '<!-- metrics -->', '<!-- /metrics -->'
    before, rest = path.read_text().split(start)
    _, after = rest.split(end)
    path.write_text(before + start + '\n' + render(*data) + '\n' + end + after)
