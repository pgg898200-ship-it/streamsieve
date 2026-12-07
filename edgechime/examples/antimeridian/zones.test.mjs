import assert from 'node:assert/strict';
import test from 'node:test';
import { buildGeographicZones } from './zones.mjs';

const boxes = [
  [177, -20, -178, -16], [-178, -20, 177, -16], [179, -21, -179, -17],
  [-180, -90, 180, 90], [180, -20, -179, -16], [179, -20, -180, -16],
  [177, -20, -178, -16], [176.84, -21.02, -178.16, -12.46],
];
function contains([west, south, east, north], [lon, lat]) {
  if (lon === 180) lon = -180;
  const longitudeMatches = west < east ? west <= lon && lon < east : west <= lon || lon < east;
  return longitudeMatches && south <= lat && lat < north;
}
test('point and move agree with direct bbox membership at both endpoints', () => {
  const index = buildGeographicZones(boxes);
  const longitudes = [-180, -179.999999, -179, -178.16, -178.000001, -178, 0, 176.84, 176.999999, 177, 179, 179.999999, 180];
  const positions = longitudes.flatMap(x => [-90, -21.02, -20.000001, -20, -18, -16.000001, -16, -12.46, 90].map(y => [x, y]));
  for (const from of positions) {
    const before = boxes.map(box => contains(box, from));
    const got = [];
    assert.equal(index.at(...from, id => got.push(id)), before.filter(Boolean).length);
    assert.deepEqual(got.sort((a, b) => a - b), boxes.map((_, i) => i).filter(i => before[i]));
    for (const to of positions) {
      const expected = [];
      boxes.forEach((box, id) => {
        const after = contains(box, to);
        if (after !== before[id]) expected.push([id, after]);
      });
      const changes = [];
      assert.equal(index.move(...from, ...to, (id, entered) => changes.push([id, entered])), expected.length);
      assert.deepEqual(changes.sort((a, b) => a[0] - b[0]), expected);
    }
  }
});
test('rejects unsupported bboxes and positions', () => {
  for (const invalid of [[0, 0, 0, 1], [180, 0, -180, 1], [0, 1, 1, 0], [0, 0, 1, 0],
    [181, 0, 1, 1], [0, -91, 1, 1], [0, 0, -181, 1], [0, 0, 1, 91],
    [0, 0, NaN, 1], [0, 0, 0, 1, 1, 1], { west: 0 }]) {
    assert.throws(() => buildGeographicZones([invalid]));
  }
  const index = buildGeographicZones([]);
  for (const point of [[Infinity, 0], [0, 91], [NaN, 0], [181, 0]]) {
    assert.throws(() => index.at(...point, () => {}));
    assert.throws(() => index.move(0, 0, ...point, () => {}));
    assert.throws(() => index.move(...point, 0, 0, () => {}));
  }
});
