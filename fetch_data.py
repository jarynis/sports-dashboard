#!/usr/bin/env python3
"""Update EPL dashboard data. Query ESPN by match day, not long date ranges."""
import datetime as dt
import json
import pathlib
import urllib.error
import urllib.parse
import urllib.request

BASE = 'https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard'
TABLE = 'https://site.api.espn.com/apis/v2/sports/soccer/eng.1/standings'

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'HTTP {e.code} from {url}') from e

def stat(entry, *names):
    for name in names:
        for s in entry.get('stats', []):
            if name in (s.get('name'), s.get('abbreviation'), s.get('displayName')):
                return s.get('displayValue', s.get('value', '-'))
    return '-'

def main():
    now = dt.datetime.now(dt.timezone.utc)
    first = now - dt.timedelta(days=28)
    last = now + dt.timedelta(days=60)
    overview = get(BASE)
    calendar = overview.get('leagues', [{}])[0].get('calendar', [])
    days = set()
    for value in calendar:
        try:
            day = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
            if first.date() - dt.timedelta(days=1) <= day.date() <= last.date() + dt.timedelta(days=1):
                days.add(day.strftime('%Y%m%d'))
        except (ValueError, TypeError):
            continue
    # If the calendar format changes, still query a limited set of days.
    if not days:
        days = {(now + dt.timedelta(days=n)).strftime('%Y%m%d') for n in range(-7, 15)}
    events = {e['id']: e for e in overview.get('events', []) if e.get('id')}
    failures = []
    for day in sorted(days):
        try:
            payload = get(BASE + '?dates=' + day)
            for e in payload.get('events', []):
                if e.get('id'):
                    events[e['id']] = e
        except Exception as e:
            failures.append(f'{day}: {e}')
    if not events:
        raise RuntimeError('No fixtures returned; previous published data is preserved. ' + '; '.join(failures[:3]))
    parsed = []
    for event in events.values():
        comp = (event.get('competitions') or [{}])[0]
        teams = comp.get('competitors', [])
        home = next((t for t in teams if t.get('homeAway') == 'home'), None)
        away = next((t for t in teams if t.get('homeAway') == 'away'), None)
        if not home or not away:
            continue
        status = event.get('status') or comp.get('status') or {}
        parsed.append({
            'date': event['date'],
            'home': home.get('team', {}).get('displayName', 'Home'),
            'away': away.get('team', {}).get('displayName', 'Away'),
            'hs': home.get('score', ''),
            'as': away.get('score', ''),
            'done': bool(status.get('type', {}).get('completed')),
        })
    def when(e):
        return dt.datetime.fromisoformat(e['date'].replace('Z', '+00:00'))
    results = sorted((e for e in parsed if e['done']), key=when, reverse=True)[:10]
    fixtures = sorted((e for e in parsed if not e['done'] and when(e) >= now - dt.timedelta(hours=2)), key=when)[:10]
    standings = get(TABLE)
    entries = standings.get('standings', {}).get('entries', [])
    if not entries:
        for child in standings.get('children', []):
            entries.extend(child.get('standings', {}).get('entries', []))
    if not entries:
        raise RuntimeError('Standings response has no entries; previous published data is preserved')
    def rank(e):
        try:
            return int(float(stat(e, 'rank', 'RANK')))
        except (TypeError, ValueError):
            return 999
    entries.sort(key=rank)
    table = [{
        'team': e.get('team', {}).get('displayName', ''),
        'played': stat(e, 'gamesPlayed', 'GP'),
        'wins': stat(e, 'wins', 'W'),
        'draws': stat(e, 'ties', 'draws', 'D'),
        'losses': stat(e, 'losses', 'L'),
        'gd': stat(e, 'pointDifferential', 'GD'),
        'points': stat(e, 'points', 'PTS'),
    } for e in entries]
    if not fixtures and not results:
        raise RuntimeError('No match data to publish')
    output = {'updatedAt': now.isoformat(), 'fixtures': fixtures, 'results': results, 'table': table}
    pathlib.Path(__file__).with_name('data.json').write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f'Saved {len(fixtures)} fixtures, {len(results)} results, {len(table)} table rows')
    if failures:
        print('Warning: some match days could not be fetched:', '; '.join(failures[:5]))

if __name__ == '__main__':
    main()
