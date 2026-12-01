-- Checks how many hard questions per site

SELECT site, COUNT(*) as hard_questions
FROM sources
JOIN questions
    ON sources.id = questions.source_id
WHERE difficulty = 'hard'
GROUP BY site