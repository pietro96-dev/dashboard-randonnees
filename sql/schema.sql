-- Schema de la base randos.duckdb
CREATE TABLE randonnees (
    id                      DATE PRIMARY KEY,   -- une randonnee par jour
    fichier                 VARCHAR,
    source                  VARCHAR CHECK (source IN ('iphone', 'garmin')),
    heure_depart            VARCHAR,
    distance_km             DOUBLE CHECK (distance_km > 0),
    denivele_pos_m          INTEGER,
    denivele_neg_m          INTEGER,
    alt_min_m               INTEGER,
    alt_max_m               INTEGER,
    duree_totale_h          DOUBLE,
    duree_mouvement_h       DOUBLE,
    points_total            INTEGER,
    points_aberrants        INTEGER,
    points_domicile_retires INTEGER
);

CREATE TABLE conditions (                       -- saisies a la main
    id            DATE PRIMARY KEY,
    meteo         VARCHAR CHECK (meteo IN ('soleil', 'nuageux', 'pluie')),
    temperature_c DOUBLE,
    compagnie     VARCHAR CHECK (compagnie IN ('seul', 'accompagne'))
);

CREATE TABLE points (
    id           DATE,
    t_local      TIMESTAMPTZ,
    lat          DOUBLE,
    lon          DOUBLE,
    ele_lisse    DOUBLE,
    v            DOUBLE,                        -- vitesse m/s
    en_mouvement BOOLEAN
);

-- Vue de travail : une ligne par sortie avec ses conditions et des mesures derivees
CREATE VIEW sorties AS
SELECT
    r.*,
    c.meteo, c.temperature_c, c.compagnie,
    strftime(r.id, '%Y-%m')                              AS mois,
    dayname(r.id)                                        AS jour_semaine,
    round(r.distance_km / r.duree_mouvement_h, 2)        AS vitesse_moy_kmh,
    round(r.denivele_pos_m / r.duree_mouvement_h, 0)     AS montee_m_par_h,
    round(r.duree_mouvement_h / r.duree_totale_h, 2)     AS part_en_mouvement
FROM randonnees r
LEFT JOIN conditions c USING (id);
