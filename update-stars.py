#!/usr/bin/env python3
"""
Update star/fork counts in project SVG cards.
Fetches from GitHub API, replaces count-up animation with static numbers.
Usage: python3 update-stars.py <output_dir>
"""
import json
import sys
import os
import re
import urllib.request

REPOS = [
    ("ComposeOps", "project-composeops.svg"),
    ("FOSS-Atlas", "project-foss-atlas.svg"),
    ("MediaFlow", "project-mediaflow.svg"),
    ("axonhub", "project-axonhub.svg"),
]

def fetch_repo(owner, repo):
    """Fetch repo stats from GitHub API."""
    token = os.environ.get('GITHUB_TOKEN', '')
    headers = {'Accept': 'application/vnd.github.v3+json'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    
    url = f'https://api.github.com/repos/{owner}/{repo}'
    req = urllib.request.Request(url, headers=headers)
    
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read())
    
    return {
        'stars': data.get('stargazers_count', 0),
        'forks': data.get('forks_count', 0)
    }

def update_svg(svg_path, stars, forks):
    """Replace count-up animation with static star/fork numbers."""
    with open(svg_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find and replace the count-up group (multiple text elements with SMIL set)
    # Pattern: <g font-family...> ... </g> containing the star count animation
    star_pattern = r'(<g font-family="\'SF Mono\',monospace" font-size="13" fill="#c0caf5">).*?(</g>)'
    
    # Build static text element
    static_star = f'<text x="256" y="36" font-family="\'SF Mono\',monospace" font-size="13" fill="#c0caf5">{stars}</text>'
    
    content = re.sub(star_pattern, static_star, content, flags=re.DOTALL)
    
    # Update fork count (simple text replacement)
    # Find the fork number after 🍴
    fork_pattern = r'(🍴</text>\s*<text[^>]*>)(\d+)(</text>)'
    content = re.sub(fork_pattern, rf'\g<1>{forks}\g<3>', content)
    
    with open(svg_path, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Usage: python3 update-stars.py <output_dir>", file=sys.stderr)
        sys.exit(1)
    
    output_dir = sys.argv[1]
    owner = 'StanlySGY'
    
    for repo_name, svg_file in REPOS:
        svg_path = os.path.join(output_dir, svg_file)
        if not os.path.exists(svg_path):
            print(f"WARNING: {svg_path} not found, skipping", file=sys.stderr)
            continue
        
        try:
            stats = fetch_repo(owner, repo_name)
            print(f"{repo_name}: ★{stats['stars']} 🍴{stats['forks']}")
            update_svg(svg_path, stats['stars'], stats['forks'])
        except Exception as e:
            print(f"ERROR updating {repo_name}: {e}", file=sys.stderr)
    
    print("Done.")