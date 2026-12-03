-- tlc_01_duopoly_hhi_and_takerate.sql
-- Out-of-core DuckDB aggregation across ALL ~40 MILLION real NYC Uber and Lyft trips (Jan 2024 vs Jan 2025).
-- Computes platform market shares, HHI market concentration (DOJ/FTC threshold = 1,800),
-- average rider fare, driver pay, platform take-rate, and driver hourly earnings.

WITH trips AS (
    SELECT
        2024 AS trip_year,
        CASE hvfhs_license_num
            WHEN 'HV0003' THEN 'Uber'
            WHEN 'HV0005' THEN 'Lyft'
            ELSE 'Other'
        END AS platform,
        trip_miles,
        trip_time,
        base_passenger_fare,
        tolls + bcf + sales_tax + congestion_surcharge + airport_fee AS reg_fees,
        0.0 AS cbd_fee,
        driver_pay,
        tips
    FROM tlc_2024
    WHERE base_passenger_fare BETWEEN 3.0 AND 300.0
      AND driver_pay BETWEEN 1.0 AND 250.0
      AND trip_miles BETWEEN 0.2 AND 80.0
      AND trip_time BETWEEN 60 AND 7200

    UNION ALL

    SELECT
        2025 AS trip_year,
        CASE hvfhs_license_num
            WHEN 'HV0003' THEN 'Uber'
            WHEN 'HV0005' THEN 'Lyft'
            ELSE 'Other'
        END AS platform,
        trip_miles,
        trip_time,
        base_passenger_fare,
        tolls + bcf + sales_tax + congestion_surcharge + airport_fee AS reg_fees,
        COALESCE(cbd_congestion_fee, 0.0) AS cbd_fee,
        driver_pay,
        tips
    FROM tlc_2025
    WHERE base_passenger_fare BETWEEN 3.0 AND 300.0
      AND driver_pay BETWEEN 1.0 AND 250.0
      AND trip_miles BETWEEN 0.2 AND 80.0
      AND trip_time BETWEEN 60 AND 7200
),
plat_agg AS (
    SELECT
        trip_year,
        platform,
        COUNT(*) AS total_trips,
        SUM(base_passenger_fare + reg_fees + cbd_fee) / 1e6 AS total_rider_spend_mm,
        AVG(base_passenger_fare) AS avg_base_fare_usd,
        AVG(base_passenger_fare + reg_fees + cbd_fee) AS avg_total_rider_cost_usd,
        AVG(driver_pay) AS avg_driver_pay_usd,
        AVG((base_passenger_fare - driver_pay) / NULLIF(base_passenger_fare, 0)) AS avg_take_rate,
        AVG(base_passenger_fare / NULLIF(trip_miles, 0)) AS avg_fare_per_mile,
        SUM(driver_pay) / NULLIF(SUM(trip_time) / 3600.0, 0) AS driver_pay_per_active_hr
    FROM trips
    WHERE platform IN ('Uber', 'Lyft')
    GROUP BY trip_year, platform
),
yr_tot AS (
    SELECT trip_year, SUM(total_trips) AS yr_trips
    FROM plat_agg
    GROUP BY trip_year
),
shares AS (
    SELECT
        p.*,
        100.0 * p.total_trips / y.yr_trips AS market_share_pct
    FROM plat_agg p
    JOIN yr_tot y ON p.trip_year = y.trip_year
),
hhi_tbl AS (
    SELECT trip_year, ROUND(SUM(market_share_pct * market_share_pct), 0) AS market_hhi
    FROM shares
    GROUP BY trip_year
)
SELECT
    s.trip_year,
    s.platform,
    s.total_trips,
    ROUND(s.market_share_pct, 2) AS market_share_pct,
    h.market_hhi,
    ROUND(s.total_rider_spend_mm, 1) AS total_rider_spend_mm,
    ROUND(s.avg_base_fare_usd, 2) AS avg_base_fare_usd,
    ROUND(s.avg_total_rider_cost_usd, 2) AS avg_total_rider_cost_usd,
    ROUND(s.avg_driver_pay_usd, 2) AS avg_driver_pay_usd,
    ROUND(100.0 * s.avg_take_rate, 2) AS avg_take_rate_pct,
    ROUND(s.avg_fare_per_mile, 2) AS avg_fare_per_mile_usd,
    ROUND(s.driver_pay_per_active_hr, 2) AS driver_pay_per_active_hr_usd
FROM shares s
JOIN hhi_tbl h ON s.trip_year = h.trip_year
ORDER BY s.trip_year, s.total_trips DESC;
