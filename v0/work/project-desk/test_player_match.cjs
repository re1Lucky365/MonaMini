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
  location: {},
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
const rows = [
  row('unrelated', 'Amber Vale', 'Imitator'),
  row('solo', 'One', 'Amber Vale'),
  row('duet', 'Two', 'Guest', 'Amber Vale'),
];
assert.equal(match('Amber Vale', rows), 'solo');
context.current = {pathname: 'solo'};
assert.equal(match('Amber Vale', rows), 'duet');
assert.equal(match('Two by Amber Vale', rows), 'duet');
assert.equal(match('Amber Vale', rows, 'old query'), undefined);
assert.equal(match('One by Other', rows), undefined);
rows[2].node.disabled = true;
assert.equal(match('Two by Amber Vale', rows), undefined);
assert.equal(match('Golden Hour by JVKE', [row('song', 'golden hour', 'JVKE')]), 'song');
console.log('PASS  Artist ranking, collaborations, stale tracks and explicit titles');
