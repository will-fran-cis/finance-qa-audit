-- What was the average USD/CAD rate each year

SELECT SUBSTR(date, 1, 4) AS year, ROUND(AVG(value), 4) AS average_rate
FROM rates
WHERE series = 'FXUSDCAD'
GROUP BY year
