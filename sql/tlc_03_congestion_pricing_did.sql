-- tlc_03_congestion_pricing_did.sql
-- Real Causal Difference-in-Differences (DiD) and 2024 Placebo DiD on the Jan 5, 2025
-- NYC Congestion Relief Zone toll launch ($1.50 fee on app rides in Manhattan south of 60th St).
--
-- Treated group: Manhattan pickups/dropoffs inside the Congestion Relief Zone (zones where >50% of
-- post-Jan-5 trips paid the $1.50 CBD fee).
-- Control group: Outer-borough non-CBD trips (Brooklyn, Queens, Bronx with $0 CBD fee).
-- Compares Pre (Jan 1-4) vs Post (Jan 6-31) in 2025 (real shock) AND in 2024 (placebo check!).

WITH cbd_zones AS (
    -- Data-driven exact identification of Congestion Relief Zone LocationIDs from post-Jan-5 2025 filings
    SELECT PULocationID AS loc_id
    FROM tlc_2025
    WHERE pickup_datetime >= TIMESTAMP '2025-01-06 00:00:00'
    GROUP BY PULocationID
    HAVING AVG(CASE WHEN COALESCE(cbd_congestion_fee, 0.0) > 0 THEN 1.0 ELSE 0.0 END) > 0.70
),
outer_control_zones AS (
    SELECT PULocationID AS loc_id
    FROM tlc_2025
    WHERE pickup_datetime >= TIMESTAMP '2025-01-06 00:00:00'
    GROUP BY PULocationID
    HAVING AVG(CASE WHEN COALESCE(cbd_congestion_fee, 0.0) > 0 THEN 1.0 ELSE 0.0 END) < 0.08
),
combined AS (
    SELECT
        2025 AS study_year,
        CASE
            WHEN pickup_datetime >= TIMESTAMP '2025-01-01 00:00:00' AND pickup_datetime < TIMESTAMP '2025-01-05 00:00:00' THEN '0_Pre_Jan1_4'
            WHEN pickup_datetime >= TIMESTAMP '2025-01-06 00:00:00' AND pickup_datetime < TIMESTAMP '2025-02-01 00:00:00' THEN '1_Post_Jan6_31'
            ELSE NULL
        END AS period,
        CASE
            WHEN PULocationID IN (SELECT loc_id FROM cbd_zones) THEN 'Treated_CBD'
            WHEN PULocationID IN (SELECT loc_id FROM outer_control_zones)
             AND DOLocationID IN (SELECT loc_id FROM outer_control_zones) THEN 'Control_Outer_NonCBD'
            ELSE NULL
        END AS group_name,
        base_passenger_fare,
        base_passenger_fare + tolls + bcf + sales_tax + congestion_surcharge + airport_fee + COALESCE(cbd_congestion_fee, 0.0) AS total_rider_cost,
        COALESCE(cbd_congestion_fee, 0.0) AS cbd_fee,
        driver_pay,
        trip_miles,
        trip_time
    FROM tlc_2025
    WHERE hvfhs_license_num IN ('HV0003', 'HV0005')
      AND base_passenger_fare BETWEEN 3.0 AND 200.0
      AND driver_pay BETWEEN 1.0 AND 180.0
      AND trip_miles BETWEEN 0.5 AND 30.0
      AND trip_time BETWEEN 120 AND 5400

    UNION ALL

    SELECT
        2024 AS study_year,
        CASE
            WHEN pickup_datetime >= TIMESTAMP '2024-01-01 00:00:00' AND pickup_datetime < TIMESTAMP '2024-01-05 00:00:00' THEN '0_Pre_Jan1_4'
            WHEN pickup_datetime >= TIMESTAMP '2024-01-06 00:00:00' AND pickup_datetime < TIMESTAMP '2024-02-01 00:00:00' THEN '1_Post_Jan6_31'
            ELSE NULL
        END AS period,
        CASE
            WHEN PULocationID IN (SELECT loc_id FROM cbd_zones) THEN 'Treated_CBD'
            WHEN PULocationID IN (SELECT loc_id FROM outer_control_zones)
             AND DOLocationID IN (SELECT loc_id FROM outer_control_zones) THEN 'Control_Outer_NonCBD'
            ELSE NULL
        END AS group_name,
        base_passenger_fare,
        base_passenger_fare + tolls + bcf + sales_tax + congestion_surcharge + airport_fee AS total_rider_cost,
        0.0 AS cbd_fee,
        driver_pay,
        trip_miles,
        trip_time
    FROM tlc_2024
    WHERE hvfhs_license_num IN ('HV0003', 'HV0005')
      AND base_passenger_fare BETWEEN 3.0 AND 200.0
      AND driver_pay BETWEEN 1.0 AND 180.0
      AND trip_miles BETWEEN 0.5 AND 30.0
      AND trip_time BETWEEN 120 AND 5400
)
SELECT
    study_year,
    group_name,
    period,
    COUNT(*) AS n_trips,
    ROUND(AVG(cbd_fee), 4) AS avg_cbd_fee_usd,
    ROUND(AVG(base_passenger_fare), 4) AS avg_base_fare_usd,
    ROUND(AVG(total_rider_cost), 4) AS avg_total_rider_cost_usd,
    ROUND(AVG(driver_pay), 4) AS avg_driver_pay_usd,
    ROUND(100.0 * AVG((base_passenger_fare - driver_pay) / base_passenger_fare), 3) AS avg_take_rate_pct,
    ROUND(AVG(trip_miles), 3) AS avg_trip_miles,
    ROUND(AVG(trip_time) / 60.0, 2) AS avg_trip_minutes
FROM combined
WHERE period IS NOT NULL AND group_name IS NOT NULL
GROUP BY study_year, group_name, period
ORDER BY study_year, group_name, period;
