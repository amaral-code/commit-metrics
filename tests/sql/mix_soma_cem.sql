-- As participações somam 100% (com tolerância de arredondamento) e não há linguagem repetida.
select 'soma' as regra
where (select count(*) from mart_language_mix) > 0
  and abs((select sum(share_pct) from mart_language_mix) - 100) > 0.5
union all
select 'repetida' from mart_language_mix group by language having count(*) > 1
