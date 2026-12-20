// Large-print keyboard focus view. No accounts, cookies, network calls or storage.
// Enter selects manually. Desk controls verified song or artist requests.
(() => {
  'use strict';
  const host = document.createElement('div');
  host.style.cssText = 'position:fixed;inset:0;z-index:2147483646;pointer-events:none;display:block';
  const root = host.attachShadow({mode:'closed'});
  root.innerHTML = `<style>
    * { box-sizing:border-box; }
    section {position:absolute;inset:0;background:#fff7e9;color:#4a304a;padding:3vh 4vw 0;
        font: bold 5.3vh/1.12 "DejaVu Sans",sans-serif;display:flex;flex-direction:column}
    header,article,footer {display:flex;align-items:center}
    header {height:12vh;gap:2.5vw;padding-bottom:2vh}
    #badge {border-radius:50%;background:#267153;color:#fff7e9;font-size:6vh;
      width:8vh;height:8vh;display:grid;place-content:center;flex-shrink:0}
    #heading, strong, em {white-space:nowrap;overflow:hidden;text-overflow:ellipsis;display:block}
    #heading {flex:1;font-size:5.7vh}
    small {font-size:4.2vh;color:#795a70}
    article {border-radius:4vh;height:21vh;gap:2.5vw;padding:0 2.3vw;margin-top:2vh;background:#f5e9dd}
    b {flex:none;font-size:4vh;text-align:center;width:10vh;height:10vh;line-height:10vh;
      border-radius:2vh;background:#fff9ef;color:#744861}
    aside {min-width:0;flex:1}
    em {font-size:4.15vh;font-style:normal;font-weight:400;margin-top:1vh;color:#6a4963}
    .on {background:#ffc6cd; box-shadow:inset 0 0 0 .52vh #522e4d}
    .on b {background:#4a304a;color:#fff7e9}
    footer {position:absolute;bottom:0;left:0;right:0;background:#4a304a;color:#fff7e9;
       height:11.5vh;justify-content:space-between;font-size:4.1vh;padding:0 4vw}
    #tag,#page,#ready {position:absolute;top:0;left:0;width:6px;height:6px;background:rgb(244,127,189)}
    #page {left:8px} #ready {left:16px}
    #none {font-size:5vh;text-align:center;margin-top:20vh;line-height:1.6}
  </style><section><i id="tag"></i><i id="page"></i><i id="ready"></i><header><span id="badge">♫</span><div id="heading"></div>
    <small></small></header><div id="items"></div>
    <footer><span>↑ ↓ Choose</span><span>↵ Open</span><span>Mic · Search</span></footer></section>`;
  document.documentElement.append(host);
  const $ = s => root.querySelector(s);
  // Let the keypad distinguish a freshly loaded page from the previous list.
  $('#page').style.background = 'rgb('+crypto.getRandomValues(new Uint8Array(3)).join(',')+')';
  const clean = s => String(s || '').replace(/\s+/g,' ').trim().slice(0,155);
  const label = el => clean(el?.getAttribute('aria-label') || el?.innerText || el?.title);
  const tracks = () => /^\/search\/.+\/tracks/.test(location.pathname);
  let index = 0, list = [], path = '', last = '', library = false, raw = false, keys = null;
  let playKey = null, mix = null;
  const normal = s => s.normalize('NFKD').toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');
  function playable(query) {
    if(!tracks() || library || raw || !query || location.pathname!==path) return;
    if(decodeURIComponent(path.split('/')[2])!==query) return;
    const parts=query.split(/\s+by\s+/i);
    const artist=parts.length>1 ? normal(parts.pop()) : '';
    const title=normal(parts.join(' by '));
    if(!title) return;
    const eligible=list.filter(({node,kind})=>kind==='▶' && node.isConnected &&
      !node.disabled && node.getAttribute('aria-disabled')!=='true' && !/^pause\b/i.test(label(node)));
    const credited = (row, who) => row.artists.some(a=>normal(a)===who) || normal(row.detail)===who;
    if(artist) return eligible.find(row=>normal(row.name).includes(title) && credited(row,artist))?.node;
    // Navigate via the exact credit. Spotify then owns the artist queue,
    // including tracks beyond the small set of mounted search results.
    for (const row of list) {
      const link = row.artistLinks?.find(a=>a.isConnected && artistPath(a) &&
        normal(clean(a.innerText) || label(a))===title);
      if (link) return link;
    }
    if (eligible.some(row=>credited(row,title))) return; // still loading links
    return eligible.find(row=>normal(row.name)===title)?.node ||
      eligible.find(row=>normal(row.name).includes(title) || normal(row.name+row.detail)===title)?.node;
  }
  function artistPath(link) {
    return link?.origin===location.origin &&
      /^\/(?:intl-[^/]+\/)?artist\/[a-zA-Z0-9]+\/?$/.test(link?.pathname || '') &&
      link.pathname.replace(/\/$/,'');
  }
  function shuffleMode(button) {
    if (!button || button.disabled || button.getAttribute('aria-disabled')==='true') return 'unknown';
    const name = label(button).toLowerCase();
    if (/disable smart shuffle|turn off smart shuffle/.test(name)) return 'smart';
    if (/disable shuffle|turn off shuffle|enable smart shuffle/.test(name)) return 'on';
    if (/enable shuffle|turn on shuffle/.test(name)) return 'off';
    for (const key of ['aria-checked','aria-pressed','data-active']) {
      const value=button.getAttribute(key);
      if (value==='true' || value==='false') return value==='true' ? 'on' : 'off';
    }
    return 'unknown';
  }
  // Rendering is read-only. Desk must still own the request before each action.
  function artistStep() {
    if (!mix || library || raw || location.pathname.replace(/\/$/,'')!==mix.path) return {};
    const main=document.querySelector('main,[role="main"]');
    if (!main) return {};
    const button=main.querySelector(
        '[data-testid="action-bar-row"] button[data-testid="play-button"],'+
        '[data-testid="action-bar-row"] button[aria-label^="Play "],'+
        '[data-testid="action-bar-row"] button[aria-label^="Pause "]')
      || Array.from(main.querySelectorAll('button[data-testid="play-button"]')).find(
        b=>!b.closest('[data-testid="tracklist-row"],[role="row"]') &&
           normal(label(b).replace(/^(?:play|pause)\s+/i,''))===mix.who);
    if (!button || button.disabled || button.getAttribute('aria-disabled')==='true') return {};
    const name=label(button);
    const heading=main.querySelector('h1,[data-testid="entityTitle"]');
    const titles=[heading?.innerText,heading?.textContent,(document.title || '').split('|')[0],
      name.replace(/^(?:play|pause)(?: the)?(?: artist)?[\s:]+/i,'')];
    // The link and URL already identify the exact credited artist.
    // Spotify adds status and playback qualifiers to some title labels.
    if (!titles.some(t=>t && normal(t).includes(mix.who))) return {};
    const toggle=document.querySelector('button[data-testid="control-button-shuffle"],button[data-testid="shuffle-button"]')
      || document.querySelector('button[aria-label*="shuffle" i]');
    const mode=shuffleMode(toggle);
    const playing=/^pause\b/i.test(name);
    if (mode==='on' && playing) return {state:'shuffled'};
    if (mode==='smart' || mode==='off') {
      // An idle player may ignore shuffle until it has a playback context.
      // Allow at most one enable click before Play and one after it starts.
      if (mix.started && !playing) return {};
      if (!mix.toggled.has(mode)) return {state:mode, node:toggle};
      if (mix.started || performance.now()-mix.lastToggle<1400) return {};
    }
    if (!playing && !mix.started && /^play\b/i.test(name)) return {state:'start', node:button};
    return {};
  }
  function continueArtist() {
    const {state,node}=artistStep();
    if (!node?.isConnected) return;
    if (state==='start') {
      mix.started=true;
      mix.toggled.clear();
    } else {
      mix.lastToggle=performance.now();
      mix.toggled.add(state);
    }
    node.click();
  }
  function startSelection(query, artist) {
    const target=playable(query);
    if (!target) return;
    const route=artistPath(target);
    if (Boolean(route)!==artist) return; // A late result must not switch intent.
    mix=route ? {path:route, who:normal(query), started:false, toggled:new Set()} : null;
    target.click();
  }
  const signals={track:'#267153',artist:'#245292',start:'#724a90',off:'#ab5423',
    smart:'#a12c67',shuffled:'#179887'};
  const newNode = (tag,text) => {
    const n=document.createElement(tag); n.textContent=text; return n;
  };
  function visibleControls() {
    const main = document.querySelector('main,[role="main"]') || document;
    const rows = [], seen=new Set();
    function add(node,name,detail,kind,artists=[],artistLinks=[]){
      if(!node || !name || node.disabled || !node.isConnected || node.closest('[aria-hidden=true]')) return;
      const id = (node.href || name) + '-' + detail;
      if (seen.has(id)) return;
      seen.add(id);
      rows.push({node,name,detail,kind,artists,artistLinks});
    }
    // Only locally mounted, user-visible navigation and music controls.
    if(!library){
      const play = main.querySelector('[data-testid="action-bar-row"] button[data-testid="play-button"],button[data-testid="play-button"][aria-label^="Play "]');
      if (!tracks() && play && !play.closest('[data-testid="tracklist-row"]')) {
        add(play,label(play),'Play this selection','▶');
      }
      for(const row of main.querySelectorAll('[data-testid="tracklist-row"],[role="row"][aria-rowindex]')){
        const song = row.querySelector('a[href*="/track/"]');
        const name = clean(song?.innerText || row.querySelector('[data-testid="internal-track-link"],[dir="auto"]')?.innerText);
        const artistLinks=Array.from(row.querySelectorAll('a[href*="/artist/"]'));
        const artists = artistLinks.map(link=>clean(link.innerText) || label(link)).filter(Boolean);
        const btn = row.querySelector('button[data-testid="play-button"],button[aria-label^="Play "],button[aria-label^="Pause "]');
        if(name) add(btn||song,name,artists.join(', ')||label(btn)||'Track',
          btn?'▶':'♫',artists,artistLinks);
      }
    }
    if(library || !rows.length) {
      const area=library ? (document.querySelector('[data-testid="left-sidebar"],nav[aria-label*="Library"],#Desktop_LeftSidebar_Id')||document) : main;
      for(const link of area.querySelectorAll('a[href]')){
        const url=new URL(link.href,location.href);
        if(url.origin!==location.origin)continue;
        const type=url.pathname.match(/^\/(?:intl-[^/]+\/)?(playlist|album|track|artist|collection|show)\//)?.[1];
        if(!type)continue;
        const name=label(link)||clean(link.closest('[data-testid="card-container"],[role="listitem"]')?.innerText);
        add(link,name,type[0].toUpperCase()+type.slice(1),'♫');
      }
      if(library)for(const el of area.querySelectorAll('[data-testid="listrow-title"]')){
        add(el.closest('[role="listitem"]')?.querySelector('a[href]')||el,label(el),'Library','♫');
      }
    }
    return rows;
  }
  function render(){
    if (raw) return;
    if (location.pathname!==path) {path=location.pathname;index=0;library=false;last='';}
    list=visibleControls();
    const ready = tracks() && playable(decodeURIComponent(path.split('/')[2]));
    const state=mix ? artistStep().state : ready && (artistPath(ready) ? 'artist' : 'track');
    $('#ready').style.background = signals[state] || '#fff7e9';
    index=Math.min(index,Math.max(0,list.length-1));
    const start=Math.max(0,Math.min(index-1,list.length-3));
    const shown=list.slice(start,start+3);
    const title=keys!==null?'Finding music…':library?'Your library':tracks()?'Songs  ·  '+decodeURIComponent(path.split('/')[2]):'Spotify  ·  Browse';
    const signature=JSON.stringify([index,title,list.length,shown.map(o=>[o.name,o.detail,o.kind])]);
    if(signature===last)return;
    last=signature;
    $('#heading').textContent=title;
    $('small').textContent=list.length?(index+1)+' / '+list.length:'';
    const items=$('#items');
    items.replaceChildren();
    if(!shown.length){
      const none=newNode('div',tracks()?'No songs in view':'Waiting for music…');none.id='none';
      none.append(newNode('em','Mic to search  ·  Undo for website'));
      items.append(none);
    }
    shown.forEach(({name,detail,kind},j)=>{
      const row=newNode('article',''), info=newNode('aside','');
      if(start+j===index)row.className='on';
      info.append(newNode('strong',name),newNode('em',detail));
      row.append(newNode('b',kind),info);items.append(row);
    });
    $('footer span:nth-child(2)').textContent=list[index]?.kind==='▶'?'↵ Play':'↵ Open';
  }
  function setRaw(value) {raw=value;host.style.display=raw?'none':'block';last='';if (!raw) render();}
  window.addEventListener('keydown', e=>{
    if(!e.isTrusted || e.ctrlKey || e.altKey || e.metaKey) return;
    if (e.key==='F8' && mix) {
      e.preventDefault(); e.stopImmediatePropagation();
      if (!e.repeat) continueArtist();
      return;
    }
    if (['F2','F4','F9','F7','Escape','ArrowLeft','ArrowRight'].includes(e.key)) mix=null;
    if (e.key==='F7') {e.preventDefault();e.stopImmediatePropagation();setRaw(!raw);return;}
    if (['F2','F4','F9'].includes(e.key)){keys='';playKey=e.key;setRaw(false);}
    if (raw)return;
    if (keys===null && !['ArrowDown','ArrowUp','ArrowLeft','ArrowRight','Enter','Escape'].includes(e.key))return;
    e.preventDefault(); e.stopImmediatePropagation();
    if (e.repeat) return;
    if (keys!==null){
      if(e.key==='Enter'){
        const data=keys;keys=null;
        if (!/^(?:[a-f0-9]{2}){1,440}$/i.test(data))return;
        const q=new TextDecoder().decode(Uint8Array.from(data.match(/../g),x=>parseInt(x,16))).trim();
        if(playKey!=='F2') {
          render();
          startSelection(q,playKey==='F9');
        } else if(q) location.assign('/search/'+encodeURIComponent(q)+'/tracks');
      }else if(e.key==='Escape')keys=null;
      else if(/^[a-f0-9]$/i.test(e.key) && keys.length<880)keys+=e.key;
      return;
    }
    if(e.key==='ArrowLeft'){if(library)library=false;else if(path!=='/')history.back();index=0;}
    if(e.key==='ArrowRight'){library=!library;index=0;}
    if(e.key==='ArrowDown' || e.key==='ArrowUp'){
      const dy=e.key==='ArrowDown'?1:-1;
      if(index+dy>=0 && index+dy<list.length)index+=dy;
      else if(list.length)index=dy===1?0:list.length-1;
    }
    if(e.key==='Enter'){
      const current=list[index]?.node;
      if(current?.isConnected)current.click();
    }
    render();
  },true);
  render(); setInterval(render,460);
})();
