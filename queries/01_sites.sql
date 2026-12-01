-- Checks how many sources each site has

SELECT site, COUNT()
FROM sources
GROUP BY site