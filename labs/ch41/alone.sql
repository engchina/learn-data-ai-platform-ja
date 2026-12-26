-- 列を組み合わせると、一人だけに決まる利用者の数。粗くする前と後
WITH people AS (
  SELECT prefecture, birth_year, registered_on,
    birth_year - birth_year % 10 AS decade, year(registered_on) AS joined
  FROM internal.users)
SELECT 'そのまま' AS shape, count(*) AS groups, count_if(n = 1) AS alone, min(n) AS smallest FROM (
  SELECT count(*) AS n FROM people GROUP BY prefecture, birth_year, registered_on)
UNION ALL
SELECT '粗くした後', count(*), count_if(n = 1), min(n) FROM (
  SELECT count(*) AS n FROM people GROUP BY prefecture, decade, joined)
