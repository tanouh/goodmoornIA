"""
fetchers/transport.py — Perturbations transports en commun.
Supporte l'API SNCF (navitia) et IDFM (Île-de-France Mobilités).
"""
import httpx
from dataclasses import dataclass
from src.config import config


@dataclass
class TransportAlert:
    line: str
    severity: str     # "info" | "warning" | "critical"
    message: str
    source: str       # "SNCF" | "IDFM"


# ── SNCF via API Navitia ──────────────────────────────────────────────────────

SNCF_COVERAGE = "fr-idf"
SNCF_BASE = "https://api.sncf.com/v1"

LINE_CODES = {
    "RER A": "line:IDFM:C01742",
    "RER B": "line:IDFM:C01743",
    "RER C": "line:IDFM:C01727",
    "RER D": "line:IDFM:C01728",
    "RER E": "line:IDFM:C01729",
    "TER":   None,  # trop générique, on filtre par coverage
}


async def _fetch_sncf_disruptions(line_name: str) -> list[TransportAlert]:
    alerts = []
    line_id = LINE_CODES.get(line_name.upper())
    if not line_id:
        return alerts

    url = f"{SNCF_BASE}/coverage/{SNCF_COVERAGE}/lines/{line_id}/disruptions"
    try:
        async with httpx.AsyncClient(
            auth=(config.sncf_api_key, ""),
            timeout=10.0
        ) as client:
            resp = await client.get(url, params={"count": 5})
            if resp.status_code == 404:
                return []
            resp.raise_for_status()
            data = resp.json()

        for d in data.get("disruptions", []):
            if d.get("status") != "active":
                continue
            severity = d.get("severity", {}).get("effect", "info").lower()
            level = "critical" if "significant" in severity else "warning"
            msg = d.get("messages", [{}])[0].get("text", "Perturbation en cours")
            alerts.append(TransportAlert(
                line=line_name,
                severity=level,
                message=msg[:200],
                source="SNCF",
            ))
    except Exception as e:
        print(f"[transport/sncf] {line_name} : {e}")

    return alerts


# ── IDFM via PRIM ─────────────────────────────────────────────────────────────

IDFM_BASE = "https://prim.iledefrance-mobilites.fr/marketplace"


async def _fetch_idfm_disruptions() -> list[TransportAlert]:
    """Récupère toutes les perturbations actives via l'API IDFM."""
    alerts = []
    url = f"{IDFM_BASE}/disruptions"
    headers = {"apikey": config.idfm_api_key}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        for d in data.get("disruptions", []):
            affected = d.get("impacted_objects", [])
            for obj in affected:
                pt_line = obj.get("pt_object", {})
                line_name = pt_line.get("name", "")

                # Filtrer uniquement les lignes configurées
                if config.transport_lines and not any(
                    tl.upper() in line_name.upper()
                    for tl in config.transport_lines
                ):
                    continue

                msg = d.get("messages", [{}])[0].get("text", "Perturbation")
                alerts.append(TransportAlert(
                    line=line_name,
                    severity="warning",
                    message=msg[:200],
                    source="IDFM",
                ))

    except Exception as e:
        print(f"[transport/idfm] Erreur : {e}")

    return alerts


# ── Point d'entrée public ─────────────────────────────────────────────────────

async def fetch_transport_alerts() -> list[TransportAlert]:
    """Agrège les alertes de toutes les sources configurées."""
    if not config.has_transport():
        print("[transport] Aucune clé API transport configurée, module désactivé.")
        return []

    alerts: list[TransportAlert] = []

    if config.idfm_api_key:
        alerts.extend(await _fetch_idfm_disruptions())
    elif config.sncf_api_key:
        for line in config.transport_lines:
            alerts.extend(await _fetch_sncf_disruptions(line))

    # Dédupliquer par message
    seen = set()
    unique = []
    for a in alerts:
        key = (a.line, a.message[:50])
        if key not in seen:
            seen.add(key)
            unique.append(a)

    return unique
