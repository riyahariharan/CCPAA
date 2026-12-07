import fs from "fs";
import * as topojson from "topojson-client";
import { geoConicConformal, geoArea } from "d3-geo";
const us = JSON.parse(fs.readFileSync("node_modules/us-atlas/states-10m.json"));
const states = topojson.feature(us, us.objects.states);
const ca = states.features.find(f => f.id === "06");
const polys = ca.geometry.coordinates.map(c => ({ type: "Polygon", coordinates: c }));
polys.sort((a, b) => geoArea(b) - geoArea(a));
const mainland = { type: "Feature", geometry: polys[0] };
const W = 400, H = 460;
// identical projection to ca.mjs, so these line up with california.json
const proj = geoConicConformal().parallels([34, 40.5]).rotate([120, 0]).fitExtent([[4, 4], [W - 4, H - 4]], mainland);
const r1 = v => +v.toFixed(1);
const cities = {
  sacramento: [-121.4944, 38.5816], sanfrancisco: [-122.4194, 37.7749], sanjose: [-121.8863, 37.3382],
  fresno: [-119.7871, 36.7378], losangeles: [-118.2437, 34.0522], sandiego: [-117.1611, 32.7157],
};
const out = { cities: {}, parallels: [] };
for (const [k, ll] of Object.entries(cities)) out.cities[k] = proj(ll).map(r1);
// lines of latitude, evenly spaced on the map, each drawn west to east
const xc = proj([-120, 37])[0];
for (let y = 11.5; y <= 458; y += 6.3) {
  const lat = proj.invert([xc, y])[1];
  const pts = [];
  for (let lon = -126; lon <= -112.8; lon += 0.2) pts.push(proj([lon, lat]).map(r1));
  out.parallels.push({ lat: +lat.toFixed(3), d: "M" + pts.map(p => p.join(",")).join("L") });
}
fs.writeFileSync("/home/claude/2026-11-27-ccpaa-website/src/california-parallels.json", JSON.stringify(out));
console.log(out.cities, out.parallels.length, out.parallels[0].lat, out.parallels.at(-1).lat);
