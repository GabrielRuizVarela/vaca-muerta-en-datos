-- Conteos por etapa de BC (fase 1). Solo CUENTA filas, pozos, pads e hijos: no arma eventos ni calcula brecha, indice o caudal.
-- Parametros: {formaciones}.
create or replace table mart_co_conciliacion (orden integer, clave varchar, valor bigint);
insert into mart_co_conciliacion select 10, 'prod_filas_fuente', count(*) from stg_bc_produccion;
insert into mart_co_conciliacion select 11, 'prod_filas_montney_doig', count(*) from stg_bc_produccion where formacion in {formaciones};
insert into mart_co_conciliacion select 12, 'prod_pozo_mes', count(*) from fct_produccion;
insert into mart_co_conciliacion select 13, 'prod_pozos', count(distinct pozo_id) from fct_produccion;
insert into mart_co_conciliacion select 14, 'prod_pozos_con_liquido', count(*) from dim_pozo where primer_mes_petroleo is not null;
insert into mart_co_conciliacion select 20, 'pozos_archivo', count(*) from stg_bc_pozos;
insert into mart_co_conciliacion select 21, 'pozos_archivo_con_coordenadas', count(*) from stg_bc_pozos where lat is not null and lon is not null;
insert into mart_co_conciliacion select 22, 'pozos_prod_con_coordenadas', count(*) from dim_pozo where con_produccion and lat is not null;
insert into mart_co_conciliacion select 23, 'pozos_con_relevamiento', count(*) from bc_rama;
insert into mart_co_conciliacion select 24, 'pozos_horizontales', count(*) from dim_pozo where horizontal;
insert into mart_co_conciliacion select 25, 'pozos_prod_horizontales', count(*) from dim_pozo where con_produccion and horizontal;
insert into mart_co_conciliacion select 26, 'pads_prod_horizontales', count(distinct p.pad_id) from co_pozo_pad p join dim_pozo d using (pozo_id)
    where d.con_produccion and d.horizontal;
insert into mart_co_conciliacion select 27, 'pozos_prod_horizontales_en_pads_de_2_o_mas', count(*) from (
    select p.pad_id, count(*) over (partition by p.pad_id) as n from co_pozo_pad p join dim_pozo d using (pozo_id)
    where d.con_produccion and d.horizontal) where n >= 2;
insert into mart_co_conciliacion select 28, 'pozos_prod_horizontales_en_pads_de_3_o_mas', count(*) from (
    select p.pad_id, count(*) over (partition by p.pad_id) as n from co_pozo_pad p join dim_pozo d using (pozo_id)
    where d.con_produccion and d.horizontal) where n >= 3;
insert into mart_co_conciliacion select 30, 'frac_etapas', count(*) from stg_bc_frac;
insert into mart_co_conciliacion select 31, 'frac_etapas_sin_fecha', count(*) from stg_bc_frac where fecha is null;
insert into mart_co_conciliacion select 32, 'frac_pozos', count(*) from co_hijo;
insert into mart_co_conciliacion select 33, 'frac_en_ventana', count(*) from co_hijo where en_ventana;
insert into mart_co_conciliacion select 34, 'frac_ventana_con_coordenadas_horizontales', count(*) from co_hijo
    where en_ventana and con_coordenadas and horizontal;
insert into mart_co_conciliacion select 35, 'frac_ventana_fecha_dudosa', count(*) from co_hijo
    where en_ventana and con_coordenadas and horizontal and fecha_dudosa;
insert into mart_co_conciliacion select 36, 'hijos', count(*) from co_hijo where hijo;
insert into mart_co_conciliacion select 37, 'hijos_sin_liquido', count(*) from co_hijo where hijo and primer_mes_petroleo is null;
