--  (1).	What is the average review rating given by riders to drivers, and by drivers to riders?
SELECT
    CASE 
        WHEN u.is_driver = 0 THEN 'Rider -->  Driver'
        WHEN u.is_driver = 1 THEN 'Driver --> Rider'
    END                          AS review_direction,
    ROUND(AVG(r.rating), 2)      AS avg_rating,
    COUNT(*)                     AS total_reviews
FROM reviews AS r
JOIN users AS u ON r.reviewer_id = u.user_id
GROUP BY u.is_driver;
 


--  (2).	Which drivers have the lowest average review scores (from riders) across at least 5 reviews?

SELECT
    d.driver_id,
    u.name                          AS driver_name,
    ROUND(AVG(rv.rating), 2)        AS avg_rating,
    COUNT(rv.review_id)             AS total_reviews,
    RANK() OVER (
        ORDER BY AVG(rv.rating) ASC 
    )                               AS rating_rank
FROM reviews AS rv
JOIN users AS reviewer  ON rv.reviewer_id = reviewer.user_id
JOIN users AS u         ON rv.reviewee_id = u.user_id
JOIN drivers AS d       ON u.user_id      = d.user_id
WHERE reviewer.is_driver = 0          -- only reviews FROM riders
GROUP BY d.driver_id, u.name
HAVING COUNT(rv.review_id) >= 5       -- at least 5 reviews
ORDER BY avg_rating ASC;
 
 
 

-- (3). Do expensive trips get better reviews?
SELECT
    CASE
        WHEN t.total_fare <= 10  THEN '1. Under $10'
        WHEN t.total_fare <= 25  THEN '2. $10-$25'
        WHEN t.total_fare <= 50  THEN '3. $25-$50'
        WHEN t.total_fare <= 100 THEN '4. $50-$100'
        ELSE                          '5. Over $100'
    END                                                      AS fare_bucket,
    COUNT(DISTINCT t.trip_id)                                AS reviewed_trips,
    COUNT(r.review_id)                                       AS total_reviews,
    ROUND(AVG(r.rating), 2)                                  AS avg_rating_all,
    ROUND(AVG(CASE WHEN u.is_driver = 0 THEN r.rating END), 2) AS avg_rating_rider_to_driver,
    ROUND(AVG(CASE WHEN u.is_driver = 1 THEN r.rating END), 2) AS avg_rating_driver_to_rider
FROM trips AS t
JOIN reviews AS r ON r.trip_id = t.trip_id
JOIN users   AS u ON u.user_id = r.reviewer_id
WHERE t.status = 'completed'
GROUP BY fare_bucket
ORDER BY fare_bucket;



--  (4).	What percentage of completed trips result in a review being left — what is the review submission rate?
SELECT
    COUNT(DISTINCT t.trip_id)                        AS completed_trips,
    COUNT(DISTINCT r.trip_id)                        AS trips_with_review,
    COUNT(DISTINCT t.trip_id) - 
    COUNT(DISTINCT r.trip_id)                        AS trips_without_review,
    ROUND(
        COUNT(DISTINCT r.trip_id) * 100.0 /
        COUNT(DISTINCT t.trip_id), 2
    )                                                AS review_submission_rate_pct

FROM trips AS t
LEFT JOIN reviews AS r ON t.trip_id = r.trip_id
WHERE t.status = 'completed';

 