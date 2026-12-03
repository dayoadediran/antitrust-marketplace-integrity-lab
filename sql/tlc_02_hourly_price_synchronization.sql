-- tlc_02_hourly_price_synchronization.sql
-- Builds an hour-by-hour Uber vs Lyft pricing and take-rate panel across January 2025 (Manhattan CBD
-- vs Outer Boroughs) to measure parallel surge pricing and feed Bayesian Online Changepoint Detection.

WITH jan25 AS (
    SELECT
        DATE_TRUNC('hour', pickup_datetime) AS pickup_hour,
        CASE hvfhs_license_num WHEN 'HV0003' THEN 'Uber' ELSE 'Lyft' END AS platform,
        CASE WHEN z.Borough = 'Manhattan' THEN 'Manhattan' ELSE 'Outer_Boroughs' END AS zone_group,
        base_passenger_fare,
        base_passenger_fare + tolls + bcf + sales_tax + congestion_surcharge + airport_fee + COALESCE(cbd_congestion_fee, 0.0) AS total_rider_cost,
        COALESCE(cbd_congestion_fee, 0.0) AS cbd_fee,
        driver_pay,
        trip_miles
    FROM tlc_2025 t
    LEFT JOIN taxi_zones z ON t.PULocationID = z.LocationID
    WHERE hvfhs_license_num IN ('HV0003', 'HV0005')
      AND pickup_datetime >= TIMESTAMP '2025-01-01 00:00:00'
      AND pickup_datetime < TIMESTAMP '2025-02-01 00:00:00'
      AND base_passenger_fare BETWEEN 3.0 AND 300.0
      AND driver_pay BETWEEN 1.0 AND 250.0
      AND trip_miles BETWEEN 0.5 AND 60.0
),
hourly AS (
    SELECT
        pickup_hour,
        zone_group,
        AVG(CASE WHEN platform = 'Uber' THEN base_passenger_fare / trip_miles END) AS uber_fare_per_mile,
        AVG(CASE WHEN platform = 'Lyft' THEN base_passenger_fare / trip_miles END) AS lyft_fare_per_mile,
        AVG(CASE WHEN platform = 'Uber' THEN total_rider_cost END) AS uber_total_cost,
        AVG(CASE WHEN platform = 'Lyft' THEN total_rider_cost END) AS lyft_total_cost,
        AVG(CASE WHEN platform = 'Uber' THEN (base_passenger_fare - driver_pay) / base_passenger_fare END) AS uber_take_rate,
        AVG(CASE WHEN platform = 'Lyft' THEN (base_passenger_fare - driver_pay) / base_passenger_fare END) AS lyft_take_rate,
        AVG(cbd_fee) AS avg_cbd_fee,
        COUNT(*) AS trips_in_hour
    FROM jan25
    GROUP BY pickup_hour, zone_group
)
SELECT
    pickup_hour,
    zone_group,
    trips_in_hour,
    ROUND(uber_fare_per_mile, 4) AS uber_fare_per_mile,
    ROUND(lyft_fare_per_mile, 4) AS lyft_fare_per_mile,
    ROUND(uber_total_cost, 3) AS uber_total_cost,
    ROUND(lyft_total_cost, 3) AS lyft_total_cost,
    ROUND(100.0 * uber_take_rate, 3) AS uber_take_rate_pct,
    ROUND(100.0 * lyft_take_rate, 3) AS lyft_take_rate_pct,
    ROUND(avg_cbd_fee, 3) AS avg_cbd_fee
FROM hourly
WHERE uber_fare_per_mile IS NOT NULL AND lyft_fare_per_mile IS NOT NULL
ORDER BY zone_group, pickup_hour;
