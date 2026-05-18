CREATE SCHEMA IF NOT EXISTS goodair;
CREATE TABLE IF NOT EXISTS goodair.dim_city (
    city_id serial4 NOT NULL,
    nom_ville varchar(100) NOT NULL,
    pays_code varchar(2) NOT NULL DEFAULT 'FR',
    latitude numeric(9,6),
    longitude numeric(9,6),
    waqi_city_name varchar(255),
    ow_city_name varchar(255),
    date_creation timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT dim_city_pkey PRIMARY KEY (city_id),
    CONSTRAINT uq_dim_city_nom_pays UNIQUE (nom_ville, pays_code)
);
CREATE TABLE IF NOT EXISTS goodair.air_quality_current (
    id serial4 NOT NULL,
    city_id int4 NOT NULL,
    measured_at timestamptz NOT NULL,
    fetched_at_utc timestamptz NOT NULL,
    aqi_global int4,
    polluant_dominant varchar(20),
    monoxyde_de_carbone numeric(10,2),
    dioxyde_d_azote numeric(10,2),
    ozone numeric(10,2),
    dioxyde_de_soufre numeric(10,2),
    particules numeric(10,2),
    particules_fines numeric(10,2),
    humidite numeric(10,2),
    temperature numeric(10,2),
    pression numeric(10,2),
    vitesse_vent numeric(10,2),
    epoch_value int8,
    source_system varchar(50) DEFAULT 'WAQI',
    date_insertion timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT air_quality_current_pkey PRIMARY KEY (id),
    CONSTRAINT air_quality_current_city_id_fkey
        FOREIGN KEY (city_id)
        REFERENCES goodair.dim_city(city_id)
);
CREATE INDEX IF NOT EXISTS idx_air_quality_current_city_time
ON goodair.air_quality_current (city_id, measured_at);
CREATE TABLE IF NOT EXISTS goodair.air_quality_forecast (
    id serial4 NOT NULL,
    city_id int4 NOT NULL,
    date_prevision date NOT NULL,
    type_polluant varchar(10) NOT NULL,
    valeur_min numeric(10,2),
    valeur_moyenne numeric(10,2),
    valeur_max numeric(10,2),
    fetched_at_utc timestamptz NOT NULL,
    source_system varchar(50) DEFAULT 'WAQI',
    date_insertion timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT air_quality_forecast_pkey PRIMARY KEY (id),
    CONSTRAINT air_quality_forecast_city_id_fkey
        FOREIGN KEY (city_id)
        REFERENCES goodair.dim_city(city_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_air_quality_forecast_city_pollutant_date_fetch
ON goodair.air_quality_forecast (city_id, type_polluant, date_prevision, fetched_at_utc);
CREATE TABLE IF NOT EXISTS goodair.weather_current (
    id serial4 NOT NULL,
    city_id int4 NOT NULL,
    measured_at timestamptz NOT NULL,
    fetched_at_utc timestamptz NOT NULL,
    temperature numeric(10,2),
    temperature_ressentie numeric(10,2),
    temperature_min numeric(10,2),
    temperature_max numeric(10,2),
    pression numeric(10,2),
    pression_niveau_mer numeric(10,2),
    pression_niveau_sol numeric(10,2),
    humidite numeric(10,2),
    vitesse_vent numeric(10,2),
    direction_vent_deg numeric(10,2),
    rafale_vent numeric(10,2),
    couverture_nuageuse numeric(10,2),
    code_meteo int4,
    temps_principal varchar(50),
    description_meteo varchar(255),
    icone_meteo varchar(10),
    timezone_offset_seconds int4,
    id_station_ow int8,
    nom_ville_ow varchar(255),
    source_system varchar(50) DEFAULT 'OPENWEATHER',
    date_insertion timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT weather_current_pkey PRIMARY KEY (id),
    CONSTRAINT weather_current_city_id_fkey
        FOREIGN KEY (city_id)
        REFERENCES goodair.dim_city(city_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_weather_current_city_fetch
ON goodair.weather_current (city_id, fetched_at_utc);

SELECT
    type_polluant,
    COUNT(*) AS nb_lignes
FROM goodair.air_quality_forecast   
GROUP BY type_polluant
ORDER BY nb_lignes DESC;


-- Exemple de résultat :§/§M
