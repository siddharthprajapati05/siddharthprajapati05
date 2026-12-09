"""Refresh the monochrome GitHub cards from public GitHub data. No personal token needed in Actions."""
from pathlib import Path
from collections import Counter
from datetime import date, timedelta
import os,json,urllib.request,html,sys,math,io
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
    q='''query($login:String!,$cursor:String){user(login:$login){followers{totalCount} following{totalCount} repositories(first:100,after:$cursor,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false){totalCount pageInfo{hasNextPage endCursor} nodes{stargazerCount languages(first:20,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}} pullRequests{totalCount} issues{totalCount} contributionsCollection{totalCommitContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}'''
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
    return {'repos':repos['totalCount'],'followers':u['followers']['totalCount'],'following':u['following']['totalCount'],'stars':sum(r['stargazerCount'] for r in allrepos),'prs':u['pullRequests']['totalCount'],'issues':u['issues']['totalCount'],'commits':u['contributionsCollection']['totalCommitContributions'],'total':calendar['totalContributions'],'langs':langs,'streak':streak,'best':best,'days':days}
def render(data=None):
    d=data or {}; b=card(5,5,364,250,'04 / GitHub Stats')+card(378,5,345,250,'05 / Top Languages')+card(732,5,362,250,'06 / Contribution Streak')
    for i,(label,key) in enumerate([('Public non-fork repos','repos'),('Followers','followers'),('Following','following'),('Stars earned','stars'),('Pull requests','prs'),('Issues','issues'),('Commits (last year)','commits')]):
        y=77+i*25; b+=txt(24,y,label,15,'#c9c9c9')+txt(347,y,d.get(key,'—'),15,bold=True,anchor='end')
    langs=d.get('langs',{}); total=sum(langs.values()); top=Counter(langs).most_common(4); remainder=total-sum(n for _,n in top)
    if remainder: top.append(('Other',remainder))
    shades=['#ffffff','#b9b9b9','#888888','#5f5f5f','#383838']; b+='<circle cx="465" cy="140" r="55" fill="none" stroke="#333333" stroke-width="19"/>'
    offset=0; circ=2*math.pi*55
    for i,(name,n) in enumerate(top):
        frac=n/total; seg=frac*circ; b+=f'<circle cx="465" cy="140" r="55" fill="none" stroke="{shades[i]}" stroke-width="19" stroke-dasharray="{seg:.3f} {circ-seg:.3f}" stroke-dashoffset="{-offset:.3f}" transform="rotate(-90 465 140)"/>'; offset+=seg
        y=84+i*26; b+=f'<circle cx="544" cy="{y-5}" r="4" fill="{shades[i]}"/>'+txt(555,y,name[:14],13)+txt(705,y,f'{frac:.0%}',13,anchor='end')
    if not top: b+=txt(540,117,'Awaiting refresh',15)+txt(540,140,'No data invented',12,'#aaaaaa')
    b+=txt(397,232,'Public non-fork repositories / bytes',12,'#aaaaaa')
    b+=txt(752,108,str(d.get('streak','—'))+' days' if data else '— days',39,bold=True)+txt(754,132,'Current streak',15,'#cccccc')+txt(754,162,'Longest (last year): '+str(d.get('best','—')),15)+txt(754,187,'Contributions (last year): '+str(d.get('total','—')),15)
    days=d.get('days',[])[-30:]; mx=max((n for _,n in days),default=0)
    if days:
        pts=[(754+i*10.5,232-25*n/max(1,mx)) for i,(_,n) in enumerate(days)]; b+='<polyline points="'+' '.join(f'{x},{y}' for x,y in pts)+'" fill="none" stroke="#ffffff" stroke-width="1.8"/>'
        x,y=pts[-1]; b+=f'<circle cx="{x}" cy="{y}" r="3" fill="#ffffff"/>'
    else: b+=line(754,232,1070,232)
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
if __name__=='__main__':
    if '--placeholder' in sys.argv: render(); trophies(True)
    else: render(fetch()); trophies()
