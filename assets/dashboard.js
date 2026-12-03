'use strict';

const byId = id => document.getElementById(id);
const make = (tag, className, content) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (content !== undefined) node.textContent = content;
  return node;
};
const profile = song.codeProfile;
const track = byId('editor-track');
const minimap = byId('minimap');
const ctx = minimap.getContext('2d');
const isOutro = Boolean(song.dashboardOutro);
const lineHeight = isOutro ? 32 : 24;
const clamp = (x, min, max) => Math.max(min, Math.min(max, x));
const ease = x => {
  const t = clamp(x, 0, 1);
  return t * t * (3 - 2 * t);
};

function formatTime(time) {
  const secs = Math.floor(time);
  return String(Math.floor(secs / 60)).padStart(2,'0') + ':' + String(secs % 60).padStart(2,'0');
}

function syntax(text, container) {
  if (/^\s*(?:#|\/\/|--|;;|%|\(\*)/.test(text) && !/^\s*#include\b/.test(text)) {
    container.append(make('span','comment',text));
    return;
  }
  const parts = text.split(/("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b\d[\d_]*\b|\b(?:def|class|struct|record|const|let|var|val|match|func|fn|import|from|using|return|if|else|for|while|end|print|yield|select|where|as|in|function|public|private|static|type|package|do|then|case|true|false|int|bool|long)\b)/ig);
  for (const [i,part] of parts.entries()) {
    const style = i % 2 ? /^["']/.test(part) ? 'literal' : /^\d/.test(part) ? 'numeric' : 'syntax' : '';
    container.append(make('span',style,part));
  }
}

function codeLine(number, example) {
  const row=make('div','code-row'+(example?' example':''));
  const viewport=make('div','line-text');
  const content=make('span','content');
  viewport.append(content);
  row.append(make('span','number',number),viewport);
  track.append(row);
  return {row,viewport,content};
}

function cueMarks(cue, previousEnd, nextStart) {
  const first=cue.words[0];
  const open=Math.max(previousEnd,cue.at-.25);
  const prefixEnd=Math.min(cue.at+Math.min(.14,(first.end-first.start)*.38),Math.max(cue.at,open+.12));
  const finish=Math.max(cue.end,Math.min(song.duration, nextStart, cue.end+.12));
  return {open,prefixEnd,finish};
}

function visibleText(text,t,start,end) {
  if (t < start) return '';
  if (t >= end) return text;
  const chars=Array.from(text);
  const count=Math.min(chars.length,1+Math.floor(chars.length*(t-start)/(end-start)));
  return chars.slice(0,count).join('');
}

function cueLabel(number) { return 'Frasa '+String(number+1).padStart(2,'0'); }

document.title=song.title+' — '+profile.name;
byId('song-title').textContent=song.title;
if (isOutro) byId('song-artist').textContent=song.artist;
for (const id of ['tree-file','tab-file','crumb-file']) byId(id).textContent=song.file;
const extension=song.file.split('.').at(-1).toUpperCase();
for (const id of ['tree-icon','tab-icon']) byId(id).textContent=extension;
byId('status-language').textContent=profile.name;

const hybridTypeScript = isOutro && song.codeLanguage === 'typescript';
const exampleLines=hybridTypeScript
  ? ['type Cue = { start: number; end: number };',
     'const isActive = (cue: Cue, t: number) =>',
     '  cue.start <= t && t < cue.end;',
     '']
  : profile.example.split('\n');
for (const [i,line] of exampleLines.entries()) syntax(line,codeLine(i+1,true).content);
const cueStart=exampleLines.length+1;
codeLine(cueStart,false).content.textContent=hybridTypeScript ? 'function play() {' : '';
const lyricRows=song.cues.map((entry,i)=>{
  const line=codeLine(cueStart+i+1,false);
  const prefix=make('span','syntax');
  const lyric=make('span','literal');
  const suffix=make('span','syntax');
  const cursor=make('span','cursor');
  if (hybridTypeScript) line.content.style.paddingLeft='2ch';
  line.content.append(prefix,lyric,suffix,cursor);
  const times=cueMarks(entry,song.cues[i-1]?.end??0,song.cues[i+1]?.at??song.duration);
  const words=entry.words.map((word,index)=>({
    text:(index?' ':'')+(word.display ?? word.word),start:index?word.start:Math.max(word.start,times.prefixEnd),end:word.end
  }));
  return {...line,prefix,lyric,suffix,cursor,times,words,entry};
});
const closing=hybridTypeScript ? codeLine(cueStart+lyricRows.length+1,false).content : null;

function resultRow(className){
  const panel=make('div',className);
  const icon=make('b','cue-icon','○');
  const label=make('span');
  panel.append(icon,label);
  return {panel,icon,label};
}
const tree=Array.from({length:Math.min(song.cues.length,isOutro?7:24)},()=>{
  const row=resultRow('tree-result');
  document.querySelector('.tree-results').append(row.panel);
  return row;
});
const results=Array.from({length:Math.min(song.cues.length,4)},()=>{
  const row=resultRow('panel-result');
  document.querySelector('.result-list').append(row.panel);
  return row;
});
function showCueList(list,start,t,active){
  for(const [i,node] of list.entries()){
    const index=start+i;
    node.label.textContent=cueLabel(index);
    const done=t>=song.cues[index].end;
    node.icon.textContent=done?'✓':index===active?'◉':'○';
    node.panel.classList.toggle('done',done);
    node.panel.classList.toggle('current',index===active);
  }
}

const mapLines=[
  ...exampleLines,
  hybridTypeScript ? 'function play() {' : '',
  ...song.cues.map(cue=>profile.prefix+cue.words.map(w=>w.display ?? w.word).join(' ')+profile.suffix),
  ...(hybridTypeScript ? ['}'] : []),
];
function drawMinimap(scroll,row){
  const {width,height}=minimap;
  const line=Math.min(5,Math.floor(500/mapLines.length)||1);
  ctx.clearRect(0,0,width,height);
  for(const [i,text] of mapLines.entries()){
    const y=8+line*i;
    ctx.fillStyle=i===row?'#61e8d3':i%3?'#758dae85':'#cf9d71a0';
    ctx.fillRect(3,y,Math.min(width-6,text.trim().length*.74),i===row?3:2);
  }
  const factor=line/lineHeight;
  ctx.fillStyle='#709cc127';
  ctx.fillRect(1,Math.max(0,scroll*factor),width-2,Math.min(height,track.clientHeight*factor));
}

function scrollTarget(index){
  const row=cueStart+index;
  return clamp(row*lineHeight-track.clientHeight*.63,0,
    Math.max(0,(mapLines.length+2)*lineHeight-track.clientHeight));
}

function typedToken(token, ms) {
  const count = token.typeTimes.filter(at => at <= ms).length;
  return Array.from(token.text).slice(0, count).join('');
}

window.dashboardFrame = (seconds, macroLines) => {
  const t=clamp(seconds,0,song.duration);
  const ms=t*1000;
  if (closing) closing.textContent=t>=song.cues.at(-1).end ? '}' : '';
  const active=macroLines ? macroLines.findLastIndex(line=>line.startMs<=ms)
    : lyricRows.findLastIndex(line=>line.times.open<=t);
  for(const [i,line] of lyricRows.entries()){
    const live=i===active;
    line.row.classList.toggle('live',live);
    line.cursor.hidden=!live;
    if (macroLines) {
      const typed=macroLines[i].tokens.map(token=>typedToken(token,ms));
      line.prefix.textContent=typed.slice(0,2).join('');
      line.lyric.textContent=typed.slice(2,-1).join('');
      line.suffix.textContent=typed.at(-1);
    } else {
      line.prefix.textContent=visibleText(profile.prefix,t,line.times.open,line.times.prefixEnd);
      line.lyric.textContent=line.words.map(w=>visibleText(w.text,t,w.start,w.end)).join('');
      line.suffix.textContent=visibleText(profile.suffix,t,line.entry.end,line.times.finish);
    }
    const overflow=Math.max(0,line.content.getBoundingClientRect().width-line.viewport.getBoundingClientRect().width+5);
    line.content.style.transform=live?'translateX('+(-overflow)+'px)':'';
  }
  const current=Math.max(0,active);
  const shown=lyricRows[current];
  const start=macroLines ? macroLines[current].startMs/1000 : shown.times.open;
  const pan=active<1?0:ease((t-start)/.31);
  const from=scrollTarget(Math.max(0,active-1));
  const to=scrollTarget(current);
  const scroll=from+(to-from)*pan;
  track.style.transform='translateY('+(-scroll.toFixed(2))+'px)';
  const treeStart=isOutro ? current-tree.length+1 : current-7;
  showCueList(tree,clamp(treeStart,0,lyricRows.length-tree.length),t,active);
  showCueList(results,clamp(current-1,0,lyricRows.length-results.length),t,active);
  byId('event-time').textContent=formatTime(t);
  const completed=song.cues.filter(cue=>cue.end<=t).length;
  byId('event-count').textContent=completed+' / '+song.cues.length+' frasa selesai';
  if(isOutro) byId('cue-progress').style.width=100*completed/song.cues.length+'%';
  byId('event-text').textContent=shown.lyric.textContent;
  byId('status-time').textContent=formatTime(t)+' / '+formatTime(song.duration);
  byId('status-line').textContent='Ln '+(cueStart+current+1)+', Col '+(Array.from(shown.content.textContent).length+1);
  drawMinimap(scroll,active>=0?cueStart+active:-1);
};

const preview=byId('preview-audio');
if(preview && (window.parent!==window||new URLSearchParams(location.search).has('render')||!song.audio)){
 preview.hidden=true;
} else if (preview) {
 preview.src=song.audio;
 let request;
 const tick=()=>{
   window.dashboardFrame(preview.currentTime-song.offset);
   if(!preview.paused)request=requestAnimationFrame(tick);
 };
 preview.addEventListener('play',()=>{cancelAnimationFrame(request);tick();});
 preview.addEventListener('seeked',()=>window.dashboardFrame(preview.currentTime-song.offset));
}
function resize(){
 const d=byId('dashboard');
 const scale=Math.min(innerWidth/576,innerHeight/1024);
 d.style.transform='scale('+scale+')';
 d.style.left=(innerWidth-576*scale)/2+'px';
 d.style.top=(innerHeight-1024*scale)/2+'px';
}
resize();
window.addEventListener('resize',resize);
window.dashboardFrame(0);
