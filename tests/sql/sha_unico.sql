-- Dedup do staging: um commit por sha.
select sha, count(*) as n
from stg_commits
group by sha
having count(*) > 1
