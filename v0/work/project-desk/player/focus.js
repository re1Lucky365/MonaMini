// Large-print keyboard focus view. No accounts, cookies, network calls or storage.
// Enter selects manually. Desk can also send one explicit play shortcut.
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
  let playKey = false;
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
    // Prefer a credited performer over an unrelated song named after them.
    // For an artist request, avoid the paused track when another song is available.
    const byArtist = eligible.filter(row=>credited(row,title));
    if (byArtist.length) {
      const current = document.querySelector('[data-testid="now-playing-widget"] a[href*="/track/"]');
      const other = current && byArtist.find(row=>row.track && row.track!==current.pathname);
      return (other || byArtist[0]).node;
    }
    return eligible.find(row=>normal(row.name)===title)?.node ||
      eligible.find(row=>normal(row.name).includes(title) || normal(row.name+row.detail)===title)?.node;
  }
  const newNode = (tag,text) => {
    const n=document.createElement(tag); n.textContent=text; return n;
  };
  function visibleControls() {
    const main = document.querySelector('main,[role="main"]') || document;
    const rows = [], seen=new Set();
    function add(node,name,detail,kind,artists=[],track=''){
      if(!node || !name || node.disabled || !node.isConnected || node.closest('[aria-hidden=true]')) return;
      const id = (node.href || name) + '-' + detail;
      if (seen.has(id)) return;
      seen.add(id);
      rows.push({node,name,detail,kind,artists,track});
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
        const artists = Array.from(row.querySelectorAll('a[href*="/artist/"]'))
          .map(link=>clean(link.innerText) || label(link)).filter(Boolean);
        const btn = row.querySelector('button[data-testid="play-button"],button[aria-label^="Play "],button[aria-label^="Pause "]');
        if(name) add(btn||song,name,artists.join(', ')||label(btn)||'Track',
          btn?'▶':'♫',artists,song?.pathname);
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
    $('#ready').style.background = ready ? '#267153' : '#fff7e9';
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
    if (e.key==='F7') {e.preventDefault();e.stopImmediatePropagation();setRaw(!raw);return;}
    if (e.key==='F2' || e.key==='F4'){keys='';playKey=e.key==='F4';setRaw(false);}
    if (raw)return;
    if (keys===null && !['ArrowDown','ArrowUp','ArrowLeft','ArrowRight','Enter','Escape'].includes(e.key))return;
    e.preventDefault(); e.stopImmediatePropagation();
    if (e.repeat) return;
    if (keys!==null){
      if(e.key==='Enter'){
        const data=keys;keys=null;
        if (!/^(?:[a-f0-9]{2}){1,440}$/i.test(data))return;
        const q=new TextDecoder().decode(Uint8Array.from(data.match(/../g),x=>parseInt(x,16))).trim();
        if(playKey) {
          render();
          playable(q)?.click();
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
