import { EdgeChime } from '../../index.js';

function inRange(value, limit) {
  return Number.isFinite(value) && value >= -limit && value <= limit;
}

function longitudeAt(lon, lat) {
  if (!inRange(lon, 180) || !inRange(lat, 90)) throw RangeError('Expected longitude and latitude in degrees');
  return lon === 180 ? -180 : lon;
}

/** Index [west, south, east, north] boxes. Callbacks receive original array indices. */
export function buildGeographicZones(boxes) {
  const pieces = [], owners = [];
  for (const [id, bbox] of boxes.entries()) {
    if (!Array.isArray(bbox) || bbox.length !== 4) throw Error('Expected a 2D bbox');
    const [west, south, east, north] = bbox;
    if (!inRange(west, 180) || !inRange(east, 180) || !inRange(south, 90) || !inRange(north, 90)) {
      throw RangeError('Bbox coordinates outside longitude/latitude range');
    }
    if (south >= north || west === east || (west === 180 && east === -180)) {
      throw RangeError('Bbox must have positive area');
    }
    const spans = west < east ? [[west, east]] : [[west, 180], [-180, east]];
    for (const [left, right] of spans) {
      if (left === right) continue;
      pieces.push([left, south, right, north]);
      owners.push(id);
    }
  }
  const index = new EdgeChime(pieces);
  return {
    at(lon, lat, emit) {
      return index.at(longitudeAt(lon, lat), lat, piece => emit(owners[piece]));
    },
    move(lon0, lat0, lon1, lat1, emit) {
      const x0 = longitudeAt(lon0, lat0), x1 = longitudeAt(lon1, lat1);
      const changes = new Map();
      index.move(x0, lat0, x1, lat1, (piece, entered) => {
        const id = owners[piece];
        // Pieces of one zone are disjoint. A second event switches pieces inside it.
        if (changes.has(id)) changes.delete(id);
        else changes.set(id, entered);
      });
      for (const [id, entered] of changes) emit(id, entered);
      return changes.size;
    },
  };
}
