"""Apply a prepared summary and BBCode description to one of our Nexus pages and read the result back."""
from pathlib import Path
import argparse
import difflib
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request

API = 'https://api.nexusmods.com/v3/mods/'
SUMMARY_API = 'https://api.nexusmods.com/v2/graphql'
SUMMARY_LIMIT = 240
# Nexus game ID and page ID of every page this tool may change.
PAGES = {'cardvault': (4452, 26), 'framework': (4452, 25), 'milestones': (4452, 33), 'multiplayer': (4452, 28), 'profiler': (4452, 27), 'questchains': (4452, 34), 'vortex': (2295, 2465)}
WRITTEN = {'summary', 'description', 'updated_at'}


def request(url, method='GET', body=None, headers=None):
    data = None if body is None else json.dumps(body).encode('utf-8')
    call = urllib.request.Request(url, data=data, method=method, headers={
        'Accept': 'application/json', 'Content-Type': 'application/json', 'User-Agent': 'MT2-ModFramework-CI', **(headers or {})})
    try:
        with urllib.request.urlopen(call, timeout=45) as response:
            raw = response.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as error:
        # The body can contain account details; endpoint and status identify the failure.
        raise RuntimeError(f'Nexus {method} {url} failed: HTTP {error.code}') from None
    except urllib.error.URLError as error:
        raise RuntimeError(f'Nexus {method} {url} failed: {error.reason}') from None


def canonical(value):
    """Undo what Nexus adds on save: <br /> per line, HTML entities and closing list-item tags."""
    text = re.sub(r'<br\s*/?>', '', value or '', flags=re.I)
    text = html.unescape(text).replace('[/*]', '')
    return '\n'.join(line.strip() for line in text.splitlines() if line.strip())


def prepared(directory):
    summary = ' '.join((directory / 'summary.txt').read_text(encoding='utf-8').split())
    text = (directory / 'description.bbcode.txt').read_text(encoding='utf-8')
    # Generated listings mark their sections with HTML comments, which Nexus would show as text.
    text = re.sub(r'^<!--.*?-->\n', '', text, flags=re.M | re.S).strip()
    if not 0 < len(summary) <= SUMMARY_LIMIT:
        raise ValueError(f'The summary has {len(summary)} characters; Nexus shows {SUMMARY_LIMIT}')
    if not text:
        raise ValueError('The description is empty')
    return summary, text


def read_page(game, page, headers):
    uid = str((game << 32) + page)
    data = request(API + uid, headers=headers)['data']
    if str(data['id']) != uid or str(data['game_scoped_id']) != str(page):
        raise ValueError('Nexus returned a different mod')
    response = request(SUMMARY_API, 'POST', {
        'query': 'query($m: ID!, $g: ID!) { mod(modId: $m, gameId: $g) { uid summary } }',
        'variables': {'m': str(page), 'g': str(game)}}, {'Cache-Control': 'no-cache'})
    mod = (response.get('data') or {}).get('mod')
    if response.get('errors') or not mod or str(mod['uid']) != uid:
        raise RuntimeError('Nexus returned no summary for this mod')
    return data, ' '.join(html.unescape(mod['summary'] or '').split())


def apply(name, directory, publish):
    key = os.environ.get('NEXUSMODS_API_KEY', '').strip()
    if not key:
        raise ValueError('NEXUSMODS_API_KEY is missing')
    headers = {'apikey': key}
    game, page = PAGES[name]
    summary, text = prepared(directory)
    before, old_summary = read_page(game, page, headers)
    print(f"info: {before['name']} {before['version']}")
    lines = lambda head, body: [head, *canonical(body).splitlines()]
    diff = list(difflib.unified_diff(lines(old_summary, before['description']), lines(summary, text), 'nexus', 'prepared', lineterm='', n=0))
    print('\n'.join(diff) or 'info: the page already matches')
    if not diff or not publish:
        return
    request(API + before['id'], 'PATCH', {'summary': summary, 'description': text}, headers)
    after, new_summary = read_page(game, page, headers)
    if new_summary != summary or canonical(after['description']) != canonical(text):
        raise RuntimeError('The page differs from the prepared text after the update; inspect it before retrying')
    changed = [field for field in before if field not in WRITTEN and after.get(field) != before[field]
               and field in ('name', 'version', 'author', 'category', 'tags', 'primary_image', 'gallery_images')]
    if changed:
        raise RuntimeError('The update changed other fields: ' + ', '.join(changed))
    print('info: updated and read back')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('page', choices=sorted(PAGES))
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--publish', action='store_true', help='Write the page; without it only the difference is shown')
    args = parser.parse_args()
    try:
        apply(args.page, args.directory, args.publish)
    except (KeyError, ValueError, OSError, RuntimeError) as error:
        print('error: ' + str(error), file=sys.stderr)
        sys.exit(1)
