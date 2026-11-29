import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const target = 'src/content/blocks/reading-framework.json';
const original = fs.readFileSync(target);
const decksDir = 'src/content/decks';
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'future-shared-update-'));
const patch = path.join(scratch, 'patch.json');
const marker = 'QA shared content propagation check';
const rendered = id => fs.readFileSync(`dist/presentations/${id}/index.html`, 'utf8');
const manifests = () => fs.readdirSync(decksDir).filter(f => f.endsWith('.json'))
  .map(f => JSON.parse(fs.readFileSync(path.join(decksDir, f))));
const build = () => execFileSync('npm', ['run', 'build'], {stdio: 'inherit'});
let temporarySnapshot;
let report;

try {
  let snapshots = manifests().filter(d => d.mode === 'snapshot');
  if (!snapshots.length) {
    temporarySnapshot = execFileSync(process.execPath, ['scripts/snapshot-deck.mjs', 'ai-01'],
      {encoding: 'utf8'}).trim();
    snapshots = [JSON.parse(fs.readFileSync(temporarySnapshot))];
  }
  fs.writeFileSync(patch, JSON.stringify({title: marker}));
  const update = JSON.parse(execFileSync(process.execPath, ['scripts/update-record.mjs',
    '--collection', 'blocks', '--id', 'reading-framework', '--patch', patch, '--apply'],
    {encoding: 'utf8'}));
  build();
  // Custom slide decks render their authored slides instead of the shared block slides.
  const visible = manifests().filter(d => update.affectedDecks.includes(d.id) && !d.slides?.length);
  assert(visible.length > 0, 'No evergreen deck renders the test block');
  for (const deck of visible) assert(rendered(deck.id).includes(marker), deck.id);
  for (const deck of snapshots) assert(!rendered(deck.id).includes(marker), deck.id);
  report = {sharedDecksUpdated: visible.length, snapshotPreserved: true, restored: true};
} finally {
  fs.writeFileSync(target, original);
  if (temporarySnapshot) fs.rmSync(temporarySnapshot);
  fs.rmSync(scratch, {recursive: true, force: true});
  build();
}
fs.writeFileSync('qa/shared-update-verification.json', JSON.stringify(report, null, 2));
console.log(JSON.stringify(report));
