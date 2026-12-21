/* Wandelen: random round walks from openrouteservice on an OpenStreetMap map, and following them with GPS.
   tools/build.py puts this file into index.html. Leaflet is loaded from vendor/ when the tab first opens. */
(function () {
    "use strict";
    // The trainingsgids and the standalone app Ommetje (ommetje/) share this file; Ommetje sets window.WALK_CFG:
    // its own storage names, no Apple Health, the settings on the same page and Leaflet one folder up.
    var CFG = window.WALK_CFG || {};
    var STORE = CFG.store || "tg:";
    var KEY_KEY = STORE + "ors-key", PREF_KEY = STORE + "walk-prefs", FAV_KEY = STORE + "walk-favs",
        HIST_KEY = STORE + "walks", ACTIVE_KEY = STORE + "walk-active";
    var KEY_WHERE = CFG.keyWhere || "Instellingen › Wandelen";
    // openrouteservice moved to api.heigit.org (api.openrouteservice.org is gone since 2026-11-24):
    // routes at /openrouteservice/v2, address search (Pelias) at /pelias/v1.
    var API = "https://api.heigit.org";
    // playgrounds come from OpenStreetMap (free, no key): Overpass at OpenStreetMap France, then the main
    // Overpass server in Germany, and as a last resort OpenStreetMap's own search (Nominatim, at most 40 results)
    var OVERPASS = ["https://overpass.openstreetmap.fr/api/interpreter", "https://overpass-api.de/api/interpreter"];
    var NOMINATIM = "https://nominatim.openstreetmap.org/search";
    var PLAY_COLOR = "#f59e0b";
    var LEAFLET = (CFG.root || "") + "vendor/leaflet-1.9.4/";
    var TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
    var ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>' +
        ' · <a href="https://openrouteservice.org" target="_blank" rel="noopener">openrouteservice</a>';
    var COLORS = ["#8b5cf6", "#2563eb", "#16a34a"];
    var SPEED = 5 / 3.6;               // walking speed for the time estimate, m/s
    var OFF_ROUTE = 40, BACK_ON = 25;  // metres from the route
    // openrouteservice surface codes that are not paved
    var UNPAVED = { 2: 1, 8: 1, 9: 1, 10: 1, 11: 1, 12: 1, 15: 1, 16: 1, 17: 1 };
    // openrouteservice instruction types
    var ARROWS = { 0: "↰", 1: "↱", 2: "↰", 3: "↱", 4: "↖", 5: "↗", 6: "↑", 7: "⟳", 8: "⟳", 9: "↶", 10: "⚑", 11: "↑", 12: "↖", 13: "↗" };
    var KINDS = { plain: "Gewoon", green: "Groen & rustig", nature: "Natuurpaden" };

    function $(id) { return document.getElementById(id); }
    function lsGet(k, d) {
        try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; }
    }
    function lsSet(k, v) {
        try {
            if (v == null) { localStorage.removeItem(k); } else { localStorage.setItem(k, JSON.stringify(v)); }
            return true;
        } catch (e) { return false; }
    }
    function pad(n) { return (n < 10 ? "0" : "") + n; }
    function isoDay(ms) { var d = new Date(ms); return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
    function km(m, digits) { return (m / 1000).toFixed(digits == null ? 1 : digits).replace(".", ",") + " km"; }
    function dist(m) { return m < 950 ? Math.max(0, Math.round(m / 10) * 10) + " m" : km(m); }
    function dur(s) {
        s = Math.round(s / 60) * 60;
        var h = Math.floor(s / 3600), mi = Math.floor(s % 3600 / 60);
        return h ? h + " u " + pad(mi) + " min" : mi + " min";
    }
    function clock(s) {
        s = Math.max(0, Math.floor(s));
        var h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60);
        return (h ? h + ":" + pad(m) : m) + ":" + pad(s % 60);
    }
    function pace(sec, m) {
        if (m < 100) { return "–"; }
        var p = Math.round(sec / (m / 1000));
        return Math.floor(p / 60) + ":" + pad(p % 60) + " /km";
    }
    function esc(s) {
        return String(s).replace(/[&<>"']/g, function (c) {
            return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
        });
    }
    function newSeed() { return Math.floor(Math.random() * 100000); }
    function nf(n) { return Math.round(n).toLocaleString("nl-NL"); }
    // steps are estimated from the distance and your step length (Instellingen › Wandelen)
    function stepsOf(m, round) { return Math.round(m / prefs.stride / (round || 100)) * (round || 100); }
    function inSteps() { return prefs.unit === "steps"; }
    function amount(m) { return inSteps() ? "±" + nf(stepsOf(m)) + " stappen" : km(m); }
    function targetM() { return inSteps() ? prefs.steps * prefs.stride : prefs.km * 1000; }

    // ---------- geometry ----------
    var RAD = Math.PI / 180, EARTH = 6371008.8;
    function hav(a, b) {
        var dLat = (b[0] - a[0]) * RAD, dLon = (b[1] - a[1]) * RAD;
        var s = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
            Math.cos(a[0] * RAD) * Math.cos(b[0] * RAD) * Math.sin(dLon / 2) * Math.sin(dLon / 2);
        return 2 * EARTH * Math.asin(Math.min(1, Math.sqrt(s)));
    }
    // compass bearing (radians, 0 = north) from a to b, and the point d metres from a in that direction
    function bearing(a, b) {
        return Math.atan2((b[1] - a[1]) * Math.cos(a[0] * RAD), b[0] - a[0]);
    }
    function dest(a, th, d) {
        return [a[0] + d * Math.cos(th) / (RAD * EARTH), a[1] + d * Math.sin(th) / (RAD * EARTH * Math.cos(a[0] * RAD))];
    }
    // a route in local metres around its first point: xy per point and the distance along it (cum)
    function prep(coords, steps) {
        var o = coords[0], ky = RAD * EARTH, kx = Math.cos(o[0] * RAD) * ky;
        var xy = [], cum = [];
        for (var i = 0; i < coords.length; i++) {
            xy.push([(coords[i][1] - o[1]) * kx, (coords[i][0] - o[0]) * ky]);
            cum.push(i ? cum[i - 1] + Math.hypot(xy[i][0] - xy[i - 1][0], xy[i][1] - xy[i - 1][1]) : 0);
        }
        return { coords: coords, steps: steps || [], xy: xy, cum: cum, total: cum[cum.length - 1] || 0, o: o, kx: kx, ky: ky };
    }
    function toXY(r, ll) { return [(ll[1] - r.o[1]) * r.kx, (ll[0] - r.o[0]) * r.ky]; }
    // the point of the route closest to p, looking only between `from` and `to` metres along it
    function nearest(r, p, from, to) {
        var best = { d: Infinity, at: 0 }, xy = r.xy, cum = r.cum;
        for (var i = 0; i < xy.length - 1; i++) {
            if (cum[i + 1] < from) { continue; }
            if (cum[i] > to) { break; }
            var a = xy[i], b = xy[i + 1], dx = b[0] - a[0], dy = b[1] - a[1], len2 = dx * dx + dy * dy;
            var t = len2 ? ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / len2 : 0;
            t = Math.max(0, Math.min(1, t));
            var d = Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
            if (d < best.d) { best = { d: d, at: cum[i] + t * (cum[i + 1] - cum[i]) }; }
        }
        return best;
    }
    // [lat, lon] of the point `at` metres along the route, and the index of the segment it is on
    function pointAt(r, at) {
        var c = r.cum, i = 0;
        while (i < c.length - 2 && c[i + 1] < at) { i++; }
        var seg = c[i + 1] - c[i], t = seg ? Math.max(0, Math.min(1, (at - c[i]) / seg)) : 0;
        var a = r.coords[i], b = r.coords[i + 1] || a;
        return { ll: [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])], i: i };
    }
    // how much of the route goes twice over the same stretch, and which grid cells it passes (to compare routes)
    function analyse(r) {
        var CELL = 12, seen = {}, coarse = {}, over = 0, n = 0, i = 0;
        for (var s = 0; s <= r.total; s += 8) {
            while (i < r.cum.length - 2 && r.cum[i + 1] < s) { i++; }
            var seg = r.cum[i + 1] - r.cum[i], t = seg ? (s - r.cum[i]) / seg : 0;
            var x = r.xy[i][0] + t * (r.xy[i + 1][0] - r.xy[i][0]), y = r.xy[i][1] + t * (r.xy[i + 1][1] - r.xy[i][1]);
            var cx = Math.floor(x / CELL), cy = Math.floor(y / CELL), hit = false;
            for (var dx = -1; dx <= 1 && !hit; dx++) {
                for (var dy = -1; dy <= 1; dy++) {
                    var v = seen[(cx + dx) + "," + (cy + dy)];
                    if (v !== undefined && s - v > 80) { hit = true; break; }
                }
            }
            n++;
            if (hit) { over++; }
            if (seen[cx + "," + cy] === undefined) { seen[cx + "," + cy] = s; }
            coarse[Math.floor(x / 30) + "," + Math.floor(y / 30)] = 1;
        }
        r.overlap = n ? over / n : 0;
        r.cells = coarse;
    }
    function similarity(a, b) {
        var ka = Object.keys(a.cells), kb = Object.keys(b.cells), same = 0;
        ka.forEach(function (k) { if (b.cells[k]) { same++; } });
        return same / Math.max(1, Math.min(ka.length, kb.length));
    }

    // ---------- compact storage of lines (Google's encoded polyline, 5 decimals) ----------
    function encNum(v) {
        v = v < 0 ? ~(v << 1) : v << 1;
        var s = "";
        while (v >= 0x20) { s += String.fromCharCode((0x20 | (v & 0x1f)) + 63); v >>= 5; }
        return s + String.fromCharCode(v + 63);
    }
    function encode(coords) {
        var out = "", pla = 0, plo = 0;
        coords.forEach(function (c) {
            var la = Math.round(c[0] * 1e5), lo = Math.round(c[1] * 1e5);
            out += encNum(la - pla) + encNum(lo - plo);
            pla = la; plo = lo;
        });
        return out;
    }
    function decode(str) {
        var out = [], i = 0, la = 0, lo = 0;
        function next() {
            var r = 0, sh = 0, b;
            do { b = str.charCodeAt(i++) - 63; r |= (b & 0x1f) << sh; sh += 5; } while (b >= 0x20);
            return r & 1 ? ~(r >> 1) : r >> 1;
        }
        while (i < (str || "").length) { la += next(); lo += next(); out.push([la / 1e5, lo / 1e5]); }
        return out;
    }

    // ---------- openrouteservice ----------
    var noWeightings = false;
    function getKey() { return String(lsGet(KEY_KEY, "") || "").trim(); }
    function orsError(status, j) {
        var err = j && j.error, msg = err && (err.message || (typeof err === "string" ? err : "")) || "", code = err && err.code;
        if (status === 401 || status === 403) { return "De API-key wordt niet geaccepteerd. Controleer hem bij " + KEY_WHERE + "."; }
        if (status === 429) { return "Even te veel aanvragen voor de gratis API-key. Probeer het over een minuut opnieuw."; }
        if (code === 2010) { return "Geen pad gevonden bij het startpunt. Kies een startpunt dichter bij een weg of pad."; }
        if (code === 2009) { return "Er is hier geen rondje van deze lengte te vinden. Probeer een andere afstand of een ander startpunt."; }
        return "De routeservice gaf een fout (" + status + (msg ? ": " + msg : "") + ").";
    }
    function request(path, opts) {
        return fetch(API + path, opts).then(function (r) {
            return r.json().catch(function () { return null; }).then(function (j) {
                if (r.ok) { return j; }
                var e = new Error(orsError(r.status, j));
                e.status = r.status;
                throw e;
            });
        }, function () {
            throw new Error(navigator.onLine === false
                ? "Geen internetverbinding. Probeer het opnieuw als je online bent."
                : "De routeservice is niet bereikbaar. Probeer het over een paar minuten opnieuw.");
        });
    }
    // a walk through the given points ([lat, lon]); one point and a round_trip option for a random loop
    function directions(points, kind, roundOpts) {
        var body = {
            coordinates: points.map(function (p) { return [p[1], p[0]]; }),
            instructions: true,
            language: "nl",
            units: "m",
            extra_info: ["surface"],
            options: roundOpts ? { round_trip: roundOpts } : {}
        };
        var weighted = kind !== "plain" && !noWeightings;
        if (weighted) { body.options.profile_params = { weightings: { green: 1, quiet: 1 } }; }
        countCall();
        return request("/openrouteservice/v2/directions/" + (kind === "nature" ? "foot-hiking" : "foot-walking") + "/geojson", {
            method: "POST",
            headers: { "Authorization": getKey(), "Content-Type": "application/json", "Accept": "application/json, application/geo+json" },
            body: JSON.stringify(body)
        }).catch(function (e) {
            // the green/quiet preference is not offered everywhere: then plan without it
            if (e.status === 400 && weighted) { noWeightings = true; return directions(points, kind, roundOpts); }
            throw e;
        });
    }
    // route requests from this phone today, shown under the API-key (the limit counts every phone with the key)
    var COUNT_KEY = STORE + "ors-count";
    function countCall() {
        var c = lsGet(COUNT_KEY, {}), day = isoDay(Date.now());
        if (c.day !== day) { c = { day: day, n: 0 }; }
        c.n++;
        lsSet(COUNT_KEY, c);
        showCount();
    }
    function showCount() {
        var el = $("wk-quota"), c = lsGet(COUNT_KEY, {});
        if (!el) { return; }
        var n = c.day === isoDay(Date.now()) ? c.n : 0;
        el.textContent = "Vandaag " + n + " routeverzoek" + (n === 1 ? "" : "en") + " vanaf deze telefoon. " +
            "Gratis mag 40 per minuut en 2000 per dag, samen voor iedereen die deze API-key gebruikt. Eén keer routes maken kost 3 tot 6.";
    }
    function roundTrip(start, length, seed, points, kind) {
        return directions([start], kind, { length: Math.round(length), points: points, seed: seed });
    }
    // via: for a route through extra points, what to say on arriving at each of them (null: say nothing)
    function parse(j, via) {
        var f = j && j.features && j.features[0];
        if (!f || !f.geometry || f.geometry.coordinates.length < 2) { throw new Error("Geen route ontvangen."); }
        var coords = f.geometry.coordinates.map(function (c) { return [c[1], c[0]]; });
        var steps = [], segs = f.properties.segments || [];
        segs.forEach(function (seg, k) {
            (seg.steps || []).forEach(function (s) {
                var st = { t: s.type, txt: s.instruction || "", w: s.way_points ? s.way_points[0] : 0 };
                if (k > 0 && s.type === 11) { return; }  // "vertrek" again after a via point
                if (k < segs.length - 1 && s.type === 10) {
                    if (!via || !via[k]) { return; }
                    st.txt = via[k];
                }
                steps.push(st);
            });
        });
        var r = prep(coords, steps);
        r.distance = (f.properties.summary && f.properties.summary.distance) || r.total;
        var surf = f.properties.extras && f.properties.extras.surface;
        r.unpaved = null;
        if (surf && surf.summary) {
            var tot = 0, un = 0;
            surf.summary.forEach(function (x) { tot += x.distance || 0; if (UNPAVED[x.value]) { un += x.distance || 0; } });
            if (tot) { r.unpaved = un / tot; }
        }
        analyse(r);
        return r;
    }
    function geocode(text) {
        var q = "?text=" + encodeURIComponent(text) + "&size=5";
        var near = startLL || here;
        q += near ? "&focus.point.lat=" + near[0] + "&focus.point.lon=" + near[1] : "&boundary.country=NL";
        return request("/pelias/v1/search" + q, { headers: { "Authorization": getKey(), "Accept": "application/json" } }).then(function (j) {
            return ((j && j.features) || []).map(function (f) {
                return { ll: [f.geometry.coordinates[1], f.geometry.coordinates[0]], label: f.properties.label || f.properties.name };
            });
        });
    }

    // openrouteservice's routes come out longer than asked (the length is a target, not a promise).
    // Learn by how much, per kind of route and for playground loops, so the first request usually fits:
    // the free key allows 40 route requests a minute, shared by everyone who uses it.
    function stretch(k) {
        var v = (prefs.stretch || {})[k];
        return v >= 0.6 && v <= 2.5 ? v : (k === "play" ? 1.3 : 1.1);
    }
    function learn(k, ratio) {
        if (!(ratio > 0.5 && ratio < 3)) { return; }
        prefs.stretch = prefs.stretch || {};
        prefs.stretch[k] = +(stretch(k) * 0.6 + ratio * 0.4).toFixed(3);
        savePrefs();
    }
    var TRIES = 2;  // requests per route at most: one more when the first is too long or short, or walks back over itself
    // One route of about L metres (within 10%, at least 300 m).
    function variant(start, L, kind, points) {
        var tol = Math.max(300, L * 0.1), best = null, calls = 0;
        function score(r) { return Math.abs(r.distance - L) / L + r.overlap; }
        function attempt(seed, len) {
            calls++;
            return roundTrip(start, len, seed, points, kind).then(function (j) {
                var r = parse(j);
                r.kind = kind;
                learn(kind, r.distance / len);
                if (!best || score(r) < score(best)) { best = r; }
                if (calls < TRIES) {
                    if (Math.abs(r.distance - L) > tol) { return attempt(seed, len * Math.max(0.5, Math.min(2, L / r.distance))); }
                    if (r.overlap > 0.3) { return attempt(newSeed(), len); }
                }
                return best;
            }).catch(function (e) {
                if (best) { return best; }
                throw e;
            });
        }
        return attempt(newSeed(), L / stretch(kind));
    }

    // ---------- playgrounds ----------
    var playCache = null;
    function playgrounds(start, radius) {
        var key = start[0].toFixed(3) + "," + start[1].toFixed(3) + "," + radius;
        if (playCache && playCache.key === key) { return Promise.resolve(playCache.list); }
        var q = '[out:json][timeout:20];nwr["leisure"="playground"](around:' + radius + "," + start[0].toFixed(6) + "," + start[1].toFixed(6) + ");out center;";
        var why = [];
        function one(url) {
            var ctl = window.AbortController ? new AbortController() : null;
            var timer = ctl && setTimeout(function () { ctl.abort(); }, 25000);
            return fetch(url, {
                method: "POST",
                headers: { "Content-Type": "application/x-www-form-urlencoded" },
                body: "data=" + encodeURIComponent(q),
                signal: ctl ? ctl.signal : undefined
            }).then(function (r) {
                if (!r.ok) { throw new Error(String(r.status)); }
                // a broken server answers 200 with an HTML error page
                return r.json().catch(function () { throw new Error("geen gegevens"); });
            }).catch(function (e) {
                throw new Error(e.name === "AbortError" ? "te traag" : /^\d+$|^geen/.test(e.message) ? e.message : "geen verbinding");
            }).then(function (j) { clearTimeout(timer); return j; }, function (e) { clearTimeout(timer); throw e; });
        }
        // every server once, and a busy one (429, 504) once more after a short wait
        function nominatim() {
            var dLat = radius / (RAD * EARTH), dLon = dLat / Math.cos(start[0] * RAD);
            var box = [start[1] - dLon, start[0] + dLat, start[1] + dLon, start[0] - dLat].map(function (v) { return v.toFixed(5); }).join(",");
            return fetch(NOMINATIM + "?q=%5Bplayground%5D&format=jsonv2&limit=40&bounded=1&viewbox=" + box).then(function (r) {
                if (!r.ok) { throw new Error(String(r.status)); }
                return r.json();
            }).then(function (list) {
                return { elements: (list || []).filter(function (x) { return x.type === "playground"; })
                    .map(function (x) { return { lat: +x.lat, lon: +x.lon, tags: { name: x.name || "" } }; }) };
            }, function (e) {
                why.push("nominatim.openstreetmap.org: " + (/^\d+$/.test(e.message) ? e.message : "geen verbinding"));
                throw new Error("De speeltuinen konden niet worden opgehaald (" + why.join(", ") + "). Probeer het over een minuut opnieuw.");
            });
        }
        function go(i, again) {
            if (i >= OVERPASS.length) { return nominatim(); }
            return one(OVERPASS[i]).catch(function (e) {
                var host = OVERPASS[i].split("/")[2];
                if (!again && /^(429|502|503|504)$/.test(e.message)) {
                    return new Promise(function (ok) { setTimeout(ok, 2000); }).then(function () { return go(i, true); });
                }
                why.push(host + ": " + e.message);
                return go(i + 1, false);
            });
        }
        return go(0, false).then(function (j) {
            var list = [];
            ((j && j.elements) || []).forEach(function (e) {
                var t = e.tags || {}, ll = e.lat != null ? [e.lat, e.lon] : e.center ? [e.center.lat, e.center.lon] : null;
                if (!ll || /^(private|no|customers)$/.test(t.access || "")) { return; }
                if (list.some(function (p) { return hav(p.ll, ll) < 40; })) { return; }
                list.push({ ll: ll, name: t.name || "" });
            });
            playCache = { key: key, list: list };
            return list;
        });
    }
    // up to n playgrounds that fit in a loop of L metres, spread over different directions
    function pickPlaygrounds(start, list, L, n) {
        var ideal = L / 4.5;
        var fit = list.map(function (p) { return { p: p, d: hav(start, p.ll), th: bearing(start, p.ll) }; })
            .filter(function (c) { return c.d >= 100 && c.d <= L * 0.4; })
            .sort(function (a, b) { return Math.abs(a.d - ideal) - Math.abs(b.d - ideal); });
        var out = [];
        fit.forEach(function (c) {
            if (out.length >= n) { return; }
            var apart = out.every(function (o) { var x = Math.abs(o.th - c.th) % (2 * Math.PI); return Math.min(x, 2 * Math.PI - x) > 50 * RAD; });
            if (apart) { out.push(c); }
        });
        fit.forEach(function (c) { if (out.length < n && out.indexOf(c) < 0) { out.push(c); } });
        return out.map(function (c) { return c.p; });
    }
    // A loop of about L metres via playground P: start, P, a turning point Q, back to the start.
    // Q is set so that the straight-line triangle times the detour factor of the streets is L.
    function playVariant(start, L, kind, P, side) {
        var tol = Math.max(300, L * 0.1), best = null, calls = 0;
        var dp = hav(start, P.ll), th = bearing(start, P.ll);
        var alpha = (70 + Math.random() * 30) * RAD;
        function perim(dq) { return dp + Math.sqrt(dp * dp + dq * dq - 2 * dp * dq * Math.cos(alpha)) + dq; }
        function qDist(target) {
            if (perim(0) >= target) { return 0; }
            var lo = 0, hi = L;
            for (var i = 0; i < 40; i++) { var mid = (lo + hi) / 2; if (perim(mid) < target) { lo = mid; } else { hi = mid; } }
            return lo;
        }
        function score(r) { return Math.abs(r.distance - L) / L + r.overlap; }
        var say = P.name ? "Je bent bij speeltuin " + P.name + "." : "Je bent bij de speeltuin.";
        function attempt(factor) {
            calls++;
            var dq = Math.max(80, qDist(L / factor)), q = dest(start, th + side * alpha, dq);
            return directions([start, P.ll, q, start], kind).then(function (j) {
                var r = parse(j, [say, null]);
                r.kind = kind;
                r.play = { ll: P.ll, name: P.name };
                if (!best || score(r) < score(best)) { best = r; }
                var f = Math.max(1, Math.min(2.5, r.distance / perim(dq)));
                learn("play", f);
                if (calls < TRIES) {
                    if (Math.abs(r.distance - L) > tol) { return attempt(f); }
                    if (r.overlap > 0.3) { side = -side; return attempt(f); }
                }
                return best;
            }).catch(function (e) {
                if (best) { return best; }
                throw e;
            });
        }
        return attempt(stretch("play"));
    }

    // ---------- state ----------
    var prefs = lsGet(PREF_KEY, {});
    if (!(prefs.km >= 1)) { prefs.km = 5; }
    if (prefs.unit !== "steps") { prefs.unit = "km"; }
    if (!(prefs.steps >= 500)) { prefs.steps = 10000; }
    if (!(prefs.stride >= 0.4 && prefs.stride <= 1.2)) { prefs.stride = 0.75; }
    if (!KINDS[prefs.kind]) { prefs.kind = "green"; }
    if (["gps", "map", "search"].indexOf(prefs.start) < 0) { prefs.start = "gps"; }
    if (prefs.speak === undefined) { prefs.speak = true; }
    prefs.play = prefs.play === true;
    function savePrefs() { lsSet(PREF_KEY, prefs); }

    var map = null, layers = null, startMarker = null, hereMarker = null, trackLayer = null;
    var startLL = null, here = null, pickMode = false;
    var routes = [], selected = -1, gen = 0, busy = false;

    function setStatus(text, cls) {
        var el = $("wk-status");
        el.textContent = text || "";
        el.className = "sync-status" + (cls ? " " + cls : "");
    }
    function setStartNote(text) { $("wk-start-note").textContent = text || ""; }

    // ---------- Leaflet ----------
    var leafletP = null;
    function loadLeaflet() {
        if (window.L) { return Promise.resolve(window.L); }
        if (!leafletP) {
            leafletP = new Promise(function (ok, fail) {
                var css = document.createElement("link");
                css.rel = "stylesheet";
                css.href = LEAFLET + "leaflet.css";
                document.head.appendChild(css);
                var s = document.createElement("script");
                s.src = LEAFLET + "leaflet.js";
                s.onload = function () { ok(window.L); };
                s.onerror = function () { leafletP = null; s.remove(); fail(new Error("De kaart kon niet laden. Ben je online?")); };
                document.head.appendChild(s);
            });
        }
        return leafletP;
    }
    function newMap(el, opts) {
        var m = window.L.map(el, opts || {});
        window.L.tileLayer(TILES, { maxZoom: 19, attribution: ATTR }).addTo(m);
        m.attributionControl.setPrefix(false);
        return m;
    }
    function dot(ll, color, radius) {
        return window.L.circleMarker(ll, { radius: radius || 8, color: "#fff", weight: 3, fillColor: color, fillOpacity: 1 });
    }
    function initMap() {
        if (map) { map.invalidateSize(); return; }
        map = newMap("wk-map");
        map.setView(prefs.lastStart || [52.13, 5.29], prefs.lastStart ? 14 : 7);
        layers = window.L.layerGroup().addTo(map);
        map.on("click", function (e) {
            if (!pickMode) { return; }
            setStart([e.latlng.lat, e.latlng.lng], "Startpunt gekozen op de kaart.");
        });
        if (prefs.start === "gps") { locate(); }
        else if (prefs.lastStart) { setStart(prefs.lastStart, prefs.startLabel || "Je vorige startpunt."); }
        if (prefs.start === "map") { pickMode = true; }
    }

    // ---------- start point ----------
    function geoError(e) {
        if (e && e.code === 1) { return "Geen toegang tot je locatie. Sta locatie toe (iPhone: Instellingen › Privacy › Locatievoorzieningen › Safari) of kies je startpunt op de kaart."; }
        if (e && e.code === 3) { return "Je locatie werd niet op tijd gevonden. Probeer het opnieuw of kies je startpunt op de kaart."; }
        return "Je locatie is niet beschikbaar. Kies je startpunt op de kaart.";
    }
    function locate() {
        return new Promise(function (ok, fail) {
            if (!navigator.geolocation) { fail(new Error("Deze browser kan je locatie niet bepalen.")); return; }
            setStartNote("Locatie zoeken…");
            navigator.geolocation.getCurrentPosition(function (pos) {
                here = [pos.coords.latitude, pos.coords.longitude];
                if (map) {
                    if (!hereMarker) { hereMarker = dot(here, "#2563eb", 7).addTo(map); } else { hereMarker.setLatLng(here); }
                }
                if (prefs.start === "gps") { setStart(here, "Start bij je huidige locatie (±" + Math.round(pos.coords.accuracy) + " m)."); }
                ok(here);
            }, function (e) {
                var msg = geoError(e);
                setStartNote(msg);
                fail(new Error(msg));
            }, { enableHighAccuracy: true, timeout: 15000, maximumAge: 30000 });
        });
    }
    function setStart(ll, label) {
        var moved = !startLL || hav(startLL, ll) > 30;
        startLL = ll;
        prefs.lastStart = [+ll[0].toFixed(6), +ll[1].toFixed(6)];
        prefs.startLabel = label;
        savePrefs();
        setStartNote(label);
        if (!map) { return; }
        if (!startMarker) { startMarker = dot(ll, "#16a34a", 9).addTo(map); } else { startMarker.setLatLng(ll); }
        if (moved) {
            clearRoutes();
            map.setView(ll, Math.max(map.getZoom(), 14));
        }
    }

    // ---------- routes on the map ----------
    function clearRoutes() {
        gen++;
        routes = [];
        selected = -1;
        renderRoutes();
    }
    function drawRoutes() {
        if (!map) { return; }
        layers.clearLayers();
        if (trackLayer) { map.removeLayer(trackLayer); trackLayer = null; }
        routes.forEach(function (r, i) {
            if (i === selected) { return; }
            window.L.polyline(r.coords, { color: r.color, weight: 5, opacity: selected < 0 ? 0.85 : 0.4 })
                .on("click", function () { select(i); }).addTo(layers);
        });
        if (selected >= 0) {
            var r = routes[selected];
            window.L.polyline(r.coords, { color: "#fff", weight: 10, opacity: 0.9 }).addTo(layers);
            window.L.polyline(r.coords, { color: r.color, weight: 6 }).addTo(layers);
            if (!startLL) { dot(r.coords[0], "#16a34a", 9).addTo(layers); }
        }
        routes.forEach(function (r, i) {
            if (r.play && (selected < 0 || i === selected)) { dot(r.play.ll, PLAY_COLOR, 7).addTo(layers); }
        });
        if (startMarker) { startMarker.bringToFront(); }
    }
    function fitRoutes() {
        var all = [];
        (selected >= 0 ? [routes[selected]] : routes).forEach(function (r) { all = all.concat(r.coords); });
        if (all.length) { map.fitBounds(all, { padding: [24, 24] }); }
    }
    function select(i) {
        selected = i;
        renderRoutes();
        drawRoutes();
    }
    function routeFacts(r) {
        var bits = [];
        if (r.play) { bits.push("🛝 langs " + (r.play.name ? "speeltuin " + r.play.name : "een speeltuin")); }
        if (r.unpaved != null) { bits.push(Math.round(r.unpaved * 100) + "% onverhard"); }
        bits.push(r.overlap > 0.05 ? Math.round(r.overlap * 100) + "% dubbel gelopen" : "geen stukken dubbel");
        return bits.join(" · ");
    }
    function renderRoutes() {
        var box = $("wk-routes");
        box.innerHTML = "";
        routes.forEach(function (r, i) {
            var b = document.createElement("button");
            b.type = "button";
            b.className = "wk-route";
            b.setAttribute("aria-pressed", i === selected ? "true" : "false");
            b.innerHTML = '<span class="wk-swatch" style="background:' + r.color + '"></span>' +
                "<span><b>" + esc(r.name || "Route " + (i + 1)) + "</b> " + (inSteps() ? amount(r.distance) + " · " : "") + km(r.distance) + " · ±" + dur(r.distance / SPEED) +
                "<small>" + esc(routeFacts(r)) + "</small></span>";
            b.addEventListener("click", function () { select(i); fitRoutes(); });
            box.appendChild(b);
        });
        $("wk-actions").hidden = selected < 0;
        var r = routes[selected];
        $("wk-fav").hidden = !r || !!r.favId;
        $("wk-unfav").hidden = !r || !r.favId;
    }

    function generate() {
        if (busy) { return; }
        if (!getKey()) { showSetup(true); setStatus("Stel eerst je API-key in (" + KEY_WHERE + ").", "err"); return; }
        var need = startLL ? Promise.resolve(startLL) : (prefs.start === "gps" ? locate() : Promise.reject(new Error(
            prefs.start === "map" ? "Tik eerst op de kaart waar je wilt starten." : "Zoek eerst een adres als startpunt.")));
        need.then(function (start) {
            clearRoutes();
            var my = gen, L = targetM();
            busy = true;
            $("wk-go").disabled = true;
            $("wk-again").disabled = true;
            setStatus(prefs.play ? "Speeltuinen zoeken…" : "Routes zoeken…");
            var found = [], errors = [], done = 0, picks = [], pi = 0, note = "";
            function batch(n) {
                var pts = [3, 4, 5].sort(function () { return Math.random() - 0.5; });
                var jobs = [];
                for (var i = 0; i < n; i++) {
                    var job;
                    if (picks.length) {
                        job = playVariant(start, L, prefs.kind, picks[pi % picks.length], Math.floor(pi / picks.length) % 2 ? -1 : 1);
                        pi++;
                    } else {
                        job = variant(start, L, prefs.kind, pts[i % 3]);
                    }
                    jobs.push(job.then(function (r) {
                        found.push(r);
                    }, function (e) { errors.push(e); }).then(function () {
                        done++;
                        if (my === gen) { setStatus("Routes zoeken… (" + Math.min(done, 3) + " van 3)"); }
                    }));
                }
                return Promise.all(jobs);
            }
            function distinct() {
                var keep = [];
                found.sort(function (a, b) { return Math.abs(a.distance - L) / L + a.overlap - (Math.abs(b.distance - L) / L + b.overlap); });
                found.forEach(function (r) {
                    if (keep.length < 3 && keep.every(function (k) { return similarity(k, r) < 0.6; })) { keep.push(r); }
                });
                return keep;
            }
            var playP = !prefs.play ? Promise.resolve() : playgrounds(start, Math.round(Math.min(L * 0.45, 8000))).then(function (list) {
                picks = pickPlaygrounds(start, list, L, 3);
                if (!picks.length) { note = "Geen openbare speeltuin gevonden die in een rondje van deze lengte past; dit zijn gewone routes."; }
            }, function (e) {
                note = e.message + " Dit zijn gewone routes.";
            }).then(function () {
                if (my === gen) { setStatus("Routes zoeken…"); }
            });
            // three routes, and no extra round when two come out alike: then show fewer (saves requests)
            return playP.then(function () { return batch(3); }).then(distinct).then(function (keep) {
                if (my !== gen) { return; }
                routes = keep;
                routes.forEach(function (r, i) { r.color = COLORS[i]; });
                selected = routes.length ? 0 : -1;
                renderRoutes();
                drawRoutes();
                if (routes.length) {
                    fitRoutes();
                    var langs = routes[0].play ? " langs een speeltuin" : "";
                    setStatus((routes.length === 1 ? "1 route" + langs + " gevonden." : routes.length + " routes" + langs + " gevonden. Tik op een route om hem te kiezen.") +
                        (note ? " " + note : ""), "ok");
                } else {
                    setStatus(errors.length ? errors[0].message : "Geen route gevonden.", "err");
                }
            });
        }).catch(function (e) {
            setStatus(e.message, "err");
        }).then(function () {
            busy = false;
            $("wk-go").disabled = false;
            $("wk-again").disabled = false;
        });
    }

    // ---------- saved routes and walks ----------
    function favs() { return lsGet(FAV_KEY, []); }
    function history() { return lsGet(HIST_KEY, []); }
    function storeRoute(r) {
        var s = { coords: encode(r.coords), steps: r.steps, distance: Math.round(r.distance), unpaved: r.unpaved, kind: r.kind, name: r.name || "" };
        if (r.play) { s.play = r.play; }
        return s;
    }
    function loadRoute(s) {
        var r = prep(decode(s.coords), s.steps);
        r.distance = s.distance || r.total;
        r.unpaved = s.unpaved;
        r.kind = s.kind;
        r.name = s.name || "";
        if (s.play) { r.play = s.play; }
        analyse(r);
        return r;
    }
    function saveFav() {
        var r = routes[selected];
        if (!r) { return; }
        var name = prompt("Naam voor deze route:", (r.name || "Rondje") + " " + km(r.distance) + (inSteps() ? " (" + amount(r.distance) + ")" : ""));
        if (name === null) { return; }
        var f = favs(), item = storeRoute(r);
        item.id = Date.now();
        item.name = name.trim() || "Rondje " + km(r.distance);
        item.created = isoDay(Date.now());
        f.unshift(item);
        if (!lsSet(FAV_KEY, f)) { alert("Opslaan lukte niet: de opslag van de browser is vol."); return; }
        r.name = item.name;
        r.favId = item.id;
        renderRoutes();
        renderLists();
    }
    function removeFav(id) {
        lsSet(FAV_KEY, favs().filter(function (f) { return f.id !== id; }));
        routes.forEach(function (r) { if (r.favId === id) { r.favId = null; } });
        renderRoutes();
        renderLists();
    }
    function showFav(f) {
        loadLeaflet().then(function () {
            var r = loadRoute(f);
            r.favId = f.id;
            r.color = COLORS[0];
            gen++;
            routes = [r];
            selected = 0;
            startLL = null;
            if (startMarker) { map.removeLayer(startMarker); startMarker = null; }
            renderRoutes();
            drawRoutes();
            fitRoutes();
            setStatus("Bewaarde route: " + f.name + ".", "ok");
            $("wk-map").scrollIntoView({ behavior: "smooth", block: "center" });
        });
    }
    function showWalk(w) {
        if (!map || !w.track) { return; }
        var pts = decode(w.track);
        if (pts.length < 2) { return; }
        if (trackLayer) { map.removeLayer(trackLayer); }
        trackLayer = window.L.polyline(pts, { color: "#ec4899", weight: 5 }).addTo(map);
        map.fitBounds(pts, { padding: [24, 24] });
        $("wk-map").scrollIntoView({ behavior: "smooth", block: "center" });
    }
    function renderLists() {
        var fl = $("wk-favs"), f = favs();
        fl.innerHTML = f.length ? "" : '<li class="empty-note">Nog geen bewaarde routes. Kies een route en tik op ★ Bewaren.</li>';
        f.forEach(function (item) {
            var li = document.createElement("li");
            li.innerHTML = '<button type="button" class="wk-item-main"><b>' + esc(item.name) + "</b><small>" +
                km(item.distance) + (inSteps() ? " · " + amount(item.distance) : "") + " · " + esc(KINDS[item.kind] || "") + "</small></button>" +
                '<button type="button" class="wk-del" aria-label="Verwijder ' + esc(item.name) + '">✕</button>';
            li.querySelector(".wk-item-main").addEventListener("click", function () { showFav(item); });
            li.querySelector(".wk-del").addEventListener("click", function () {
                if (confirm("Route \"" + item.name + "\" verwijderen?")) { removeFav(item.id); }
            });
            fl.appendChild(li);
        });

        var hl = $("wk-history"), h = history();
        hl.innerHTML = h.length ? "" : '<li class="empty-note">Nog geen wandelingen gelopen.</li>';
        h.slice(0, 30).forEach(function (w) {
            var li = document.createElement("li");
            var d = new Date(w.start);
            li.innerHTML = '<button type="button" class="wk-item-main"><b>' +
                d.toLocaleDateString("nl-NL", { weekday: "short", day: "numeric", month: "short" }) + " · " + km(w.walked) + "</b><small>" +
                (inSteps() ? amount(w.walked) + " · " : "") + clock(w.dur) + " · " + pace(w.dur, w.walked) + (w.name ? " · " + esc(w.name) : "") + "</small></button>" +
                '<button type="button" class="wk-gpx" aria-label="GPX van deze wandeling">GPX</button>';
            li.querySelector(".wk-item-main").addEventListener("click", function () { showWalk(w); });
            li.querySelector(".wk-gpx").addEventListener("click", function () {
                shareGpx("wandeling-" + isoDay(w.start) + ".gpx", "Wandeling " + isoDay(w.start), decode(w.track), w.t, w.start);
            });
            hl.appendChild(li);
        });

        // this week, Monday to Sunday
        var now = new Date(), monday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - (now.getDay() + 6) % 7).getTime();
        var wk = h.filter(function (w) { return w.start >= monday; });
        var m = wk.reduce(function (s, w) { return s + (w.walked || 0); }, 0);
        $("wk-week").textContent = wk.length ? "deze week " + km(m) + (inSteps() ? " (" + amount(m) + ")" : "") + " in " + wk.length + (wk.length === 1 ? " wandeling" : " wandelingen") : "";
    }

    // ---------- GPX ----------
    function gpx(name, pts, times, startMs) {
        var s = '<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Trainingsgids" xmlns="http://www.topografix.com/GPX/1/1">\n' +
            "<trk><name>" + esc(name) + "</name><type>walking</type><trkseg>\n";
        pts.forEach(function (p, i) {
            s += '<trkpt lat="' + p[0].toFixed(6) + '" lon="' + p[1].toFixed(6) + '">' +
                (times && times[i] != null ? "<time>" + new Date(startMs + times[i] * 1000).toISOString() + "</time>" : "") + "</trkpt>\n";
        });
        return s + "</trkseg></trk>\n</gpx>\n";
    }
    function shareGpx(file, name, pts, times, startMs) {
        if (!pts || pts.length < 2) { alert("Er is nog geen route om te bewaren."); return; }
        var text = gpx(name, pts, times, startMs), f = null;
        try { f = new File([text], file, { type: "application/gpx+xml" }); } catch (e) { /* old browser */ }
        if (f && navigator.canShare && navigator.canShare({ files: [f] })) {
            navigator.share({ files: [f], title: name }).catch(function () { /* cancelled */ });
            return;
        }
        var a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([text], { type: "application/gpx+xml" }));
        a.download = file;
        document.body.appendChild(a);
        a.click();
        setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
    }

    // ---------- sound ----------
    var audio = null, voice = null;
    function pickVoice() {
        if (!window.speechSynthesis) { return; }
        voice = speechSynthesis.getVoices().filter(function (v) { return /^nl([-_]|$)/i.test(v.lang); })[0] || null;
    }
    if (window.speechSynthesis) {
        pickVoice();
        if (speechSynthesis.addEventListener) { speechSynthesis.addEventListener("voiceschanged", pickVoice); }
    }
    function speak(text) {
        if (!prefs.speak || !window.speechSynthesis || !text) { return; }
        var u = new SpeechSynthesisUtterance(text);
        u.lang = "nl-NL";
        if (voice) { u.voice = voice; }
        speechSynthesis.speak(u);
    }
    function unlockAudio() {
        var AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) { return; }
        if (!audio) { audio = new AC(); }
        if (audio.state === "suspended") { audio.resume(); }
    }
    function beep() {
        if (!audio || !prefs.speak) { return; }
        [0, 0.3].forEach(function (t) {
            var o = audio.createOscillator(), g = audio.createGain();
            o.frequency.value = 660;
            g.gain.setValueAtTime(0.0001, audio.currentTime + t);
            g.gain.exponentialRampToValueAtTime(0.35, audio.currentTime + t + 0.02);
            g.gain.exponentialRampToValueAtTime(0.0001, audio.currentTime + t + 0.22);
            o.connect(g).connect(audio.destination);
            o.start(audio.currentTime + t);
            o.stop(audio.currentTime + t + 0.25);
        });
    }

    // ---------- following a route ----------
    var F = null, fmap = null, fl = {}, watchId = null, tickId = null, wake = null, autoFollow = true;

    function keepAwake() {
        if (!F || wake || !("wakeLock" in navigator) || document.visibilityState !== "visible") { return; }
        navigator.wakeLock.request("screen").then(function (l) {
            if (!F) { l.release(); return; }
            wake = l;
            l.addEventListener("release", function () { if (wake === l) { wake = null; } });
        }).catch(function () { /* not allowed, fine */ });
    }
    function persist(force) {
        if (!F) { return; }
        var now = Date.now();
        if (!force && now - (F.savedAt || 0) < 10000) { return; }
        F.savedAt = now;
        lsSet(ACTIVE_KEY, {
            startedAt: F.startedAt, savedAt: now, walked: F.walked, progress: F.progress, reached: F.reached,
            spoken: F.spoken, track: encode(F.track), times: F.times, lastGood: F.lastGood, route: storeRoute(F.route)
        });
    }
    function startFollow(route, saved) {
        F = {
            route: route, startedAt: Date.now(), walked: 0, progress: 0, reached: false, spoken: {},
            track: [], times: [], lastGood: null, pos: null, acc: null, off: false, offN: 0, jump: 0
        };
        if (saved) {
            ["startedAt", "walked", "progress", "reached", "spoken", "times", "lastGood"].forEach(function (k) {
                if (saved[k] != null) { F[k] = saved[k]; }
            });
            F.track = decode(saved.track);
            if (F.times.length !== F.track.length) { F.times = F.track.map(function () { return null; }); }
        }
        $("wk-follow").hidden = false;
        $("wk-done").hidden = true;
        $("wk-panel").hidden = false;
        document.body.classList.add("wk-walking");
        $("wk-speak").setAttribute("aria-pressed", prefs.speak ? "true" : "false");
        $("wk-speak").textContent = prefs.speak ? "🔊" : "🔇";
        autoFollow = true;
        $("wk-center").hidden = true;
        loadLeaflet().then(function () {
            if (!F) { return; }
            if (fmap) { fmap.remove(); }
            fmap = newMap("wk-fmap", { zoomControl: false });
            fmap.setView(route.coords[0], 17);
            fl.route = window.L.polyline(route.coords, { color: "#2563eb", weight: 7, opacity: 0.75 }).addTo(fmap);
            fl.walked = window.L.polyline([], { color: "#a1a1aa", weight: 7, opacity: 0.9 }).addTo(fmap);
            fl.start = dot(route.coords[0], "#16a34a", 9).addTo(fmap);
            if (route.play) { dot(route.play.ll, PLAY_COLOR, 8).addTo(fmap); }
            fl.acc = window.L.circle(route.coords[0], { radius: 0, stroke: false, fillColor: "#3b82f6", fillOpacity: 0.15 }).addTo(fmap);
            fl.me = dot(route.coords[0], "#3b82f6", 8);
            fmap.on("dragstart", function () { autoFollow = false; $("wk-center").hidden = false; });
            if (F.pos) { updateFollowMap(); }
        }).catch(function () { $("wk-fmap").textContent = "De kaart kon niet laden; je kunt de aanwijzingen wel volgen."; });
        unlockAudio();
        if (!saved) {
            var first = route.steps[0];
            speak("Route gestart, " + (inSteps() ? "ongeveer " + stepsOf(route.distance) + " stappen" : km(route.distance).replace(" km", " kilometer")) +
                ". " + (first ? first.txt : ""));
        }
        watchId = navigator.geolocation.watchPosition(onFix, function (e) {
            $("wk-next-txt").textContent = geoError(e);
        }, { enableHighAccuracy: true, maximumAge: 2000, timeout: 30000 });
        tickId = setInterval(renderFollow, 1000);
        keepAwake();
        persist(true);
        renderFollow();
    }
    function addPoint(ll) {
        F.lastGood = ll;
        var last = F.track[F.track.length - 1];
        if (!last || hav(last, ll) >= 10) {
            F.track.push([+ll[0].toFixed(6), +ll[1].toFixed(6)]);
            F.times.push(Math.round((Date.now() - F.startedAt) / 1000));
        }
    }
    function nextStep() {
        var r = F.route, s = r.steps;
        for (var i = 0; i < s.length; i++) {
            if (s[i].t === 11) { continue; }  // "vertrek": already said at the start
            var at = r.cum[Math.min(s[i].w, r.cum.length - 1)];
            if (at > F.progress + 3) { return { i: i, s: s[i], left: at - F.progress }; }
        }
        return null;
    }
    function announce() {
        if (!F.reached) { return; }
        var n = nextStep();
        if (!n) { return; }
        if (n.left <= 30 && !F.spoken[n.i + "n"]) {
            F.spoken[n.i + "n"] = F.spoken[n.i + "f"] = 1;
            speak(n.s.txt);
        } else if (n.left <= 120 && n.left > 60 && n.s.t !== 6 && !F.spoken[n.i + "f"]) {
            F.spoken[n.i + "f"] = 1;
            speak("Over " + Math.round(n.left / 10) * 10 + " meter: " + n.s.txt);
        }
    }
    function onFix(pos) {
        if (!F) { return; }
        var c = pos.coords, ll = [c.latitude, c.longitude], acc = c.accuracy || 999, r = F.route;
        F.pos = ll;
        F.acc = acc;
        // distance walked: only fixes that are accurate enough, and no standing-still jitter
        if (acc <= 35) {
            if (!F.lastGood) { addPoint(ll); }
            else {
                var d = hav(F.lastGood, ll);
                if (d >= Math.max(5, acc / 3)) { F.walked += d; addPoint(ll); }
            }
        }
        // where on the route: near where you were, so a loop that passes the same spot twice does not jump ahead
        var p = toXY(r, ll);
        var glob = nearest(r, p, -1, Infinity);
        var loc = nearest(r, p, F.progress - 60, F.progress + 300);
        var cand = null;
        if (loc.d <= OFF_ROUTE) { cand = loc; F.jump = 0; }
        else if (glob.d <= BACK_ON && ++F.jump >= 2) { cand = glob; }  // took a shortcut or skipped a part
        if (cand) { F.progress = cand.at; F.reached = true; }
        F.offBy = glob.d;
        if (F.reached && acc <= 50) {
            if (glob.d > OFF_ROUTE) {
                if (!F.off && ++F.offN >= 2) { F.off = true; F.offSaidAt = 0; }
            } else {
                F.offN = 0;
                if (F.off && glob.d < BACK_ON) { F.off = false; speak("Je bent weer op de route."); }
            }
        }
        if (F.off && Date.now() - (F.offSaidAt || 0) > 60000) {
            F.offSaidAt = Date.now();
            beep();
            speak("Let op, je bent van de route af.");
        }
        announce();
        if (F.reached && F.progress > r.total * 0.7 && r.total - F.progress < 30) { finish(true); return; }
        updateFollowMap();
        renderFollow();
        persist(false);
    }
    function updateFollowMap() {
        if (!fmap || !F || !F.pos) { return; }
        if (!fmap.hasLayer(fl.me)) { fl.me.addTo(fmap); }
        fl.me.setLatLng(F.pos);
        fl.acc.setLatLng(F.pos).setRadius(Math.min(F.acc || 0, 200));
        var at = pointAt(F.route, F.progress);
        fl.walked.setLatLngs(F.progress > 0 ? F.route.coords.slice(0, at.i + 1).concat([at.ll]) : []);
        if (autoFollow) { fmap.panTo(F.pos, { animate: true }); }
    }
    function renderFollow() {
        if (!F) { return; }
        var r = F.route, el = (Date.now() - F.startedAt) / 1000;
        var left = Math.max(0, r.total - F.progress);
        $("wk-f-walked-l").textContent = inSteps() ? "Stappen" : "Gelopen";
        $("wk-f-left-l").textContent = inSteps() ? "Nog stappen" : "Nog";
        $("wk-f-walked").textContent = inSteps() ? nf(stepsOf(F.walked, 10)) : km(F.walked, 2);
        $("wk-f-left").textContent = inSteps() ? nf(stepsOf(left, 10)) : km(left);
        $("wk-f-time").textContent = clock(el);
        $("wk-f-pace").textContent = pace(el, F.walked);
        $("wk-bar").style.width = (100 * Math.min(1, F.progress / r.total)).toFixed(1) + "%";
        var arrow = "↑", head = "", txt = "";
        if (!F.pos) {
            arrow = "⌖"; head = "Locatie zoeken…"; txt = "Even geduld, je positie wordt bepaald.";
        } else if (!F.reached) {
            arrow = "⚑"; head = dist(hav(F.pos, r.coords[0])); txt = "Loop naar het begin van de route (groene stip).";
        } else {
            var n = nextStep();
            if (n) { arrow = ARROWS[n.s.t] || "↑"; head = dist(n.left); txt = n.s.txt; }
            else { arrow = "⚑"; head = dist(r.total - F.progress); txt = "Nog even rechtdoor naar het eindpunt."; }
        }
        $("wk-arrow").textContent = arrow;
        $("wk-next-dist").textContent = head;
        if (!(F.pos == null && /toegang|niet beschikbaar|op tijd/.test($("wk-next-txt").textContent))) { $("wk-next-txt").textContent = txt; }
        $("wk-off").hidden = !F.off;
        if (F.off) { $("wk-off").textContent = "⚠ Je bent van de route af (" + Math.round(F.offBy) + " m)"; }
    }
    function stopTracking() {
        if (watchId != null) { navigator.geolocation.clearWatch(watchId); watchId = null; }
        clearInterval(tickId);
        if (wake) { wake.release().catch(function () { /* already gone */ }); wake = null; }
    }
    // Apple Health: a web app cannot write to it, so the Opdrachten shortcut "Wandeling loggen" does (iPhone/iPad).
    // Same hand-off as "Training loggen" in the guide: the walk goes along as JSON text.
    var IOS = CFG.health !== false &&
        (/iP(hone|ad|od)/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1));
    var SHORTCUT = "Wandeling loggen";
    // the guide's switch "Automatisch opslaan na een training of wandeling" (Instellingen › Apple Gezondheid)
    function healthAuto() {
        try { return localStorage.getItem("tg:health-auto") !== "off"; } catch (e) { return true; }
    }
    function bodyKg() {
        var w = (lsGet("tg:body:v1", {}) || {}).weights || {};
        var days = Object.keys(w).filter(function (d) { return w[d] !== null && w[d] !== "" && isFinite(+w[d]) && +w[d] > 0; }).sort();
        return days.length ? +w[days[days.length - 1]] : 80;
    }
    // kcal = MET x kg x hours, with the walking MET for the pace (Compendium of Physical Activities)
    function walkKcal(m, s) {
        var kmh = s > 0 ? m / s * 3.6 : 0;
        var met = kmh < 3.2 ? 2.0 : kmh < 4 ? 2.8 : kmh < 5 ? 3.5 : kmh < 5.6 ? 4.3 : kmh < 6.4 ? 5.0 : 6.3;
        return Math.round(met * bodyKg() * s / 3600);
    }
    function healthUrl(w, now) {
        var input = {
            duur: Math.max(1, Math.round(w.dur / 60)), geleden: Math.max(1, Math.round((now - w.start) / 60000)),
            kcal: walkKcal(w.walked, w.dur), km: Math.round(w.walked / 10) / 100, naam: w.name || "Wandeling"
        };
        return "shortcuts://run-shortcut?name=" + encodeURIComponent(SHORTCUT) + "&input=text&text=" + encodeURIComponent(JSON.stringify(input));
    }
    function toHealth(w, auto) {
        $("wk-done-health").textContent = "↻ Opnieuw naar Apple Gezondheid";
        $("wk-done-hnote").textContent = (auto ? "Je wandeling is naar Apple Gezondheid gestuurd via je opdracht \"" + SHORTCUT + "\"." :
            "De opdracht \"" + SHORTCUT + "\" wordt gestart.") + " Veeg daarna terug naar de gids.";
        location.href = healthUrl(w, Date.now());
    }
    function finish(arrived, endMs) {
        var f = F;
        if (!f) { return; }
        stopTracking();
        F = null;
        var el = Math.round(((endMs || Date.now()) - f.startedAt) / 1000);
        var entry = null;
        if (f.walked >= 100 || el >= 120) {
            entry = {
                id: Date.now(), date: isoDay(f.startedAt), start: f.startedAt, dur: el, walked: Math.round(f.walked),
                planned: Math.round(f.route.distance), name: f.route.name || "", kind: f.route.kind,
                track: encode(f.track), t: f.times
            };
            var h = history();
            h.unshift(entry);
            if (h.length > 300) { h.length = 300; }
            if (!lsSet(HIST_KEY, h)) {
                // storage full: keep the walk, drop the oldest tracks
                for (var i = h.length - 1; i > 0 && !lsSet(HIST_KEY, h); i--) { h[i].track = ""; h[i].t = []; }
            }
            // the training guide's sync puts it in the Google Sheet (tab "Wandelingen")
            try { document.dispatchEvent(new CustomEvent("tg:walk-saved")); } catch (e) { /* old browser */ }
        }
        lsSet(ACTIVE_KEY, null);
        if (arrived) { beep(); speak("Je bent er. Goed gedaan!"); }
        $("wk-panel").hidden = true;
        $("wk-off").hidden = true;
        $("wk-arrow").textContent = arrived ? "⚑" : "■";
        $("wk-next-dist").textContent = arrived ? "Je bent er!" : "Gestopt";
        $("wk-next-txt").textContent = arrived ? "Goed gedaan." : entry ? "Je wandeling is bewaard." : "Te kort om te bewaren.";
        $("wk-done-title").textContent = arrived ? "Wandeling klaar 🎉" : "Wandeling gestopt";
        $("wk-done-stats").innerHTML =
            "<div><span>Gelopen</span><b>" + km(f.walked, 2) + "</b></div>" +
            "<div><span>Stappen</span><b>±" + nf(stepsOf(f.walked, 10)) + "</b></div>" +
            "<div><span>Tijd</span><b>" + clock(el) + "</b></div>" +
            "<div><span>Tempo</span><b>" + pace(el, f.walked) + "</b></div>";
        $("wk-done").hidden = false;
        $("wk-done-health").hidden = !(IOS && entry);
        $("wk-done-health").textContent = "❤ Opslaan in Apple Gezondheid";
        $("wk-done-hnote").textContent = "";
        $("wk-done-health").onclick = function () { toHealth(entry, false); };
        // like Einde workout: straight to the shortcut. If iOS does not open it (no tap, e.g. on arrival), the button stays.
        if (IOS && entry && healthAuto()) { toHealth(entry, true); }
        if (fmap && fl.walked) {
            // show the whole route with the track you walked on it
            if (f.track.length > 1) { fl.walked.setLatLngs(f.track).setStyle({ color: "#ec4899" }); } else { fl.walked.setLatLngs([]); }
            autoFollow = false;
            $("wk-center").hidden = true;
            fmap.invalidateSize();
            fmap.fitBounds(f.route.coords.concat(f.track), { padding: [20, 20] });
        }
        $("wk-done-gpx").onclick = function () {
            shareGpx("wandeling-" + isoDay(f.startedAt) + ".gpx", "Wandeling " + isoDay(f.startedAt), f.track, f.times, f.startedAt);
        };
        $("wk-done-gpx").hidden = f.track.length < 2;
        renderLists();
    }
    function closeFollow() {
        $("wk-follow").hidden = true;
        document.body.classList.remove("wk-walking");
        if (fmap) { fmap.remove(); fmap = null; }
        fl = {};
        if (map) { setTimeout(function () { map.invalidateSize(); }, 0); }
        renderResume();
    }
    function renderResume() {
        var a = lsGet(ACTIVE_KEY, null);
        $("wk-resume").hidden = !(a && a.route) || !!F;
        if (a && a.route) {
            $("wk-resume-text").textContent = "Gestart " + new Date(a.startedAt).toLocaleString("nl-NL", { weekday: "short", hour: "2-digit", minute: "2-digit" }) +
                ", " + km(a.walked || 0, 2) + " gelopen van " + km(a.route.distance) + ".";
        }
    }
    function resume() {
        var a = lsGet(ACTIVE_KEY, null);
        if (!a || !a.route) { renderResume(); return; }
        $("wk-resume").hidden = true;
        startFollow(loadRoute(a.route), a);
    }

    // ---------- setup (key) ----------
    // the key is set on the Instellingen page (card Wandelen); the Wandelen tab only says so while there is none
    function showSetup(open) { $("wk-setup").hidden = !open; }
    function keyStatus(text, cls) {
        $("wk-key-status").textContent = text || "";
        $("wk-key-status").className = "sync-status" + (cls ? " " + cls : "");
    }

    // ---------- wiring ----------
    function pressed(group, attr, value) {
        Array.prototype.forEach.call(document.querySelectorAll(group + " [" + attr + "]"), function (b) {
            b.setAttribute("aria-pressed", b.getAttribute(attr) === value ? "true" : "false");
        });
    }
    var UNITS = {
        km: { min: 1, max: 30, step: 0.5, quick: [3, 5, 8, 10, 15] },
        steps: { min: 1000, max: 40000, step: 500, quick: [5000, 8000, 10000, 12000, 15000] }
    };
    function unitValue() { return inSteps() ? prefs.steps : prefs.km; }
    function setValue(v) {
        if (inSteps()) { prefs.steps = v; } else { prefs.km = v; }
        savePrefs();
        showKm();
    }
    function showKm() {
        var u = UNITS[prefs.unit], s = $("wk-km"), m = targetM();
        s.min = u.min; s.max = u.max; s.step = u.step; s.value = unitValue();
        pressed(".wk-unit", "data-wk-unit", prefs.unit);
        $("wk-km-out").textContent = inSteps() ? nf(prefs.steps) + " stappen" : String(prefs.km).replace(".", ",") + " km";
        $("wk-km-sub").textContent = (inSteps() ? km(m) : "±" + nf(stepsOf(m)) + " stappen") + " · ±" + dur(m / SPEED);
        var q = $("wk-quick");
        q.innerHTML = "";
        u.quick.forEach(function (v) {
            var b = document.createElement("button");
            b.type = "button";
            b.textContent = inSteps() ? nf(v) : v + " km";
            b.setAttribute("aria-pressed", v === unitValue() ? "true" : "false");
            b.addEventListener("click", function () { setValue(v); });
            q.appendChild(b);
        });
    }
    showKm();
    $("wk-km").addEventListener("input", function () { setValue(+$("wk-km").value); });
    Array.prototype.forEach.call(document.querySelectorAll("[data-wk-unit]"), function (b) {
        b.addEventListener("click", function () {
            var m = targetM();
            prefs.unit = b.getAttribute("data-wk-unit");
            // keep about the same distance when switching
            if (inSteps()) { prefs.steps = Math.max(1000, Math.min(40000, Math.round(m / prefs.stride / 500) * 500)); }
            else { prefs.km = Math.max(1, Math.min(30, Math.round(m / 500) / 2)); }
            savePrefs();
            showKm();
            renderRoutes();
            renderLists();
        });
    });
    $("wk-stride").value = Math.round(prefs.stride * 100);
    $("wk-stride").addEventListener("change", function () {
        var v = +$("wk-stride").value;
        if (!(v >= 40 && v <= 120)) { $("wk-stride").value = Math.round(prefs.stride * 100); return; }
        prefs.stride = v / 100;
        savePrefs();
        showKm();
        renderRoutes();
        renderLists();
    });
    pressed(".wk-kind", "data-wk-kind", prefs.kind);
    Array.prototype.forEach.call(document.querySelectorAll("[data-wk-kind]"), function (b) {
        b.addEventListener("click", function () {
            prefs.kind = b.getAttribute("data-wk-kind");
            pressed(".wk-kind", "data-wk-kind", prefs.kind);
            savePrefs();
        });
    });
    $("wk-play").checked = prefs.play;
    $("wk-play").addEventListener("change", function () {
        prefs.play = $("wk-play").checked;
        savePrefs();
    });
    function applyStartMode() {
        pressed(".wk-start", "data-wk-start", prefs.start);
        $("wk-search-form").hidden = prefs.start !== "search";
        pickMode = prefs.start === "map";
    }
    applyStartMode();
    Array.prototype.forEach.call(document.querySelectorAll("[data-wk-start]"), function (b) {
        b.addEventListener("click", function () {
            prefs.start = b.getAttribute("data-wk-start");
            savePrefs();
            applyStartMode();
            if (prefs.start === "gps") { locate().catch(function () { /* note shown */ }); }
            else if (prefs.start === "map") { setStartNote("Tik op de kaart waar je wilt starten."); }
            else { setStartNote(""); $("wk-search").focus(); }
        });
    });
    $("wk-search-form").addEventListener("submit", function (ev) {
        ev.preventDefault();
        var text = $("wk-search").value.trim(), list = $("wk-search-results");
        if (!text) { return; }
        if (!getKey()) { showSetup(true); setStartNote("Stel eerst je API-key in (" + KEY_WHERE + ")."); return; }
        list.innerHTML = '<li class="empty-note">Zoeken…</li>';
        geocode(text).then(function (res) {
            list.innerHTML = res.length ? "" : '<li class="empty-note">Niets gevonden.</li>';
            res.forEach(function (x) {
                var li = document.createElement("li"), b = document.createElement("button");
                b.type = "button";
                b.textContent = x.label;
                b.addEventListener("click", function () {
                    list.innerHTML = "";
                    loadLeaflet().then(function () { initMap(); setStart(x.ll, "Start bij " + x.label + "."); });
                });
                li.appendChild(b);
                list.appendChild(li);
            });
        }).catch(function (e) { list.innerHTML = '<li class="empty-note">' + esc(e.message) + "</li>"; });
    });
    $("wk-go").addEventListener("click", generate);
    $("wk-again").addEventListener("click", generate);
    $("wk-fav").addEventListener("click", saveFav);
    $("wk-unfav").addEventListener("click", function () {
        var r = routes[selected];
        if (r && r.favId && confirm("Deze route uit je bewaarde routes halen?")) { removeFav(r.favId); }
    });
    $("wk-route-gpx").addEventListener("click", function () {
        var r = routes[selected];
        if (r) { shareGpx("route-" + (r.distance / 1000).toFixed(1) + "km.gpx", r.name || "Rondje " + km(r.distance), r.coords); }
    });
    $("wk-start").addEventListener("click", function () {
        var r = routes[selected];
        if (!r) { return; }
        if (!navigator.geolocation) { alert("Deze browser kan je locatie niet volgen."); return; }
        if (lsGet(ACTIVE_KEY, null) && !confirm("Er loopt nog een wandeling. Die stoppen en deze starten?")) { return; }
        lsSet(ACTIVE_KEY, null);
        startFollow(r);
    });
    $("wk-stop").addEventListener("click", function () {
        if (confirm("Wandeling stoppen? Wat je gelopen hebt wordt bewaard.")) { finish(false); }
    });
    $("wk-done-close").addEventListener("click", closeFollow);
    $("wk-center").addEventListener("click", function () {
        autoFollow = true;
        $("wk-center").hidden = true;
        if (fmap && F && F.pos) { fmap.setView(F.pos, Math.max(fmap.getZoom(), 16)); }
    });
    $("wk-overview").addEventListener("click", function () {
        if (!fmap || !F) { return; }
        autoFollow = false;
        $("wk-center").hidden = false;
        fmap.fitBounds(F.route.coords, { padding: [20, 20] });
    });
    function setSpeak(on) {
        prefs.speak = on;
        savePrefs();
        $("wk-speak-pref").checked = on;
        $("wk-speak").setAttribute("aria-pressed", on ? "true" : "false");
        $("wk-speak").textContent = on ? "🔊" : "🔇";
        if (!on && window.speechSynthesis) { speechSynthesis.cancel(); }
    }
    $("wk-speak").addEventListener("click", function () { unlockAudio(); setSpeak(!prefs.speak); });
    $("wk-speak-pref").checked = prefs.speak;
    $("wk-speak-pref").addEventListener("change", function () { setSpeak($("wk-speak-pref").checked); });
    $("wk-resume-go").addEventListener("click", resume);
    $("wk-resume-stop").addEventListener("click", function () {
        var a = lsGet(ACTIVE_KEY, null);
        if (!a || !a.route) { renderResume(); return; }
        // close the old walk as it was when the app last saw it
        F = { route: loadRoute(a.route), startedAt: a.startedAt, walked: a.walked || 0, track: decode(a.track), times: a.times || [], progress: a.progress || 0 };
        finish(false, a.savedAt);
        closeFollow();
    });
    $("wk-key-form").addEventListener("submit", function (ev) {
        ev.preventDefault();
        var k = $("wk-key").value.trim();
        if (!k) { return; }
        lsSet(KEY_KEY, k);
        maskKey(true);
        showSetup(false);
        setStatus("");
        keyStatus(CFG.keySaved || "API-key bewaard. Je kunt routes maken in het tabblad Wandelen.", "ok");
    });
    $("wk-key-forget").addEventListener("click", function () {
        lsSet(KEY_KEY, null);
        $("wk-key").value = "";
        showSetup(true);
        keyStatus("API-key gewist.");
    });
    $("wk-key").value = getKey();
    function maskKey(on) {
        $("wk-key").classList.toggle("wk-masked", on);
        $("wk-key-show").textContent = on ? "Toon" : "Verberg";
        $("wk-key-show").setAttribute("aria-pressed", on ? "false" : "true");
    }
    $("wk-key-show").addEventListener("click", function () { maskKey(!$("wk-key").classList.contains("wk-masked")); });
    // from the Wandelen tab to the key form on the Instellingen page
    $("wk-setup-go").addEventListener("click", function () {
        var to = document.querySelector('label[for="tab7"]');
        if (to) { to.click(); }
        setTimeout(function () {
            $("wk-key-form").scrollIntoView({ block: "center" });
            $("wk-key").focus();
        }, 50);
    });

    document.addEventListener("visibilitychange", function () {
        if (document.visibilityState === "visible") { keepAwake(); renderFollow(); } else { persist(true); }
    });
    window.addEventListener("pagehide", function () { persist(true); });

    var tab = $("tab10");
    function activate() {
        if (!tab.checked) { return; }
        showSetup(!getKey());
        loadLeaflet().then(function () { setTimeout(initMap, 0); }).catch(function (e) { setStatus(e.message, "err"); });
    }
    Array.prototype.forEach.call(document.querySelectorAll('input[name="tab-group"]'), function (r) {
        r.addEventListener("change", activate);
    });
    renderLists();
    renderResume();
    showCount();
    // the app was closed during a walk (iOS does that in the background): pick it up again
    var active = lsGet(ACTIVE_KEY, null);
    if (active && active.route && Date.now() - (active.savedAt || active.startedAt) < 2 * 3600 * 1000) {
        tab.checked = true;
        resume();
    }
    activate();
})();
