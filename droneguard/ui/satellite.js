let satMap = null;
let satDrone = null;
let satHome = null;
let satFence = null;
let satTrack = null;
let satFlight = null;
let satPoints = [];
let satVisible = false;
let satOrigin = null;

function initSatellite() {
    if (satMap) return;

    satMap = L.map("sat-map", {
        maxZoom: 19
    }).setView([0, 0], 2);

    L.tileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        {
            maxZoom: 19,
            attribution: "Imagery &copy; Esri and contributors"
        }
    ).addTo(satMap);

    L.control.scale({
        imperial: false
    }).addTo(satMap);
}

function updateSatellite(v) {
    const d = v.live || {};
    const flight = v.flight?.flight_id;

    if (!satVisible) return;
    initSatellite();

    if (flight !== satFlight) {
        [satDrone, satHome, satFence, satTrack]
            .forEach(layer => {
                if (layer) satMap.removeLayer(layer);
            });

        satDrone = satHome = satFence = satTrack = null;
        satPoints = [];
        satOrigin = null;
        satFlight = flight;
    }

    if (!flight || !d.home ||
        d.lat == null || d.lon == null ||
        Number(d.gps_fix) < 3) return;

    const home = [
        d.home[0] / 1e7,
        d.home[1] / 1e7
    ];

    const pos = [
        d.lat / 1e7,
        d.lon / 1e7
    ];

    if (![...home, ...pos].every(Number.isFinite)) return;
    if (Math.abs(pos[0]) > 90 ||
        Math.abs(pos[1]) > 180 ||
        Math.abs(home[0]) > 90 ||
        Math.abs(home[1]) > 180) return;

    const radius = Number(
        v.policy?.rules?.geofence?.radius_mm
    ) / 1000;

    if (!Number.isFinite(radius) || radius <= 0) return;

    satOrigin = home;

    if (!satHome) {
        satMap.setView(home, 17);

        satHome = L.circleMarker(home, {
            radius: 6,
            color: "#ffffff",
            fillColor: "#ffffff",
            fillOpacity: 1
        }).addTo(satMap).bindTooltip("Home");

        satFence = L.circle(home, {
            radius: radius,
            color: "#ff4545",
            dashArray: "8 6",
            fillOpacity: 0.06
        }).addTo(satMap);

        satTrack = L.polyline([], {
            color: "#38bdf8",
            weight: 4
        }).addTo(satMap);

        satDrone = L.circleMarker(pos, {
            radius: 9,
            color: "#ffffff",
            weight: 2,
            fillOpacity: 1
        }).addTo(satMap);
    }

    satFence.setLatLng(home).setRadius(radius);
    satHome.setLatLng(home);

    const outside = d.dist_home_mm != null &&
        d.dist_home_mm > radius * 1000;

    satDrone.setLatLng(pos);
    satDrone.setStyle({
        fillColor: outside ? "#ff3333" : "#22c55e"
    });

    satDrone.bindTooltip(
        "Drone | Altitude: " +
        (d.rel_alt_mm == null
            ? "-"
            : (d.rel_alt_mm / 1000).toFixed(1)) +
        " m"
    );

    const last = satPoints[satPoints.length - 1];

    if (!last || satMap.distance(last, pos) > 0.5) {
        satPoints.push(pos);
        satTrack.setLatLngs(satPoints);
    }
}

document.getElementById("sat-toggle").onclick = () => {
    satVisible = !satVisible;

    document.getElementById("map").style.display =
        satVisible ? "none" : "";

    document.getElementById("sat-map").style.display =
        satVisible ? "block" : "none";

    if (satVisible) {
        initSatellite();
        satMap.invalidateSize();
        if (typeof S !== "undefined" && S) {
            updateSatellite(S);
        }
    }
};

document.getElementById("sat-center").onclick = () => {
    if (satMap && satOrigin) {
        satMap.setView(satOrigin, 17);
    }
};
