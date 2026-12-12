"""Nettoie les GPX (Open GPX Tracker iPhone / Garmin Connect) et demande la meteo.

Usage (depuis n'importe ou) :
    python3 src/clean_gpx.py                 # data/raw -> data/clean + data/manual.csv
    python3 src/clean_gpx.py --vmax 5        # change le seuil de vitesse aberrante
    python3 src/clean_gpx.py --sans-saisie   # ne pose pas les questions meteo

Regle : une seule randonnee par jour, donc id = date locale (AAAA-MM-JJ).
Fichier optionnel (non publie) : home.json a la racine -> {"lat": 46.0, "lon": 7.0}
"""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
TZ = "Europe/Zurich"
VPAUSE = 0.2          # m/s : en dessous, le point est considere a l'arret
LISSAGE = 9           # fenetre de la mediane glissante sur l'altitude
SEUIL_DENIVELE = 2    # m : variation minimale comptee
RAYON_DOMICILE = 500  # m : points supprimes autour du domicile
PAS_POINTS = 3        # on garde 1 point sur 3 pour points.csv
METEOS = {"1": "soleil", "2": "nuageux", "3": "pluie"}
COMPAGNIES = {"1": "seul", "2": "accompagne"}
NS = {"g": "http://www.topografix.com/GPX/1/1",
      "t": "http://www.garmin.com/xmlschemas/TrackPointExtension/v1"}


def haversine(lat1, lon1, lat2, lon2):
    p = np.pi / 180
    a = (np.sin((lat2 - lat1) * p / 2) ** 2
         + np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2)
    return 2 * 6371000 * np.arcsin(np.sqrt(a))


def lire(fichier):
    racine = ET.parse(fichier).getroot()
    source = "garmin" if "Garmin" in (racine.get("creator") or "") else "iphone"
    lignes = []
    for p in racine.iterfind(".//g:trkpt", NS):
        def val(chemin):
            e = p.find(chemin, NS)
            return float(e.text) if e is not None and e.text else np.nan
        lignes.append(dict(lat=float(p.get("lat")), lon=float(p.get("lon")),
                           ele=val("g:ele"), t=p.find("g:time", NS).text,
                           hr=val(".//t:hr")))
    df = pd.DataFrame(lignes)
    df["t"] = pd.to_datetime(df["t"], utc=True)
    return df.drop_duplicates("t").sort_values("t").reset_index(drop=True), source


def nettoyer(df, vmax):
    n_brut = len(df)
    for _ in range(5):
        dt = df["t"].diff().dt.total_seconds()
        d = haversine(df.lat.shift(), df.lon.shift(), df.lat, df.lon)
        mauvais = (d / dt) > vmax
        if not mauvais.any():
            break
        df = df[~mauvais].reset_index(drop=True)
    df["ele_lisse"] = df["ele"].rolling(LISSAGE, center=True, min_periods=1).median()
    df["dt"] = df["t"].diff().dt.total_seconds().fillna(0)
    df["d"] = haversine(df.lat.shift(), df.lon.shift(), df.lat, df.lon).fillna(0)
    df["v"] = (df["d"] / df["dt"]).replace([np.inf], np.nan).fillna(0)
    df["en_mouvement"] = df["v"] >= VPAUSE
    df["d_utile"] = df["d"].where(df["en_mouvement"], 0)
    df["t_local"] = df["t"].dt.tz_convert(TZ)
    return df, n_brut, n_brut - len(df)


def denivele(ele):
    pos = neg = 0.0
    ref = ele.iloc[0]
    for e in ele:
        if e - ref >= SEUIL_DENIVELE:
            pos += e - ref
            ref = e
        elif ref - e >= SEUIL_DENIVELE:
            neg += ref - e
            ref = e
    return pos, neg


def couper_domicile(df, home):
    if home is None:
        return df, 0
    garde = haversine(home[0], home[1], df.lat, df.lon) > RAYON_DOMICILE
    return df[garde].reset_index(drop=True), int((~garde).sum())


def resume(pub, complet, source, fichier, n_brut, n_ab, n_dom):
    pos, neg = denivele(complet["ele_lisse"])
    mouv = complet.loc[complet["en_mouvement"], "dt"].clip(upper=60).sum()
    debut, fin = complet["t"].iloc[0], complet["t"].iloc[-1]
    return dict(
        id=complet["t_local"].iloc[0].date().isoformat(),
        fichier=fichier, source=source,
        heure_depart=complet["t_local"].iloc[0].strftime("%H:%M"),
        distance_km=round(complet["d_utile"].sum() / 1000, 2),
        denivele_pos_m=round(pos), denivele_neg_m=round(neg),
        alt_min_m=round(complet["ele_lisse"].min()),
        alt_max_m=round(complet["ele_lisse"].max()),
        duree_totale_h=round((fin - debut).total_seconds() / 3600, 2),
        duree_mouvement_h=round(mouv / 3600, 2),
        points_total=n_brut, points_aberrants=n_ab, points_domicile_retires=n_dom)


def demander(texte, valides=None, cast=None):
    """Pose une question ; vide = passer. Ctrl+D / Ctrl+C geres par l'appelant."""
    while True:
        rep = input(texte).strip().lower().replace(",", ".")
        if rep == "":
            return None
        if valides is not None:
            if rep in valides:
                return valides[rep]
        elif cast is not None:
            try:
                return cast(rep)
            except ValueError:
                pass
        print("  Reponse non valide, reessaie (ou Entree pour passer).")


def saisie_manuelle(resumes, chemin):
    colonnes = ["id", "meteo", "temperature_c", "compagnie"]
    existant = pd.read_csv(chemin) if chemin.exists() else pd.DataFrame(columns=colonnes)
    deja = set(existant["id"].astype(str))
    lignes = existant.to_dict("records")
    a_faire = [r for r in resumes if r["id"] not in deja]
    if not a_faire:
        print("\nmanual.csv est deja complet.")
        return
    print(f"\n--- Saisie manuelle : {len(a_faire)} randonnee(s) a renseigner ---")
    print("(Entree = passer, Ctrl+C = arreter ; ce qui est saisi est deja sauvegarde)\n")
    try:
        for r in a_faire:
            print(f"{r['id']}  |  {r['fichier']}  |  depart {r['heure_depart']}, "
                  f"{r['distance_km']} km, {r['denivele_pos_m']} m D+")
            meteo = demander("  Meteo [1 soleil / 2 nuageux / 3 pluie] : ", METEOS)
            temp = demander("  Temperature approximative en degres C : ", cast=float)
            comp = demander("  Avec qui [1 seul / 2 accompagne] : ", COMPAGNIES)
            lignes.append(dict(id=r["id"], meteo=meteo, temperature_c=temp, compagnie=comp))
            pd.DataFrame(lignes, columns=colonnes).to_csv(chemin, index=False)
    except (KeyboardInterrupt, EOFError):
        print("\nSaisie interrompue : relance le script pour continuer.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entree", nargs="?", default=RACINE / "data" / "raw")
    ap.add_argument("sortie", nargs="?", default=RACINE / "data" / "clean")
    ap.add_argument("--vmax", type=float, default=3.5, help="vitesse aberrante en m/s")
    ap.add_argument("--sans-saisie", action="store_true")
    a = ap.parse_args()

    entree, sortie = Path(a.entree), Path(a.sortie)
    fichiers = sorted(entree.glob("*.gpx")) + sorted(entree.glob("*.GPX"))
    if not fichiers:
        sys.exit(f"Aucun fichier .gpx trouve dans {entree.resolve()}")

    home = None
    cfg = RACINE / "home.json"
    if cfg.exists():
        h = json.loads(cfg.read_text())
        home = (h["lat"], h["lon"])
    else:
        print("Attention : home.json absent, aucun point autour du domicile n'est retire.")

    resumes, points = [], []
    for f in fichiers:
        df, source = lire(f)
        complet, n_brut, n_ab = nettoyer(df, a.vmax)
        pub, n_dom = couper_domicile(complet, home)
        r = resume(pub, complet, source, f.stem, n_brut, n_ab, n_dom)
        resumes.append(r)
        p = pub.iloc[::PAS_POINTS][["t_local", "lat", "lon", "ele_lisse", "v", "en_mouvement"]].copy()
        p.insert(0, "id", r["id"])
        p["lat"], p["lon"] = p["lat"].round(5), p["lon"].round(5)
        p["ele_lisse"], p["v"] = p["ele_lisse"].round(1), p["v"].round(2)
        points.append(p)

    ids = [r["id"] for r in resumes]
    doublons = sorted({i for i in ids if ids.count(i) > 1})
    if doublons:
        sys.exit(f"Plusieurs fichiers le meme jour ({', '.join(doublons)}) : "
                 "l'id = date ne peut pas fonctionner.")

    sortie.mkdir(parents=True, exist_ok=True)
    res = pd.DataFrame(resumes).sort_values("id")
    res.to_csv(sortie / "randonnees.csv", index=False)
    pd.concat(points).to_csv(sortie / "points.csv", index=False)
    print(f"{len(res)} randonnees ecrites dans {sortie.resolve()}")
    print(res[["id", "source", "distance_km", "denivele_pos_m", "points_aberrants",
               "points_total", "points_domicile_retires"]].to_string(index=False))

    if not a.sans_saisie:
        saisie_manuelle(res.to_dict("records"), RACINE / "data" / "manual.csv")


if __name__ == "__main__":
    main()
