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

### What the replay measures

Over nine moves, directly forwarding callbacks from the split rectangles produces **12 callbacks**. Combining the pieces by zone ID produces **8**. The difference occurs on two moves where the point switches between pieces while staying inside Fiji. These counts measure event correctness on the supplied route. The test checks point membership and every ordered move between 117 positions against a direct longitude/latitude predicate, including the TomTom box and both RFC boxes.

### Coordinate and event contract

Use static, positive-area 2D boxes in `[west, south, east, north]` order, with longitudes in [−180, 180] and latitudes in [−90, 90]. When west exceeds east, the adapter splits the longitude interval at the date line. Longitudes +180 and −180 denote the same position. The box [−180, south, 180, north] spans all longitudes. Equal endpoints and the zero-width combination west = 180, east = −180 are rejected.

Membership follows EdgeChime's half-open rule. The west and south edges belong to a box, and the east and north edges are excluded. Latitude +90 is outside every supported box. Use this for bbox subscriptions sampled at two endpoints. Polygon interiors, geodesic paths, intermediate crossings and altitude require separate handling. A wrapped box adds one physical rectangle when both pieces have positive width. Each move holds a temporary map of zone IDs touched by physical callbacks.
