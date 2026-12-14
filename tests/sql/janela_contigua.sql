-- A espinha começa numa segunda, termina em as_of, e não tem buraco nem dia repetido.
select 'inicio' as regra
where isodow((select min(day) from mart_daily)) <> 1
union all
select 'fim' where (select max(day) from mart_daily) <> getvariable('as_of')
union all
select 'buraco ou repetido'
where (select count(*) from mart_daily) <> (select max(day) - min(day) + 1 from mart_daily)
   or (select count(distinct day) from mart_daily) <> (select count(*) from mart_daily)
