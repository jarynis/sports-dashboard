#!/usr/bin/env python3
"""Download public EPL match and table data into same-origin data.json."""
import json, urllib.request, datetime, pathlib
BASE='https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard'
TABLE='https://site.api.espn.com/apis/v2/sports/soccer/eng.1/standings'
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; EPLDashboard/1.0)','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=35) as response:return json.load(response)
def stat(e,*names):
    for n in names:
        for s in e.get('stats',[]):
            if n in (s.get('name'),s.get('abbreviation'),s.get('displayName')):return s.get('displayValue',s.get('value','-'))
    return '-'
def main():
    now=datetime.datetime.now(datetime.timezone.utc)
    a=(now-datetime.timedelta(days=28)).strftime('%Y%m%d');b=(now+datetime.timedelta(days=60)).strftime('%Y%m%d')
    raw=get(f'{BASE}?dates={a}-{b}&limit=500')
    events=[]
    for e in raw.get('events',[]):
        c=(e.get('competitions') or [{}])[0]
        teams=c.get('competitors') or []
        h=next((t for t in teams if t.get('homeAway')=='home'),None)
        v=next((t for t in teams if t.get('homeAway')=='away'),None)
        if not h or not v:continue
        status=e.get('status') or c.get('status') or {}
        done=status.get('type',{}).get('completed',False)
        events.append(dict(date=e['date'],home=h.get('team',{}).get('displayName','Home'),away=v.get('team',{}).get('displayName','Away'),hs=h.get('score',''),as_=v.get('score',''),done=done))
    for e in events:e['as']=e.pop('as_')
    def dt(e):return datetime.datetime.fromisoformat(e['date'].replace('Z','+00:00'))
    results=sorted((e for e in events if e['done']),key=dt,reverse=True)[:10]
    fixtures=sorted((e for e in events if not e['done'] and dt(e)>=now-datetime.timedelta(hours=2)),key=dt)[:10]
    t=get(TABLE)
    entries=t.get('standings',{}).get('entries',[])
    if not entries:
        for child in t.get('children',[]):entries.extend(child.get('standings',{}).get('entries',[]))
    if not entries:raise RuntimeError('Standings unavailable: refusing to overwrite previous data')
    def rank(e):
        try:return int(float(stat(e,'rank','RANK')))
        except (ValueError,TypeError):return 999
    entries.sort(key=rank)
    table=[dict(team=e.get('team',{}).get('displayName',''),played=stat(e,'gamesPlayed','GP'),wins=stat(e,'wins','W'),draws=stat(e,'ties','draws','D'),losses=stat(e,'losses','L'),gd=stat(e,'pointDifferential','GD'),points=stat(e,'points','PTS')) for e in entries]
    if not events:raise RuntimeError('No events returned: refusing to overwrite previous data')
    out=dict(updatedAt=now.isoformat(),fixtures=fixtures,results=results,table=table)
    pathlib.Path(__file__).with_name('data.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Saved',len(fixtures),'fixtures,',len(results),'results,',len(table),'table rows')
if __name__=='__main__':main()
