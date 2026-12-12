"""Charge les CSV propres dans DuckDB et verifie leur coherence.

Usage : python3 src/build_db.py        -> cree data/randos.duckdb
"""
import sys
from pathlib import Path

import duckdb

RACINE = Path(__file__).resolve().parent.parent
CLEAN = RACINE / "data" / "clean"
MANUAL = RACINE / "data" / "manual.csv"
DB = RACINE / "data" / "randos.duckdb"
SQL = RACINE / "sql"


def main():
    for f in (CLEAN / "randonnees.csv", CLEAN / "points.csv", MANUAL):
        if not f.exists():
            sys.exit(f"Fichier manquant : {f}  (lance d'abord clean_gpx.py)")

    DB.unlink(missing_ok=True)
    con = duckdb.connect(str(DB))
    con.execute((SQL / "schema.sql").read_text())

    con.execute(f"INSERT INTO randonnees SELECT * FROM read_csv('{CLEAN / 'randonnees.csv'}', header=true)")
    con.execute(f"INSERT INTO conditions SELECT * FROM read_csv('{MANUAL}', header=true)")
    con.execute(f"""INSERT INTO points
        SELECT id, CAST(t_local AS TIMESTAMPTZ), lat, lon, ele_lisse, v, en_mouvement
        FROM read_csv('{CLEAN / 'points.csv'}', header=true)""")

    n = {t: con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
         for t in ("randonnees", "conditions", "points")}
    print("Lignes chargees :", n)

    sans_cond = con.execute("""SELECT r.id FROM randonnees r
        LEFT JOIN conditions c USING (id)
        WHERE c.meteo IS NULL OR c.temperature_c IS NULL OR c.compagnie IS NULL
        ORDER BY r.id""").fetchall()
    orphelins = con.execute("""SELECT c.id FROM conditions c
        LEFT JOIN randonnees r USING (id) WHERE r.id IS NULL""").fetchall()
    if sans_cond:
        print("A completer dans manual.csv :", [str(i[0]) for i in sans_cond])
    if orphelins:
        print("Dans manual.csv mais sans GPX :", [str(i[0]) for i in orphelins])
    if not sans_cond and not orphelins:
        print("Controle OK : chaque randonnee a ses conditions.")
    con.close()
    print("Base ecrite :", DB)


if __name__ == "__main__":
    main()
