-- Check which urls have 3 or more questions

SELECT url, COUNT(*)
FROM questions
JOIN sources
    ON sources.id = questions.source_id
GROUP BY url
HAVING COUNT(*) >= 3