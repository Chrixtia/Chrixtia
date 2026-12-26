"""Render the public calendar and repository metrics without third-party services."""
import json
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
    active = sum(days[end - timedelta(days=i)] > 0 for i in range(365))
    return int(total[1].replace(",", "")), end, recent, active


def public_repos():
    repos = []
    for page in range(1, 101):
        url = f"https://api.github.com/users/Chrixtia/repos?type=owner&per_page=100&page={page}"
        with urlopen(url, timeout=30) as response:
            batch = json.load(response)
        if not isinstance(batch, list):
            raise ValueError("Invalid repository response")
        repos.extend(repo for repo in batch if not repo["fork"])
        if len(batch) < 100:
            return len(repos), sum(repo["stargazers_count"] for repo in repos)
    raise ValueError("Too many pages")


def render(total, end, recent, active, repos, stars):
    peak = max(recent)
    lines = [
        f'<text x="30" y="51" class="heading">GitHub activity</text>',
        f'<text x="929" y="49" text-anchor="end" class="muted">Through {end:%b %d, %Y}</text>',
        f'<text x="30" y="145" font-size="76" font-weight="700" letter-spacing="-3">{total:,}</text>',
        '<text x="33" y="184" class="muted">Yearly contributions</text>',
        '<text x="924" y="184" text-anchor="end" class="muted">Last 14 days</text>',
    ]
    for i, value in enumerate(recent):
        height = max(4, round(89 * value / max(peak, 1)))
        color = 'peak' if value and value == peak else 'bar' if value else 'empty'
        lines.append(f'<rect class="{color}" x="{409 + i*38}" y="{148-height}" width="22" height="{height}" rx="7"><title>{value} contributions</title></rect>')
    for x, value, label in [(34, active, "Active days"), (363, repos, "Public repos"), (681, stars, "Stars earned")]:
        lines.append(f'<text x="{x}" y="272" font-size="36" font-weight="700">{value:,}</text>')
        lines.append(f'<text x="{x}" y="304" class="muted">{label}</text>')
    return '\n'.join(lines)


if __name__ == '__main__':
    with urlopen("https://github.com/users/Chrixtia/contributions", timeout=30) as response:
        data = metrics(response.read().decode())
    path = Path(__file__).resolve().parents[1] / "assets/activity.svg"
    start, end = '<!-- metrics -->', '<!-- /metrics -->'
    before, rest = path.read_text().split(start)
    _, after = rest.split(end)
    path.write_text(before + start + '\n' + render(*data, *public_repos()) + '\n' + end + after)
