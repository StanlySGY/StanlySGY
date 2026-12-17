#!/usr/bin/env python3
"""
Generate contribution-graph.svg with real GitHub data.
Fetches contribution calendar via GraphQL, generates heatmap + monthly bar chart.
Usage: python3 gen-contrib-real.py <username> <output_path>
"""
import json
import sys
import urllib.request
from datetime import datetime, timedelta

def fetch_contributions(username):
    """Fetch contribution calendar via GitHub GraphQL API."""
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                color
              }
            }
          }
        }
      }
    }
    """
    
    # Use GITHUB_TOKEN from environment (available in GitHub Actions)
    import os
    token = os.environ.get('GITHUB_TOKEN', '')
    if not token:
        print("ERROR: GITHUB_TOKEN not set", file=sys.stderr)
        sys.exit(1)
    
    data = json.dumps({'query': query, 'variables': {'login': username}}).encode()
    req = urllib.request.Request(
        'https://api.github.com/graphql',
        data=data,
        headers={
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
    )
    
    with urllib.request.urlopen(req) as resp:
        result = json.loads(resp.read())
    
    if 'errors' in result:
        print(f"GraphQL errors: {result['errors']}", file=sys.stderr)
        sys.exit(1)
    
    return result['data']['user']['contributionsCollection']['contributionCalendar']

def generate_svg(calendar, username):
    """Generate SVG from contribution calendar data."""
    weeks = calendar['weeks']
    total = calendar['totalContributions']
    
    # Extract day counts and dates
    grid = []  # [week][day] = count
    dates = []
    for week in weeks:
        w = []
        d = []
        for day in week['contributionDays']:
            w.append(day['contributionCount'])
            d.append(day['date'])
        grid.append(w)
        dates.append(d)
    
    # Color mapping based on contribution count (GitHub-like thresholds)
    def get_color(count):
        if count == 0: return "#16161e"
        elif count <= 3: return "#0e4429"
        elif count <= 6: return "#006d32"
        elif count <= 9: return "#26a641"
        else: return "#39d353"
    
    # Monthly totals for bar chart
    month_names = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    monthly = [0] * 12
    for w_idx, week in enumerate(grid):
        if w_idx < len(dates) and dates[w_idx]:
            # Use the first day of the week to determine month
            date_str = dates[w_idx][0]
            month = int(date_str.split('-')[1]) - 1
            monthly[month] += sum(week)
    
    max_monthly = max(monthly) if max(monthly) > 0 else 1
    
    # SVG dimensions
    WEEKS = len(grid)
    CELL = 10
    GAP = 2
    STEP = CELL + GAP
    GRID_X = 68
    GRID_Y = 58
    SVG_W = 760
    SVG_H = 340
    
    lines = []
    lines.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SVG_W} {SVG_H}" width="100%">')
    lines.append('  <defs>')
    lines.append('    <filter id="sh"><feDropShadow dx="0" dy="4" stdDeviation="8" flood-color="#000" flood-opacity="0.35"/></filter>')
    lines.append('    <linearGradient id="bar-g" x1="0" y1="1" x2="0" y2="0">')
    lines.append('      <stop offset="0%" stop-color="#7aa2f7" stop-opacity="0.5"/>')
    lines.append('      <stop offset="100%" stop-color="#bb9af7"/>')
    lines.append('    </linearGradient>')
    lines.append('  </defs>')
    lines.append('  <style>')
    lines.append('    .panel{opacity:0;animation:fadeUp .5s ease-out forwards}')
    lines.append('    @keyframes fadeUp{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}')
    lines.append('    .cell{opacity:0;animation:cellPop .25s ease-out forwards}')
    lines.append('    @keyframes cellPop{from{opacity:0;transform:scale(0)}70%{transform:scale(1.12)}to{opacity:1;transform:scale(1)}}')
    lines.append('    .bar{transform-origin:bottom;animation:barGrow .5s ease-out forwards;transform:scaleY(0)}')
    lines.append('    @keyframes barGrow{to{transform:scaleY(1)}}')
    lines.append('    .cell:hover,.bar-r:hover rect{filter:brightness(1.4);cursor:pointer}')
    lines.append('    .lbl{font-family:\'SF Mono\',\'Fira Code\',monospace;font-size:10;fill:#565f89}')
    lines.append('    @media(prefers-reduced-motion:reduce){.panel,.cell,.bar{animation:none!important;opacity:1!important;transform:none!important}}')
    lines.append('  </style>')
    
    # Panel
    lines.append(f'  <g class="panel">')
    lines.append(f'    <rect x="4" y="4" width="{SVG_W-8}" height="{SVG_H-8}" rx="12" fill="#1a1b26" filter="url(#sh)"/>')
    lines.append(f'    <rect x="4" y="4" width="{SVG_W-8}" height="{SVG_H-8}" rx="12" fill="none" stroke="#2a2d3a" stroke-width="1"/>')
    
    # Title with total contributions
    lines.append('    <text font-family="\'SF Mono\',\'Fira Code\',monospace" font-size="13" x="24" y="30">')
    lines.append(f'      <tspan fill="#7aa2f7">$</tspan><tspan fill="#c0caf5"> git log --graph --oneline --stat  </tspan><tspan fill="#565f89">// {total} contributions in the last year</tspan>')
    lines.append('    </text>')
    
    # Month labels
    for i, name in enumerate(month_names):
        x = GRID_X + int(i * WEEKS / 12) * STEP
        if x < SVG_W - 30:
            lines.append(f'    <text class="lbl" x="{x}" y="52">{name}</text>')
    
    # Day labels
    for i, name in enumerate(["Mon","","Wed","","Fri","",""]):
        if name:
            y = GRID_Y + i * STEP + 8
            lines.append(f'    <text class="lbl" x="24" y="{y}">{name}</text>')
    
    # Heatmap grid
    delay = 0.05
    for w_idx in range(WEEKS):
        x = GRID_X + w_idx * STEP
        if x > SVG_W - 20:
            break
        lines.append(f'    <g transform="translate({x},{GRID_Y})">')
        for d_idx in range(7):
            y = d_idx * STEP
            count = grid[w_idx][d_idx] if d_idx < len(grid[w_idx]) else 0
            fill = get_color(count)
            delay += 0.012
            lines.append(f'      <rect class="cell" style="animation-delay:{delay:.3f}s" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{fill}"/>')
        lines.append('    </g>')
    
    # Separator
    bar_y_start = GRID_Y + 7 * STEP + 20
    lines.append(f'    <line x1="24" y1="{bar_y_start}" x2="{SVG_W-24}" y2="{bar_y_start}" stroke="#2a2d3a" stroke-width="1"/>')
    
    # Monthly bar chart
    BAR_AREA_H = 60
    BAR_W = 36
    BAR_GAP = (SVG_W - 48 - 12 * BAR_W) / 11
    bar_top = bar_y_start + 16
    lines.append(f'    <text class="lbl" x="24" y="{bar_top - 4}">Monthly commits</text>')
    
    for i in range(12):
        bx = 24 + i * (BAR_W + BAR_GAP)
        bh = max(3, int(monthly[i] / max_monthly * BAR_AREA_H))
        by = bar_top + BAR_AREA_H - bh
        d = 0.8 + i * 0.06
        lines.append(f'    <g class="bar-r">')
        lines.append(f'      <rect class="bar" style="animation-delay:{d:.2f}s" x="{bx}" y="{by}" width="{BAR_W}" height="{bh}" rx="3" fill="url(#bar-g)" opacity="0.85"/>')
        lines.append(f'      <text class="lbl" x="{bx + BAR_W//2}" y="{bar_top + BAR_AREA_H + 14}" text-anchor="middle">{month_names[i]}</text>')
        lines.append(f'    </g>')
    
    # Legend
    leg_x = SVG_W - 180
    leg_y = SVG_H - 24
    lines.append(f'    <text class="lbl" x="{leg_x}" y="{leg_y}">Less</text>')
    for i, c in enumerate(["#16161e", "#0e4429", "#006d32", "#26a641", "#39d353"]):
        lines.append(f'    <rect x="{leg_x + 36 + i*14}" y="{leg_y - 9}" width="10" height="10" rx="2" fill="{c}"/>')
    lines.append(f'    <text class="lbl" x="{leg_x + 36 + 5*14}" y="{leg_y}">More</text>')
    
    # Cursor
    lines.append(f'    <rect x="24" y="{SVG_H - 28}" width="8" height="12" fill="#c0caf5" rx="1">')
    lines.append(f'      <animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/>')
    lines.append(f'    </rect>')
    
    lines.append('  </g>')
    lines.append('</svg>')
    
    return '\n'.join(lines)

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: python3 gen-contrib-real.py <username> <output_path>", file=sys.stderr)
        sys.exit(1)
    
    username = sys.argv[1]
    output_path = sys.argv[2]
    
    print(f"Fetching contributions for {username}...")
    calendar = fetch_contributions(username)
    print(f"Got {calendar['totalContributions']} total contributions, {len(calendar['weeks'])} weeks")
    
    print("Generating SVG...")
    svg = generate_svg(calendar, username)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(svg)
    
    print(f"Written to {output_path} ({len(svg)} bytes)")