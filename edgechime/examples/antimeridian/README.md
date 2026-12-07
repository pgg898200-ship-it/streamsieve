# Track a GeoJSON bbox across the antimeridian

A geocoder can return a Fiji bounding box whose west longitude is positive and whose east longitude is negative. Pass its four coordinates directly to `buildGeographicZones`. The adapter sits between position updates and the consumer of enter/leave notifications. Each callback carries the original box's array index, even across the date line.

From the `edgechime` directory, run the example and its tests with Node.js 18 or later.

```sh
node examples/antimeridian/demo.mjs
node --test examples/antimeridian/zones.test.mjs
```

```js
import { buildGeographicZones } from './examples/antimeridian/zones.mjs';

const zones = buildGeographicZones([[176.84, -21.02, -178.16, -12.46]]);
zones.at(179, -18, id => console.log('initial', id)); // initial 0
zones.move(179, -18, -179, -18, console.log);       // still inside, no event
zones.move(-179, -18, -177, -18, console.log);      // 0 false
```

These four coordinates are the Fiji geocoding result documented by the TomTom Maps SDK. The demo pairs the 5° Fiji box from RFC 7946 with its 355° complement. Sorting their longitude endpoints would select the wrong region. [TomTom bounding boxes](https://docs.tomtom.com/maps-sdk-js/guides/core/utilities/bounding-boxes) · [RFC 7946 §5.2](https://datatracker.ietf.org/doc/html/rfc7946#section-5.2)

### Track a Leaflet marker in a wrapped world

Leaflet can place a marker east of 180° as you drag into another copy of the world. A longitude of 181° represents −179°. Wrap each position with Leaflet before passing longitude and latitude to EdgeChime. Keep the previous sample yourself. During a drag, Leaflet 1.9.4 reports the drag's starting point as `oldLatLng` for every move. [Reported world-copy coordinates](https://stackoverflow.com/questions/59020086/get-true-coordinates-from-scrolled-leaflet-map) · [Leaflet drag implementation](https://github.com/Leaflet/Leaflet/blob/v1.9.4/src/layer/marker/Marker.Drag.js)

Run this ES module on a page with Leaflet 1.9.4 loaded as `L`. It works with an existing draggable marker on a geographic map. The example below uses `setLatLng` to deliver three repeatable move events without a map or tiles.

```js
import { buildGeographicZones } from 'https://cdn.jsdelivr.net/gh/pgg898200-ship-it/streamsieve@891581c5af80f5ae43b971ea9db55cc66794601c/edgechime/examples/antimeridian/zones.mjs';

const zones = buildGeographicZones([[176.84, -21.02, -178.16, -12.46]]);

function watchMarker(marker, report) {
  let previous = marker.getLatLng().wrap();
  zones.at(previous.lng, previous.lat, id => report(id, true));
  function onMove({ latlng }) {
    const next = latlng.wrap();
    zones.move(previous.lng, previous.lat, next.lng, next.lat, report);
    previous = next;
  }
  marker.on('move', onMove);
  return () => marker.off('move', onMove);
}

const marker = L.marker([-18, 176]);     // Leaflet takes [latitude, longitude]
const stop = watchMarker(marker, (id, entered) => console.log(id, entered));
marker.setLatLng([-18, 179]);            // 0 true
marker.setLatLng([-18, 181]);            // still inside Fiji
marker.setLatLng([-18, 183]);            // 0 false
stop();
```

### What the replay measures

[![At 18°S, crossing from 179°E to 179°W stays inside Fiji. Two rectangle callbacks become zero zone events.](https://pgg898200-ship-it.github.io/cachepin/edgechime/antimeridian/route.svg)](https://pgg898200-ship-it.github.io/cachepin/edgechime/antimeridian/)

[Step through all nine moves in Leaflet](https://pgg898200-ship-it.github.io/cachepin/edgechime/antimeridian/).

Over nine moves, directly forwarding callbacks from the split rectangles produces **12 callbacks**. Combining the pieces by zone ID produces **8**. The difference occurs on two moves where the point switches between pieces while staying inside Fiji. These counts measure event correctness on the supplied route. The test checks point membership and every ordered move between 117 positions against a direct longitude/latitude predicate, including the TomTom box and both RFC boxes.

### Coordinate and event contract

Use static, positive-area 2D boxes in `[west, south, east, north]` order, with longitudes in [−180, 180] and latitudes in [−90, 90]. When west exceeds east, the adapter splits the longitude interval at the date line. Longitudes +180 and −180 denote the same position. The box [−180, south, 180, north] spans all longitudes. Equal endpoints and the zero-width combination west = 180, east = −180 are rejected.

Membership follows EdgeChime's half-open rule. The west and south edges belong to a box, and the east and north edges are excluded. Latitude +90 is outside every supported box. Use this for bbox subscriptions sampled at two endpoints. Polygon interiors, geodesic paths, intermediate crossings and altitude require separate handling. A wrapped box adds one physical rectangle when both pieces have positive width. Each move holds a temporary map of zone IDs touched by physical callbacks.
