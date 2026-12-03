-- Checks which sources have no hard questions

SELECT DISTINCT url
FROM sources
LEFT JOIN questions
    ON sources.id = questions.source_id
    AND difficulty = 'hard'
WHERE question IS NULL
