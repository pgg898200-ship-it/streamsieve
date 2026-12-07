import { EdgeChime } from '../../index.js';
import { buildGeographicZones } from './zones.mjs';

// RFC 7946 §5.2. Keep each zone's ID even when the underlying index has two pieces.
const zones = buildGeographicZones([[177, -20, -178, -16], [-178, -20, 177, -16]]);
const names = ['Fiji', 'complement'];
const raw = new EdgeChime([[177, -20, 180, -16], [-180, -20, -178, -16], [-178, -20, 177, -16]]);
const route = [[176, -18], [177, -18], [179, -18], [-179, -18], [-178, -18],
  [180, -18], [-180, -18], [179, -18], [179, -16], [179, -20]];
let rawCount = 0, logicalCount = 0, differingMoves = 0;
zones.at(...route[0], id => console.log('start:', names[id]));
for (let i = 1; i < route.length; i++) {
  const [x0, y0] = route[i - 1], [x1, y1] = route[i];
  const events = [];
  const logical = zones.move(x0, y0, x1, y1, (id, enter) => events.push((enter ? '+' : '-') + names[id]));
  const count = raw.move(x0 === 180 ? -180 : x0, y0, x1 === 180 ? -180 : x1, y1, () => {});
  console.log(route[i - 1], 'to', route[i], events.sort().join(' ') || '(no change)');
  logicalCount += logical;
  rawCount += count;
  if (logical !== count) differingMoves++;
}
console.log({ moves: route.length - 1, rawCallbacks: rawCount, logicalCallbacks: logicalCount, differingMoves });
