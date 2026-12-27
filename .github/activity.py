"""Render only the counts GitHub displays to a signed-out visitor."""
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
import re


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.days = {}
        self.current = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'td' and 'data-date' in a:
            self.cells[a['id']] = date.fromisoformat(a['data-date'])
        if tag == 'tool-tip':
            self.current = self.cells.get(a.get('for'))

    def handle_data(self, data):
        if self.current:
            m = re.match(r'(No|[\d,]+) contributions? on ', data.strip())
            if m:
                self.days[self.current] = 0 if m[1] == 'No' else int(m[1].replace(',', ''))

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.current = None


def render(days):
    end = max(days)
    counts = [days[end - timedelta(days=i)] for i in reversed(range(365))]
    weeks = [sum(counts[i:i+7]) for i in range(1, 365, 7)]
    total, active, recent = sum(counts), sum(v > 0 for v in counts), sum(counts[-30:])
    print(end, total, active, recent)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="264" viewBox="0 0 900 264">',
           f'<title>{total} contributions on {active} days over 365 days, {recent} in the last 30 days</title>',
           '<rect width="900" height="264" rx="18" fill="#112338"/>',
           '<g font-family="Segoe UI,Arial,sans-serif" fill="#f1f6fa">']
    for x, value, label in [(32,total,'Contributions · 365 days'),(358,active,'Active days · 365 days'),(646,recent,'Contributions · 30 days')]:
        svg.append(f'<text x="{x}" y="61" font-weight="700" font-size="43">{value:,}</text>')
        svg.append(f'<text x="{x}" y="90" font-size="18" fill="#b9cfdf">{label}</text>')
    for x in (320,608):
        svg.append(f'<path d="M{x} 28v65" stroke="#395269"/>')
    peak = max(weeks) or 1
    for i, count in enumerate(weeks):
        height = max(4, round(84*count/peak))
        color = '#ffab77' if count == peak else '#6cdec9' if count else '#365269'
        svg.append(f'<rect x="{32+i*16}" y="{202-height}" width="11" height="{height}" rx="2" fill="{color}"/>')
    svg.append('<text x="32" y="239" font-size="17" fill="#b9cfdf">Weekly contributions · 52 weeks</text>')
    svg.append(f'<text x="864" y="239" text-anchor="end" font-size="17" fill="#b9cfdf">Through {end:%d %b %Y}</text>')
    return '\n'.join(svg + ['</g></svg>', ''])


if __name__ == '__main__':
    request = Request('https://github.com/users/M-Ibrahim182/contributions',
                      headers={'Accept-Language':'en', 'User-Agent':'M-Ibrahim182-profile-chart'})
    calendar = Calendar()
    with urlopen(request, timeout=30) as response:
        calendar.feed(response.read().decode())
    if len(calendar.days) < 365 or len(calendar.days) != len(calendar.cells):
        raise ValueError('Incomplete public calendar. Keeping the previous chart.')
    Path('activity.svg').write_text(render(calendar.days), encoding='utf-8')
