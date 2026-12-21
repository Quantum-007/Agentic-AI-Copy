from __future__ import annotations

import hashlib
import math
import time
from typing import Any

UTILITIES = [
    {
        "id": "pepco-md",
        "name": "Pepco Maryland",
        "zone": "PEPCO",
        "pjm_node": "PEPCO_RESID_AGG",
        "feeders": [
            {"id": "PEP-1042", "substation": "Takoma", "kv": 13.2, "customers": 1840},
            {"id": "PEP-1188", "substation": "Rockville", "kv": 13.2, "customers": 2210},
            {"id": "PEP-1310", "substation": "Gaithersburg", "kv": 34.5, "customers": 960},
        ],
    },
    {
        "id": "bge",
        "name": "Baltimore Gas and Electric",
        "zone": "BGE",
        "pjm_node": "BGE_RESID_AGG",
        "feeders": [
            {"id": "BGE-2201", "substation": "Westport", "kv": 13.8, "customers": 3120},
            {"id": "BGE-2274", "substation": "Towson", "kv": 13.8, "customers": 2744},
            {"id": "BGE-2419", "substation": "Columbia", "kv": 34.5, "customers": 1502},
        ],
    },
    {
        "id": "delmarva",
        "name": "Delmarva Power",
        "zone": "DPL",
        "pjm_node": "DPL_RESID_AGG",
        "feeders": [
            {"id": "DPL-3308", "substation": "Salisbury", "kv": 12.47, "customers": 1288},
            {"id": "DPL-3371", "substation": "Ocean City", "kv": 12.47, "customers": 990},
        ],
    },
    {
        "id": "potomac-edison",
        "name": "Potomac Edison",
        "zone": "APS",
        "pjm_node": "APS_RESID_AGG",
        "feeders": [
            {"id": "PE-4102", "substation": "Frederick", "kv": 12.5, "customers": 1766},
            {"id": "PE-4188", "substation": "Hagerstown", "kv": 34.5, "customers": 1412},
        ],
    },
    {
        "id": "smeco",
        "name": "Southern Maryland Electric Cooperative",
        "zone": "SMECO",
        "pjm_node": "SMECO_RESID_AGG",
        "feeders": [
            {"id": "SME-5011", "substation": "Hughesville", "kv": 12.47, "customers": 864},
            {"id": "SME-5074", "substation": "Lexington Park", "kv": 12.47, "customers": 1105},
        ],
    },
]


def _unit_interval(seed: str) -> float:
    digest = hashlib.sha256(seed.encode()).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def maryland_grid_snapshot(
    utility: str | None = None,
    feeder_id: str | None = None,
    now: float | None = None,
) -> dict[str, Any]:
    ts = now if now is not None else time.time()
    bucket = int(ts // 60)
    utilities = []
    for item in UTILITIES:
        if utility and item["id"] != utility and item["name"].lower() != utility.lower():
            continue
        feeders = []
        for feeder in item["feeders"]:
            if feeder_id and feeder["id"] != feeder_id:
                continue
            load_factor = 0.42 + 0.38 * _unit_interval(f"{feeder['id']}:{bucket}:load")
            voltage = 0.97 + 0.05 * _unit_interval(f"{feeder['id']}:{bucket}:v")
            feeders.append(
                {
                    **feeder,
                    "load_mw": round(feeder["customers"] * 0.0028 * load_factor, 3),
                    "load_factor": round(load_factor, 3),
                    "voltage_pu": round(voltage, 4),
                    "status": "normal" if load_factor < 0.82 else "watch",
                }
            )
        if feeder_id and not feeders:
            continue
        energy = 28 + 22 * _unit_interval(f"{item['id']}:{bucket}:lmp")
        congestion = 4 * (_unit_interval(f"{item['id']}:{bucket}:cong") - 0.35)
        loss = 0.6 + 1.4 * _unit_interval(f"{item['id']}:{bucket}:loss")
        cap = 8 + 18 * _unit_interval(f"{item['id']}:{bucket}:regd")
        perf = 0.4 + 1.8 * _unit_interval(f"{item['id']}:{bucket}:perf")
        mileage = 2.1 + 1.6 * _unit_interval(f"{item['id']}:{bucket}:mile")
        utilities.append(
            {
                "id": item["id"],
                "name": item["name"],
                "zone": item["zone"],
                "feeders": feeders,
                "pjm": {
                    "node": item["pjm_node"],
                    "lmp_usd_per_mwh": {
                        "energy": round(energy, 2),
                        "congestion": round(congestion, 2),
                        "loss": round(loss, 2),
                        "total": round(energy + congestion + loss, 2),
                    },
                    "regd": {
                        "capability_usd_per_mwh": round(cap, 2),
                        "performance_usd_per_mwh": round(perf, 2),
                        "mileage_ratio": round(mileage, 3),
                    },
                },
            }
        )
    return {
        "object": "grid.snapshot",
        "region": "maryland",
        "iso": "PJM",
        "as_of": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts)),
        "interval_seconds": 60,
        "utilities": utilities,
    }


MISSIONS = [
    {
        "id": "msn-eshore-014",
        "site": "Eastern Shore Wind Farm",
        "turbine_id": "T-14",
        "vehicle": "QI-AERO-03",
        "status": "in_flight",
        "base": {"lat": 38.412, "lon": -75.214, "alt_m": 92},
    },
    {
        "id": "msn-savage-007",
        "site": "Savage Mountain Ridge",
        "turbine_id": "T-07",
        "vehicle": "QI-AERO-01",
        "status": "inspecting",
        "base": {"lat": 39.612, "lon": -79.118, "alt_m": 118},
    },
    {
        "id": "msn-bay-021",
        "site": "Chesapeake Bay Demo Pad",
        "turbine_id": "T-21",
        "vehicle": "QI-AERO-05",
        "status": "rtb",
        "base": {"lat": 38.331, "lon": -76.452, "alt_m": 64},
    },
]


def drone_missions(
    status: str | None = None,
    mission_id: str | None = None,
    now: float | None = None,
) -> dict[str, Any]:
    ts = now if now is not None else time.time()
    bucket = int(ts // 10)
    missions = []
    for mission in MISSIONS:
        if status and mission["status"] != status:
            continue
        if mission_id and mission["id"] != mission_id:
            continue
        wind = 4.5 + 7.0 * _unit_interval(f"{mission['id']}:{bucket}:wind")
        battery = 38 + 55 * _unit_interval(f"{mission['id']}:{bucket}:batt")
        clearance = 8.5 + 6.0 * _unit_interval(f"{mission['id']}:{bucket}:clr")
        envelope = "nominal"
        if wind > 10.5 or battery < 42 or clearance < 9.5:
            envelope = "caution"
        if wind > 12.5 or battery < 35 or clearance < 8.8:
            envelope = "breach"
        heading = 360 * _unit_interval(f"{mission['id']}:{bucket}:hdg")
        missions.append(
            {
                "id": mission["id"],
                "site": mission["site"],
                "turbine_id": mission["turbine_id"],
                "vehicle": mission["vehicle"],
                "status": mission["status"],
                "telemetry": {
                    "lat": round(mission["base"]["lat"] + 0.0012 * math.sin(bucket / 7), 6),
                    "lon": round(mission["base"]["lon"] + 0.0012 * math.cos(bucket / 9), 6),
                    "alt_m": round(mission["base"]["alt_m"] + 4 * math.sin(bucket / 5), 2),
                    "heading_deg": round(heading, 1),
                    "airspeed_mps": round(6.5 + 3.2 * _unit_interval(f"{mission['id']}:{bucket}:spd"), 2),
                    "wind_mps": round(wind, 2),
                    "battery_pct": round(battery, 1),
                    "blade_clearance_m": round(clearance, 2),
                },
                "safety_envelope": {
                    "state": envelope,
                    "limits": {
                        "max_wind_mps": 12.0,
                        "min_battery_pct": 35.0,
                        "min_blade_clearance_m": 9.0,
                        "max_alt_m": 140.0,
                    },
                },
            }
        )
    return {
        "object": "drone.mission_feed",
        "as_of": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts)),
        "missions": missions,
    }


PPA_DESIGNS = [
    {
        "design": "riscv32i-core",
        "rtl": "rv32i_core.sv",
        "clock_target_mhz": 800,
        "baseline": {"power_mw": 42.8, "performance_mhz": 712, "area_um2": 186400},
        "optimized": {"power_mw": 36.1, "performance_mhz": 768, "area_um2": 191250},
    },
    {
        "design": "fft-256-pipeline",
        "rtl": "fft256_pipe.sv",
        "clock_target_mhz": 500,
        "baseline": {"power_mw": 88.4, "performance_mhz": 446, "area_um2": 402110},
        "optimized": {"power_mw": 79.6, "performance_mhz": 492, "area_um2": 418770},
    },
    {
        "design": "aes128-iterative",
        "rtl": "aes128_iter.sv",
        "clock_target_mhz": 1000,
        "baseline": {"power_mw": 19.7, "performance_mhz": 910, "area_um2": 64220},
        "optimized": {"power_mw": 17.2, "performance_mhz": 968, "area_um2": 67140},
    },
    {
        "design": "noc-4x4-router",
        "rtl": "noc_router_4x4.sv",
        "clock_target_mhz": 1200,
        "baseline": {"power_mw": 27.5, "performance_mhz": 1044, "area_um2": 97330},
        "optimized": {"power_mw": 24.9, "performance_mhz": 1168, "area_um2": 100880},
    },
]


def silicon_ppa(design: str | None = None) -> dict[str, Any]:
    rows = []
    for item in PPA_DESIGNS:
        if design and item["design"] != design:
            continue
        baseline = item["baseline"]
        optimized = item["optimized"]
        rows.append(
            {
                "design": item["design"],
                "rtl": item["rtl"],
                "clock_target_mhz": item["clock_target_mhz"],
                "baseline": baseline,
                "optimized": optimized,
                "delta": {
                    "power_mw": round(optimized["power_mw"] - baseline["power_mw"], 2),
                    "performance_mhz": round(optimized["performance_mhz"] - baseline["performance_mhz"], 2),
                    "area_um2": round(optimized["area_um2"] - baseline["area_um2"], 2),
                    "power_pct": round((optimized["power_mw"] - baseline["power_mw"]) / baseline["power_mw"] * 100, 2),
                    "performance_pct": round(
                        (optimized["performance_mhz"] - baseline["performance_mhz"]) / baseline["performance_mhz"] * 100,
                        2,
                    ),
                    "area_pct": round((optimized["area_um2"] - baseline["area_um2"]) / baseline["area_um2"] * 100, 2),
                },
            }
        )
    return {
        "object": "silicon.ppa_benchmark",
        "node": "nangate45",
        "flow": "rtl-to-ppa",
        "benchmarks": rows,
    }
