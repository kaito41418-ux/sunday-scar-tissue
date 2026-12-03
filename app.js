'use strict';
const el = id => document.getElementById(id);
const formatRate = (losses, games) => games ? (100 * losses / games).toFixed(1) + '%' : '—';
const state = { team: 'DAL', minutes: 5, threshold: .80, expanded: false, gameLimit: 4 };
let data;
function make(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}
function actions(place, field, values, label) {
  values.forEach(value => {
    const button = make('button', label(value));
    button.type = 'button';
    button.dataset.value = value;
    button.addEventListener('click', () => {
      state[field] = value;
      state.gameLimit = 4;
      render();
    });
    el(place).append(button);
  });
}
function choose(team) {
  state.team = team;
  el('team').value = team;
  render();
}
function interval(losses, n) {
  if (!n) return '';
  const p = losses / n, z = 1.96, d = 1 + z * z / n;
  const mid = (p + z*z / (2*n))/d, radius = z*Math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d;
  return '95% interval ' + (100*Math.max(0,mid-radius)).toFixed(1) + '–' + (100*Math.min(1,mid+radius)).toFixed(1) + '%.';
}
function chart(ranking) {
  const box = el('bar-list');
  box.replaceChildren();
  const indexes = state.expanded ? ranking.map((_,i)=>i) :
    [...new Set([0,1,2,...ranking.flatMap((r,i)=>r.team===state.team||r.team==='DAL'?[i]:[]),ranking.length-1])].sort((a,b)=>a-b);
  let last = -1;
  for (const index of indexes) {
    const row = ranking[index], team = data.teams.find(t=>t.id===row.team);
    if (index!==last+1) {
      const separator = make('div','· · ·','chart-gap');
      separator.setAttribute('aria-hidden','true');
      box.append(separator);
    }
    last = index;
    const button = make('button',undefined,'barrow'+(row.team===state.team?' current':''));
    button.type='button';
    button.setAttribute('aria-label',team.name+', '+row.losses+' losses in '+row.chances+' games. Select team.');
    button.setAttribute('aria-pressed',String(row.team===state.team));
    button.title=team.name+' · '+row.losses+' of '+row.chances;
    const track=make('span',undefined,'bartrack'), bar=make('i');
    bar.style.width= Math.min(100,100*row.rate/Math.max(.001,ranking[0].rate))+'%';
    track.append(bar);
    button.append(make('span',String(index+1).padStart(2,'0')+'  '+row.team),track,make('b',formatRate(row.losses,row.chances)));
    button.onclick=()=>choose(row.team);
    box.append(button);
  }
  el('expand').setAttribute('aria-expanded',String(state.expanded));
  el('expand').textContent=state.expanded?'Show selected ranks':'Show all 32 teams';
}
function drawTrace(trace) {
  const ns='http://www.w3.org/2000/svg';
  const svg=document.createElementNS(ns,'svg');
  svg.setAttribute('viewBox','0 0 600 90');
  svg.setAttribute('class','trace');
  svg.setAttribute('preserveAspectRatio','none');
  svg.setAttribute('role','img');
  svg.setAttribute('aria-label','Dallas win probability over sampled fourth-quarter and overtime plays, in sequence');
  const coords=trace.map((s,i)=>[2+596*i/(trace.length-1||1),86-82*s[2]].join(','));
  const half=document.createElementNS(ns,'line');
  for(const [k,v] of Object.entries({x1:0,x2:600,y1:45,y2:45,stroke:'#526474','stroke-dasharray':'3 4'})) half.setAttribute(k,v);
  const line=document.createElementNS(ns,'polyline');
  for(const [k,v] of Object.entries({points:coords.join(' '),fill:'none',stroke:'#ff9052','stroke-width':'3','vector-effect':'non-scaling-stroke'}))line.setAttribute(k,v);
  svg.append(half,line);
  return svg;
}
const stageNames={WC:'Wild Card',DIV:'Divisional',CON:'Conference final',SB:'Super Bowl'};
function cases() {
  const index=data.meta.minutes.indexOf(state.minutes);
  const group=el('dallas-group').value;
  const archive=data.dallasGames.filter(game=>group==='all'||game.occasions.includes(group));
  const thresholdIndex=data.meta.thresholds.indexOf(state.threshold);
  const qualifying=archive.filter(game=>game.levels[index]>thresholdIndex);
  const lossIds=new Set(qualifying.filter(game=>game.result==='loss').map(game=>game.id));
  const ties=qualifying.filter(game=>game.result==='tie').length;
  const games=data.games.filter(g=>g.team==='DAL'&&lossIds.has(g.id))
    .sort((a,b)=>b.peaks[index]-a.peaks[index]||a.date.localeCompare(b.date));
  const groupName={all:'Dallas',thanksgiving:'Thanksgiving',division:'division',playoffs:'playoff'}[group];
  el('tape-count').textContent=archive.length+' '+groupName+' games in the archive. '
    +qualifying.length+' reached '+Math.round(state.threshold*100)+'% inside the selected window. '
    +'Dallas lost '+games.length+' of those games'+(ties?' and tied '+ties:'')+'.';
  el('games').replaceChildren();
  for(const g of games.slice(0,state.gameLimit)) {
    const chance=(100*g.peaks[index]).toFixed(1)+'%', record=make('details'), summary=make('summary');
    const date=new Date(g.date+'T12:00:00Z').toLocaleDateString('en-US',{year:'numeric',month:'short',day:'numeric',timeZone:'UTC'});
    summary.append(make('span',date,'game-date'),make('span','DAL '+(g.home?'vs. ':'at ')+g.opp+' · '+g.teamScore+'–'+g.oppScore,'match'),make('span',chance,'peak'));
    const body=make('div',undefined,'case-body');
    body.append(make('p',(stageNames[g.stage]||'Regular season, week '+g.week)+'. Dallas reached '+chance+' in the selected window. Its highest chance across the entire fourth quarter and overtime was '+(100*g.peak).toFixed(1)+'%, at '+g.clock+' in '+(g.quarter===4?'the fourth quarter':'overtime')+'.'));
    if(g.description)body.append(make('p','Play at the full-window peak: '+g.description));
    if(g.trace?.length) {
      body.append(drawTrace(g.trace),make('small','Fourth quarter onward · sampled plays in order · dashed line at 50%'));
    }
    if(g.pfr) {
      const p=make('p'),a=make('a','Open game box score');a.href='https://www.pro-football-reference.com/boxscores/'+encodeURIComponent(g.pfr)+'.htm';p.append(a);body.append(p);
    }
    record.append(summary,body);el('games').append(record);
  }
  if(!games.length)el('games').append(make('p','Dallas recorded no qualifying loss under these settings. Try a longer clock window or a lower probability.'));
  el('more').hidden=games.length<=state.gameLimit;
}
function render() {
  for(const field of ['minutes','threshold'])for(const b of el(field).children)b.setAttribute('aria-pressed',String(Number(b.dataset.value)===state[field]));
  const rows=data.scenarios.filter(r=>r.minutes===state.minutes&&r.threshold===state.threshold);
  const ranking=rows.map(r=>({...r,rate:r.chances?r.losses/r.chances:0})).sort((a,b)=>b.rate-a.rate||b.chances-a.chances||a.team.localeCompare(b.team));
  const r=ranking.find(x=>x.team===state.team), team=data.teams.find(t=>t.id===state.team);
  const wins=r.chances-r.losses-r.ties;
  el('loss-count').textContent=r.losses;el('chance-count').textContent=r.chances;el('loss-meter').style.width=100*r.rate+'%';
  el('result').textContent=team.name+' finished with '+wins+' wins, '+r.losses+' losses and '+r.ties+' '+(r.ties===1?'tie':'ties')+'. The loss rate was '+formatRate(r.losses,r.chances)+'.';
  el('interval').textContent=interval(r.losses,r.chances);
  const losses=rows.reduce((n,x)=>n+x.losses,0),chances=rows.reduce((n,x)=>n+x.chances,0);
  const rank=1+ranking.filter(x=>x.rate>r.rate).length, equal=ranking.filter(x=>x.rate===r.rate).length>1;
  const story=el('rank-story');story.replaceChildren(make('b',(equal?'Tied at #':'#')+rank+' of 32'),make('p',team.name+' lost '+formatRate(r.losses,r.chances)+' of these games. Across the league, the rate was '+formatRate(losses,chances)+' ('+losses+' of '+chances.toLocaleString('en-US')+' team appearances).'));
  chart(ranking);cases();
}
async function start() {
  const response=await fetch('./data.json?v=dallas-games');if(!response.ok)throw new Error('Dataset unavailable');
  data=await response.json();
  const select=el('team');select.replaceChildren();
  for(const t of [...data.teams].sort((a,b)=>a.name.localeCompare(b.name))){const o=make('option',t.name);o.value=t.id;select.append(o)}
  select.value=state.team;select.disabled=false;select.onchange=()=>choose(select.value);
  actions('minutes','minutes',data.meta.minutes,x=>x+':00');
  actions('threshold','threshold',data.meta.thresholds,x=>Math.round(100*x)+'%');
  const gameGroup=el('dallas-group');
  gameGroup.disabled=false;
  gameGroup.onchange=()=>{state.gameLimit=4;cases()};
  el('expand').onclick=()=>{state.expanded=!state.expanded;render()};
  el('more').onclick=()=>{state.gameLimit+=8;cases()};
  render();
}
start().catch(()=>{el('result').textContent='The historical dataset could not be loaded. Refresh to retry, or use the download in Source notes.'});
