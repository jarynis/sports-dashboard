#!/usr/bin/env python3
"""Separate NBA fetch job; does not alter Premier League files."""
import datetime as dt, json, pathlib, urllib.request, urllib.error
BASE='https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard'
STAND='https://site.api.espn.com/apis/v2/sports/basketball/nba/standings'
def get(url):
 req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
 with urllib.request.urlopen(req,timeout=30) as response:return json.load(response)
def stat(e,*names):
 for n in names:
  for x in e.get('stats',[]):
   if n in (x.get('name'),x.get('abbreviation'),x.get('displayName')):return x.get('displayValue',x.get('value','-'))
 return '-'
def main():
 now=dt.datetime.now(dt.timezone.utc); overview=get(BASE)
 cal=overview.get('leagues',[{}])[0].get('calendar',[]); dates=set()
 for x in cal:
  try:
   d=dt.datetime.fromisoformat(x.replace('Z','+00:00'))
   if now-dt.timedelta(days=10)<=d<=now+dt.timedelta(days=16):dates.add(d.strftime('%Y%m%d'))
  except (ValueError,TypeError):pass
 if not dates:dates={(now+dt.timedelta(days=n)).strftime('%Y%m%d') for n in range(-10,17)}
 events={e['id']:e for e in overview.get('events',[]) if e.get('id')}; errors=[]
 for date in sorted(dates):
  try:
   for e in get(BASE+'?dates='+date).get('events',[]):
    if e.get('id'):events[e['id']]=e
  except Exception as ex:errors.append(f'{date}: {ex}')
 games=[]
 for e in events.values():
  c=(e.get('competitions') or [{}])[0];teams=c.get('competitors',[])
  h=next((t for t in teams if t.get('homeAway')=='home'),None);a=next((t for t in teams if t.get('homeAway')=='away'),None)
  if not h or not a:continue
  st=e.get('status') or c.get('status') or {};kind=st.get('type',{})
  games.append(dict(date=e['date'],home=h.get('team',{}).get('displayName','Home'),away=a.get('team',{}).get('displayName','Away'),hs=h.get('score',''),**{'as':a.get('score','')},state=kind.get('state','pre'),done=kind.get('completed',False)))
 def when(e):return dt.datetime.fromisoformat(e['date'].replace('Z','+00:00'))
 fixtures=sorted((e for e in games if not e['done'] and when(e)>=now-dt.timedelta(hours=5)),key=when)[:12]
 results=sorted((e for e in games if e['done']),key=when,reverse=True)[:12]
 raw=get(STAND); entries=raw.get('standings',{}).get('entries',[])
 if not entries:
  for child in raw.get('children',[]):entries.extend(child.get('standings',{}).get('entries',[]))
 if not entries:raise RuntimeError('NBA standings missing: not overwriting existing data')
 def rank(e):
  try:return float(stat(e,'playoffSeed','rank','RANK'))
  except (ValueError,TypeError):return 999
 entries.sort(key=lambda e:(e.get('team',{}).get('displayName','')))
 table=[dict(team=e.get('team',{}).get('displayName',''),played=stat(e,'gamesPlayed','GP'),wins=stat(e,'wins','W'),draws='-',losses=stat(e,'losses','L'),pct=stat(e,'winPercent','PCT'),streak=stat(e,'streak','STRK')) for e in entries]
 if not games:raise RuntimeError('No NBA games returned: not overwriting existing data')
 output=dict(updatedAt=now.isoformat(),fixtures=fixtures,results=results,table=table)
 pathlib.Path(__file__).with_name('nba_data.json').write_text(json.dumps(output,indent=2,ensure_ascii=False))
 print(f'NBA: {len(fixtures)} upcoming/live, {len(results)} results, {len(table)} standings; {len(errors)} date errors')
if __name__=='__main__':main()
