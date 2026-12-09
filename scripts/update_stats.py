"""Refresh the monochrome GitHub cards from public GitHub data. No personal token needed in Actions."""
from pathlib import Path
from collections import Counter
from datetime import date, timedelta
import os,json,urllib.request,html,sys,math,io,re,time,urllib.parse
ROOT=Path(__file__).resolve().parents[1]; A=ROOT/'assets'; A.mkdir(exist_ok=True)
USER=os.getenv('PROFILE_USERNAME','siddharthprajapati05')
def esc(s): return html.escape(str(s))
def txt(x,y,s,size=18,fill='#eeeeee',bold=False,anchor='start'):
    return f'<text x="{x}" y="{y}" font-family="DejaVu Sans,Arial,sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" fill="{fill}" text-anchor="{anchor}">{esc(s)}</text>'
def line(x,y,xx,yy,c='#444444'):
    return f'<path d="M{x} {y}L{xx} {yy}" stroke="{c}" fill="none"/>'
def card(x,y,w,h,title):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="15" fill="#101010" stroke="#6a6a6a"/>'+txt(x+19,y+32,title,19,bold=True)+line(x+19,y+48,x+w-19,y+48)
def svg(w,h,body): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" rx="16" fill="#060606"/>{body}</svg>'
def get(url,data=None,token=None):
    headers={'User-Agent':'Obsidian-profile','Accept':'application/vnd.github+json'}
    if token: headers['Authorization']='Bearer '+token
    if data is not None: headers['Content-Type']='application/json'
    with urllib.request.urlopen(urllib.request.Request(url,data=json.dumps(data).encode() if data is not None else None,headers=headers),timeout=30) as r: return r.read()
def graph(query,variables):
    res=json.loads(get('https://api.github.com/graphql',{'query':query,'variables':variables},os.environ['GITHUB_TOKEN']))
    if res.get('errors'): raise RuntimeError(str(res['errors']))
    return res['data']['user']
def fetch():
    q='''query($login:String!,$cursor:String){user(login:$login){followers{totalCount} following{totalCount} publicRepos:repositories(privacy:PUBLIC,ownerAffiliations:OWNER){totalCount} repositories(first:100,after:$cursor,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false){totalCount pageInfo{hasNextPage endCursor} nodes{stargazerCount languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}} pullRequests{totalCount} issues{totalCount} contributionsCollection{totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'''
    u=graph(q,{'login':USER,'cursor':None}); repos=u['repositories']; allrepos=list(repos['nodes']); p=repos['pageInfo']
    while p['hasNextPage']:
        r=graph(q,{'login':USER,'cursor':p['endCursor']})['repositories']; allrepos+=r['nodes'];p=r['pageInfo']
    langs=Counter()
    for r in allrepos:
        for e in r['languages']['edges']: langs[e['node']['name']]+=e['size']
    calendar=u['contributionsCollection']['contributionCalendar']; days=sorted((date.fromisoformat(d['date']),d['contributionCount']) for w in calendar['weeks'] for d in w['contributionDays']);
    # Calendar covers the latest year; current streak allows the current day to be empty.
    today=date.today(); days=[(d,n) for d,n in days if d<=today]; streak=best=run=0; prev=None
    for d,n in days:
        run=(run+1 if prev==d-timedelta(days=1) else 1) if n else 0; best=max(best,run); prev=d
    if days:
        end=today if dict(days).get(today,0)>0 else today-timedelta(days=1); m=dict(days)
        while m.get(end,0)>0: streak+=1; end-=timedelta(days=1)
    return {'repos':u['publicRepos']['totalCount'],'followers':u['followers']['totalCount'],'following':u['following']['totalCount'],'stars':sum(r['stargazerCount'] for r in allrepos),'prs':u['pullRequests']['totalCount'],'issues':u['issues']['totalCount'],'commits':u['contributionsCollection']['totalCommitContributions'],'total':calendar['totalContributions'],'langs':langs,'streak':streak,'best':best,'days':days}
def render(data=None):
    d=data or {}; b=card(5,5,364,250,'04 / GitHub Stats')+card(378,5,345,250,'05 / Top Languages')+card(732,5,362,250,'06 / Contribution Streak')
    for i,(label,key) in enumerate([('Public repositories','repos'),('Followers','followers'),('Following','following'),('Stars earned','stars'),('Pull requests','prs'),('Issues','issues'),('Commits (last year)','commits')]):
        y=77+i*25; b+=txt(24,y,label,15,'#c9c9c9')+txt(347,y,d.get(key,'—'),15,bold=True,anchor='end')
    langs=d.get('langs',{}); total=sum(langs.values()); top=Counter(langs).most_common(4); remainder=total-sum(n for _,n in top)
    if remainder: top.append(('Other',remainder))
    shades=['#ffffff','#b9b9b9','#888888','#5f5f5f','#383838']; b+='<circle cx="465" cy="140" r="55" fill="none" stroke="#333333" stroke-width="19"/>'
    offset=0; circ=2*math.pi*55
    for i,(name,n) in enumerate(top):
        frac=n/total; seg=frac*circ; b+=f'<circle cx="465" cy="140" r="55" fill="none" stroke="{shades[i]}" stroke-width="19" stroke-dasharray="{seg:.3f} {circ-seg:.3f}" stroke-dashoffset="{-offset:.3f}" transform="rotate(-90 465 140)"/>'; offset+=seg
        y=84+i*26; b+=f'<circle cx="544" cy="{y-5}" r="4" fill="{shades[i]}"/>'+txt(555,y,name[:14],13)+txt(705,y,f'{frac:.0%}',13,anchor='end')
    if not top: b+=txt(540,117,'No language data' if 'langs' in d else 'Refresh required',15)+txt(540,140,'See Actions tab',12,'#aaaaaa')
    b+=txt(397,232,'Public non-fork repositories / bytes',12,'#aaaaaa')
    b+=txt(752,108,str(d.get('streak','—'))+' days' if data else '— days',39,bold=True)+txt(754,132,'Current streak',15,'#cccccc')+txt(754,162,'Longest (last year): '+str(d.get('best','—')),15)+txt(754,187,'Contributions (last year): '+str(d.get('total','—')),15)
    days=d.get('days',[])[-30:]; mx=max((n for _,n in days),default=0)
    if days:
        pts=[(754+i*10.5,232-25*n/max(1,mx)) for i,(_,n) in enumerate(days)]; b+='<polyline points="'+' '.join(f'{x},{y}' for x,y in pts)+'" fill="none" stroke="#ffffff" stroke-width="1.8"/>'
        x,y=pts[-1]; b+=f'<circle cx="{x}" cy="{y}" r="3" fill="#ffffff"/>'
    else: b+=txt(754,232,'Calendar refresh required',13,'#aaaaaa')
    (A/'stats.svg').write_text(svg(1100,260,b))
def trophies(placeholder=False):
    if not placeholder:
        try:
            import cairosvg
            from PIL import Image,ImageOps
            raw=get(f'https://github-profile-trophy.vercel.app/?username={USER}&theme=darkhub&no-frame=true&no-bg=true&margin-w=6&column=4')
            if b'<svg' not in raw: raise ValueError('Trophy response is not SVG')
            if b'error' in raw.lower() or b'rate limit' in raw.lower(): raise ValueError('Trophy provider error')
            png=cairosvg.svg2png(bytestring=raw,output_width=660)
            src=Image.open(io.BytesIO(png)).convert('RGBA'); bg=Image.new('RGBA',src.size,(16,16,16,255)); bg.alpha_composite(src); gray=ImageOps.grayscale(bg.convert('RGB')); gray.save(A/'trophies.png'); return
        except Exception as e: print('Trophy refresh skipped:',e,file=sys.stderr)
    if not (A/'trophies.png').exists():
        import cairosvg
        b=card(5,5,650,120,'07 / GitHub Trophies')+txt(24,85,'Awaiting trophy provider refresh',17,'#cccccc')
        cairosvg.svg2png(bytestring=svg(660,130,b).encode(),write_to=str(A/'trophies.png'))


def rest(path):
    url='https://api.github.com'+path
    try:
        return json.loads(get(url,token=os.getenv('GITHUB_TOKEN')))
    except Exception:
        return json.loads(get(url))

def public_calendar():
    from bs4 import BeautifulSoup
    raw=get(f'https://github.com/users/{USER}/contributions')
    soup=BeautifulSoup(raw,'html.parser')
    tips={el.get('for'):el.get_text(' ',strip=True) for el in soup.select('tool-tip[for]')}
    days={}
    for el in soup.select('[data-date]'):
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',el.get('data-date','')): continue
        count=el.get('data-count')
        if count is None:
            label=tips.get(el.get('id'),el.get('aria-label','') or el.get_text(' ',strip=True))
            match=re.search(r'\b(No|[\d,]+) contributions?\b',label,re.I)
            if not match: continue
            count=0 if match[1].lower()=='no' else int(match[1].replace(',',''))
        days[date.fromisoformat(el['data-date'])]=int(count)
    if len(days)<350: raise RuntimeError('Incomplete public contribution calendar')
    today=date.today(); days={d:n for d,n in days.items() if d<=today}
    if max(days)<today-timedelta(days=1): raise RuntimeError('Public contribution calendar is stale')
    streak=best=run=0; prev=None
    for d,n in sorted(days.items()):
        run=(run+1 if prev==d-timedelta(days=1) else 1) if n else 0
        best=max(best,run); prev=d
    end=today if days.get(today,0)>0 else today-timedelta(days=1)
    while days.get(end,0)>0: streak+=1; end-=timedelta(days=1)
    return dict(days=sorted(days.items()),streak=streak,best=best,total=sum(days.values()))

def fetch_rest():
    d={}; u=rest('/users/'+USER)
    d.update(repos=u['public_repos'],followers=u['followers'],following=u['following'])
    try:
        repos=[]; page=1
        while True:
            batch=rest(f'/users/{USER}/repos?type=owner&per_page=100&page={page}')
            if not isinstance(batch,list): raise RuntimeError('Invalid repository response')
            repos.extend(batch)
            if len(batch)<100: break
            page+=1
        own=[r for r in repos if not r['fork'] and not r.get('private')]
        d['stars']=sum(r['stargazers_count'] for r in own)
        langs=Counter()
        for r in own:
            lang=rest('/repos/'+urllib.parse.quote(r['full_name'],safe='/')+'/languages')
            langs.update({k:v for k,v in lang.items() if isinstance(v,int)})
        d['langs']=langs
    except Exception as e: print('Language refresh unavailable:',e,file=sys.stderr)
    for key,kind in [('prs','pr'),('issues','issue')]:
        try:
            q=urllib.parse.urlencode({'q':f'author:{USER} is:{kind}'})
            d[key]=rest('/search/issues?'+q)['total_count']
        except Exception as e: print(key,'unavailable:',e,file=sys.stderr)
    try: d.update(public_calendar())
    except Exception as e: print('Calendar unavailable:',e,file=sys.stderr)
    return d

def local_milestones(d):
    import cairosvg
    b=card(5,5,650,144,'07 / Verified public milestones')
    vals=[('Repositories','repos'),('Followers','followers'),('Stars','stars'),('Contributions','total')]
    for i,(label,key) in enumerate(vals):
        x=86+i*162; y=91
        b+=f'<path d="M{x-19} {y-18}L{x} {y-29}L{x+19} {y-18}V{y+4}L{x} {y+15}L{x-19} {y+4}Z" stroke="#aaaaaa" fill="#202020"/>'
        b+=txt(x,y+1,d.get(key,'—'),13,bold=True,anchor='middle')+txt(x,129,label,12,anchor='middle')
    cairosvg.svg2png(bytestring=svg(660,154,b).encode(),write_to=str(A/'trophies.png'))

def load_cache():
    path=A/'stats-data.json'
    if not path.exists():return {}
    data=json.loads(path.read_text())
    if 'days' in data:data['days']=[(date.fromisoformat(day),n) for day,n in data['days']]
    return data

def save_cache(d):
    (A/'stats-data.json').write_text(json.dumps(d,default=lambda x:x.isoformat(),indent=2))

def refresh():
    old=load_cache()
    try:
        fresh=fetch()
    except Exception as e:
        print('GraphQL unavailable; using public REST and calendar:',e,file=sys.stderr)
        fresh=fetch_rest()
    merged={**old,**fresh}
    # Preserve last successful values when one endpoint temporarily fails.
    render(merged); save_cache(merged)
    # Always create a truthful fallback before attempting third-party trophies.
    local_milestones(merged)
    trophies()
    if 'langs' not in fresh or 'days' not in fresh:
        print('::warning::Partial refresh: some data could not be retrieved. Previous values, if available, were preserved.')

if __name__=='__main__':
    if '--placeholder' in sys.argv: render(); local_milestones({})
    else: refresh()
