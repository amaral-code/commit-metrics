-- Sequências não se sobrepõem nem se encostam (encostadas deveriam ser uma só), e o
-- comprimento é o número de dias do intervalo.
select start_day, end_day
from (
    select start_day, end_day, length_days, lead(start_day) over (order by start_day) as proxima
    from mart_streaks
)
where proxima <= end_day + 1 or length_days <> end_day - start_day + 1
