"""Rebuild dist/data.json from nflverse schedules and play-by-play; Python 3.10+, pandas, numpy."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfileobj
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SEASONS = range(2000, 2026)
MINUTES = (15, 10, 5, 2, 1)
THRESHOLDS = (.70, .80, .90, .95)
BASE = 'https://github.com/nflverse/nflverse-data/releases/download/pbp/'
PINS = json.loads((Path(__file__).with_name('source-pins.json')).read_text())
SCHEDULE = PINS['schedule']
PLAY_TYPES = {'pass','run','punt','kickoff','field_goal','extra_point','qb_kneel','qb_spike'}
COLUMNS = ['game_id','play_id','qtr','quarter_seconds_remaining','time','home_wp','away_wp',
           'posteam','posteam_score','defteam_score','desc','play_type']
RELOCATIONS = {'STL':'LA','OAK':'LV','SD':'LAC','JAC':'JAX'}
NAMES = dict(ARI='Arizona Cardinals', ATL='Atlanta Falcons', BAL='Baltimore Ravens',
    BUF='Buffalo Bills', CAR='Carolina Panthers', CHI='Chicago Bears', CIN='Cincinnati Bengals',
    CLE='Cleveland Browns', DAL='Dallas Cowboys', DEN='Denver Broncos', DET='Detroit Lions',
    GB='Green Bay Packers', HOU='Houston Texans', IND='Indianapolis Colts', JAX='Jacksonville Jaguars',
    KC='Kansas City Chiefs', LA='Los Angeles Rams', LAC='Los Angeles Chargers',
    LV='Las Vegas Raiders', MIA='Miami Dolphins', MIN='Minnesota Vikings',
    NE='New England Patriots', NO='New Orleans Saints', NYG='New York Giants',
    NYJ='New York Jets', PHI='Philadelphia Eagles', PIT='Pittsburgh Steelers',
    SEA='Seattle Seahawks', SF='San Francisco 49ers', TB='Tampa Bay Buccaneers',
    TEN='Tennessee Titans', WAS='Washington Commanders')

def fetch(job):
    url,path=job
    if not path.is_file():
        temp=path.with_suffix('.partial')
        with urlopen(Request(url,headers={'User-Agent':'Sunday Scar Tissue research'}),timeout=90) as response, temp.open('wb') as sink:
            copyfileobj(response,sink)
        temp.replace(path)
    digest=sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda:source.read(1024*1024),b''):
            digest.update(chunk)
    if digest.hexdigest()!=PINS['sha256'][path.name]:
        raise ValueError(f'Source changed: {path.name}. Compare the updated release before rebuilding.')
    return path

def current(team):
    return RELOCATIONS.get(team,team)

def rounded(value):
    return round(float(value),6) if np.isfinite(value) else None

def compute(cache):
    work=[(SCHEDULE,cache/'games.csv')]+[(BASE+f'play_by_play_{s}.csv.gz',cache/f'play_by_play_{s}.csv.gz') for s in SEASONS]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch,work))
    sched=pd.read_csv(cache/'games.csv')
    sched=sched[sched.season.isin(SEASONS)].dropna(subset=['away_score','home_score'])
    assert sched.game_id.is_unique
    games_by_id={r.game_id:r for r in sched.itertuples(index=False)}
    sm={(team,m,t):[0,0,0] for team in NAMES for m in MINUTES for t in THRESHOLDS}
    teams={team:dict(id=team,name=name,games=0,losses=0,lateChances=0,letdowns=0,rate=0,
                     playoffLetdowns=0,pain=0) for team,name in NAMES.items()}
    dallas_games=[]
    losses=[];seen=set()
    for season in SEASONS:
        df=pd.read_csv(cache/f'play_by_play_{season}.csv.gz',usecols=COLUMNS,low_memory=False)
        df=df[df.play_type.isin(PLAY_TYPES)&df.posteam.notna()&df.home_wp.between(0,1)&
              df.away_wp.between(0,1)&df.quarter_seconds_remaining.notna()&df.qtr.ge(1)]
        for gid,group in df.groupby('game_id',sort=False):
            if gid not in games_by_id: continue
            assert gid not in seen
            g=games_by_id[gid]
            group=group.sort_values('play_id',kind='stable')
            qtr=group.qtr.to_numpy()
            remaining=group.quarter_seconds_remaining.to_numpy()
            lateidx=np.flatnonzero(qtr>=4)
            if not len(lateidx): continue
            seen.add(gid)
            seconds=np.where(qtr[lateidx]>4,0,remaining[lateidx])
            hit_indices=[lateidx[seconds<=60*m] for m in MINUTES]
            assert group.play_id.is_monotonic_increasing
            for side in ('home','away'):
                is_home=side=='home'; other='away' if is_home else 'home'
                team=current(getattr(g,side+'_team')); opp=current(getattr(g,other+'_team'))
                team_score=int(getattr(g,side+'_score')); opp_score=int(getattr(g,other+'_score'))
                assert team in NAMES and opp in NAMES
                won=team_score>opp_score; tied=team_score==opp_score
                lost=not(won or tied); post=g.game_type!='REG'
                agg=teams[team];agg['games']+=1;agg['losses']+=int(lost)
                probs=group[side+'_wp'].to_numpy()
                winning_peak_idx=lateidx[np.argmax(probs[lateidx])]
                peak=probs[winning_peak_idx]
                peaks=[float(np.max(probs[k])) if len(k) else np.nan for k in hit_indices]
                for m,val in zip(MINUTES,peaks):
                    for t in THRESHOLDS:
                        if val>=t:
                            case=sm[team,m,t]
                            case[0]+=1;case[1]+=int(lost);case[2]+=int(tied)
                crossed=peak>=.75
                agg['lateChances']+=int(crossed)
                if team=='DAL':
                    played=date.fromisoformat(g.gameday)
                    occasions=[]
                    if played.month==11 and played.weekday()==3 and 22<=played.day<=28:
                        occasions.append('thanksgiving')
                    if g.div_game==1:
                        occasions.append('division')
                    if post:
                        occasions.append('playoffs')
                    levels=[sum(val>=t for t in THRESHOLDS) for val in peaks]
                    result='win' if won else 'tie' if tied else 'loss'
                    dallas_games.append(dict(id=gid,occasions=occasions,levels=levels,result=result))
                if not lost: continue
                pain=max(0.,100*(2*peak-1))*(2 if post else 1)
                if crossed:
                    agg['letdowns']+=1;agg['playoffLetdowns']+=int(post);agg['pain']+=pain
                if team!='DAL' and peak<min(THRESHOLDS): continue
                play=group.iloc[winning_peak_idx]
                # A model probability can exceed 50 percent even at a tied score.
                pre_margin=play.posteam_score-play.defteam_score
                if current(play.posteam)!=team: pre_margin=-pre_margin
                event=dict(id=gid,season=int(g.season),date=g.gameday,stage=g.game_type,week=int(g.week),
                    team=team,opp=opp,home=is_home,teamScore=team_score,oppScore=opp_score,
                    peak=rounded(peak),opening=rounded(probs[0]),quarter=int(play.qtr),clock=str(play.time),
                    description=str(play.desc),margin=int(pre_margin) if pd.notna(pre_margin) else None,
                    pain=round(pain,2),letdown=bool(crossed),peaks=[rounded(v) for v in peaks],
                    playId=int(play.play_id),pfr=str(g.pfr) if pd.notna(g.pfr) else None)
                if team=='DAL':
                    # At most 29 chronological observations from the actual Q4/OT plays, including peak.
                    sample=np.unique(np.append(lateidx[np.linspace(0,len(lateidx)-1,min(28,len(lateidx))).round().astype(int)],winning_peak_idx))
                    event['trace']=[[int(qtr[k]),int(remaining[k]),rounded(probs[k])] for k in sample]
                losses.append(event)
    for t in teams.values():
        t['rate']=rounded(t['letdowns']/t['lateChances']) if t['lateChances'] else None
        t['pain']=round(t['pain'],2)
    scenarios=[dict(team=team,minutes=m,threshold=t,chances=counts[0],losses=counts[1],ties=counts[2])
               for (team,m,t),counts in sm.items()]
    missing=sorted(set(games_by_id)-seen)
    meta=dict(startSeason=2000,endSeason=2025,seasons=26,minutes=list(MINUTES),thresholds=list(THRESHOLDS),
              gamesAnalyzed=len(seen),scheduledFinals=len(games_by_id),missingGameIds=missing,
              observedTeamGames=2*len(seen),franchises=len(teams),license='CC BY 4.0 (nflverse-data)',
              source='https://github.com/nflverse/nflverse-data/releases/tag/pbp',scheduleSource=SCHEDULE,
              dictionary='https://nflreadr.nflverse.com/articles/dictionary_pbp.html',
              model='https://www.nflfastr.com/reference/calculate_win_probability.html',
              lateCutoff='First pre-play crossing at or after the selected clock cutoff in Q4; all OT plays eligible. One chance per team per game, including ties.',
              playTypes=sorted(PLAY_TYPES),traceUnit='[quarter, seconds remaining in that quarter, pre-play team win probability]',
              painFormula='max(0, 100 × (2 × late peak probability − 1)); double for postseason. Team pain sums qualifying losses at 75%.')
    assert sum(t['games'] for t in teams.values())==2*len(seen)
    assert all(s['chances']>=s['losses']+s['ties'] for s in scenarios)
    assert len(scenarios)==32*len(MINUTES)*len(THRESHOLDS)
    for s in [s for s in scenarios if s['team']=='DAL']:
        expected=sum(e['team']=='DAL' and e['peaks'][MINUTES.index(s['minutes'])] is not None and e['peaks'][MINUTES.index(s['minutes'])]>=s['threshold'] for e in losses)
        assert expected==s['losses'],(s,expected)
    return dict(meta=meta,teams=list(teams.values()),scenarios=scenarios,
                dallasGames=sorted(dallas_games,key=lambda game:game['id']),
                games=sorted(losses,key=lambda g:(g['date'],g['id'])))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache',type=Path,required=True);p.add_argument('--output',type=Path,default=ROOT/'dist/data.json')
    opts=p.parse_args();opts.cache.mkdir(parents=True,exist_ok=True)
    j=compute(opts.cache);opts.output.parent.mkdir(parents=True,exist_ok=True)
    b=(json.dumps(j,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n').encode()
    opts.output.write_bytes(b);print(json.dumps(j['meta'],indent=2));print('SHA256',sha256(b).hexdigest())
