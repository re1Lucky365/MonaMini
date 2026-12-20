// Exercise the extension's selector with synthetic result rows and no Spotify login.
// Run with node test_player_match.cjs from this directory.
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');

const source = readFileSync(__dirname + '/player/focus.js', 'utf8');
const start = source.indexOf('  const clean');
const end = source.indexOf('  const newNode', start);
assert.ok(start >= 0 && end > start);
const context = {
  location: {}, performance,
  current: null,
  document: {querySelector() { return context.current; }},
};
vm.runInNewContext(source.slice(start, end) + `
  globalThis.match = (query, rows, page = query) => {
    list = rows;
    path = location.pathname = '/search/' + encodeURIComponent(page) + '/tracks';
    return playable(query)?.id;
  };
`, context);

function row(id, name, ...artists) {
  return {
    kind: '▶', track: id, artists, name, detail: artists.join(', '),
    node: {isConnected: true, id, getAttribute() { return 'Play ' + name; }},
  };
}

const {match} = context;
const origin='https://open.spotify.com';
context.location.origin=origin;
let visits=0, plays=0, toggles=0;
const credit={isConnected:true, origin, pathname:'/artist/a123', innerText:'Amber Vale',
  id:'artist', click(){visits++;}};
const rows=[
  row('unrelated','Amber Vale','Imitator'),
  {...row('solo','One','Amber Vale'), artistLinks:[credit]},
  {...row('duet','Two','Guest','Amber Vale'), artistLinks:[credit]},
];
assert.equal(match('Amber Vale',rows),'artist');
assert.equal(match('Two by Amber Vale',rows),'duet');
assert.equal(match('Amber Vale',rows,'old query'),undefined);
assert.equal(match('One by Other',rows),undefined);
rows[2].node.disabled=true;
assert.equal(match('Two by Amber Vale',rows),undefined);
assert.equal(match('Golden Hour by JVKE',[row('song','golden hour','JVKE')]),'song');
assert.equal(match('Amber Vale',rows),'artist');
context.startSelection('Amber Vale',false);
assert.equal(visits,0);
context.startSelection('Amber Vale',true);
assert.equal(visits,1);
let mode='Enable shuffle', name='Play Amber Vale';
const toggle={isConnected:true,getAttribute(k){return k==='aria-label'?mode:null;},click(){toggles++;}};
const play={isConnected:true,getAttribute(k){return k==='aria-label'?name:null;},click(){plays++;}};
const main={querySelector(s){return s==='h1'?{innerText:'Amber Vale'}:play;}};
context.document.querySelector=s=>s.startsWith('main') ? main : toggle;
context.location.pathname='/artist/other';
assert.equal(context.artistStep().state,undefined);
context.continueArtist();
assert.equal(plays+toggles,0);
context.location.pathname=credit.pathname;
assert.equal(context.artistStep().state,'off');
context.continueArtist();
context.continueArtist();
assert.equal(toggles,1);
mode='Disable shuffle';
assert.equal(context.artistStep().state,'start');
context.continueArtist();
context.continueArtist();
assert.equal(plays,1);
name='Pause Amber Vale';
assert.equal(context.artistStep().state,'shuffled');
context.continueArtist();
assert.equal(toggles,1);
assert.equal(context.shuffleMode({...toggle,getAttribute:()=> 'Enable Smart Shuffle'}),'on');
assert.equal(context.shuffleMode({...toggle,getAttribute:()=> 'Disable Smart Shuffle'}),'smart');
assert.equal(context.shuffleMode(null),'unknown');
// A new context can disable shuffle. Re-enable once without replaying.
mode='Enable shuffle';
context.continueArtist();
context.continueArtist();
assert.equal(toggles,2);
assert.equal(plays,1);
mode='Disable shuffle';
assert.equal(context.artistStep().state,'shuffled');
console.log('PASS  Artist context, normal shuffle, stale pages, explicit titles and single clicks');
