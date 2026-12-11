-- Nucleo de BC con los nombres y columnas del contrato de pipeline.replicacion (fct_produccion, ultimo_mes, dim_pozo,
-- co_pozo_pad, co_hijo). Reglas en pipeline/bc/__init__.py. Todo se reconstruye con create or replace.
-- Parametros: {formaciones}, {produccion_desde}, {inclinacion_min}, {rama_min_m}, {ventana_ini}, {ventana_fin},
-- {fecha_dudosa_dias}, {pad_km}, {km_por_grado}.

-- Una fila por (pozo, mes): se suman las filas Montney/Doig (terminaciones y pools); liquido = petroleo + condensado.
create or replace table fct_produccion as
select
    p.pozo_id,
    p.mes,
    any_value(w.operador)                                                       as operador,
    arg_max(p.formacion, (coalesce(p.gas_e3m3, 0), p.formacion))                as formacion,
    greatest(coalesce(sum(p.oil_m3), 0) + coalesce(sum(p.cond_m3), 0), 0)::double as petroleo_m3,
    greatest(coalesce(sum(p.gas_e3m3), 0), 0)::double                           as gas_miles_m3,
    greatest(coalesce(sum(p.agua_m3), 0), 0)::double                            as agua_m3,
    case when max(case when p.dias between 0 and 31 then p.dias end) is null then cast(null as integer)
         else least(max(case when p.dias between 0 and 31 then p.dias end), day(last_day(p.mes))) end as dias_efectivos,
    day(last_day(p.mes))                                                        as dias_mes,
    null::varchar                                                               as estado,
    null::varchar                                                               as extraccion
from stg_bc_produccion p
left join stg_bc_pozos w using (pozo_id)
where p.pozo_id is not null and p.mes is not null and p.mes >= date '{produccion_desde}' and p.formacion in {formaciones}
group by p.pozo_id, p.mes
order by p.pozo_id, p.mes;

create or replace table ultimo_mes as select max(mes) as mes from fct_produccion;

-- Largo de rama por evento de perforacion: MD maxima menos minima entre estaciones con inclinacion >= {inclinacion_min};
-- el del pozo es el maximo entre sus eventos.
create or replace table bc_rama as
select pozo_id, max(rama_m) as rama_m, count(*) as eventos
from (
    select pozo_id, evento,
           coalesce(max(md_m) filter (where inclinacion >= {inclinacion_min})
                    - min(md_m) filter (where inclinacion >= {inclinacion_min}), 0) as rama_m
    from stg_bc_relevamiento where pozo_id is not null group by pozo_id, evento
)
group by pozo_id;

create or replace table dim_pozo as
with inicio as (
    select pozo_id,
           min(mes) filter (where petroleo_m3 > 0) as primer_mes_petroleo,
           min(mes) filter (where petroleo_m3 > 0 or gas_miles_m3 > 0) as primer_mes_produccion,
           arg_max(formacion, mes) as formacion
    from fct_produccion group by pozo_id
), universo as (
    select pozo_id from stg_bc_pozos where pozo_id is not null union select pozo_id from fct_produccion
)
select
    u.pozo_id,
    w.nombre                                                    as sigla,
    w.operador,
    i.formacion,
    case when r.rama_m >= {rama_min_m} then 'HORIZONTAL' when r.pozo_id is not null then 'VERTICAL' else 'SIN_DATO' end as subtipo_recurso,
    null::varchar                                               as tipo_pozo,
    null::varchar                                               as estado,
    null::varchar                                               as yacimiento,
    coalesce(w.area, 'sin area')                                as area,
    'Columbia Britanica'                                        as provincia,
    w.lon, w.lat,
    i.primer_mes_petroleo, i.primer_mes_produccion,
    r.rama_m                                                    as rama_horizontal_m,
    coalesce(r.rama_m >= {rama_min_m}, false)                   as horizontal,
    r.pozo_id is not null                                       as con_relevamiento,
    i.primer_mes_produccion is not null and i.primer_mes_produccion = (select min(mes) from fct_produccion) as primer_petroleo_censurado,
    i.pozo_id is not null                                       as con_produccion,
    w.pozo_id is not null                                       as en_archivo_pozos
from universo u
left join stg_bc_pozos w using (pozo_id)
left join inicio i using (pozo_id)
left join bc_rama r using (pozo_id)
order by u.pozo_id;

-- Pads: componentes conexos de ubicaciones de superficie a menos de {pad_km} km (la regla de Colorado).
create or replace table co_pozo_arista as
with celda as (
    select pozo_id, lat, lon, cast(floor(lat * 1000) as bigint) as cy, cast(floor(lon * 1000) as bigint) as cx
    from dim_pozo where lat is not null and lon is not null
)
select a.pozo_id as a, b.pozo_id as b
from celda a
cross join (values (-1), (0), (1)) dy(i)
cross join (values (-1), (0), (1)) dx(j)
join celda b on b.cy = a.cy + dy.i and b.cx = a.cx + dx.j and b.pozo_id <> a.pozo_id
where {km_por_grado} * sqrt(power((a.lon - b.lon) * cos(radians(a.lat)), 2) + power(a.lat - b.lat, 2)) < {pad_km}
order by 1, 2;

create or replace table co_pozo_pad as
with recursive lab(pozo_id, etiqueta) as (
    select pozo_id, pozo_id from dim_pozo where lat is not null and lon is not null
    union
    select e.b, l.etiqueta from lab l join co_pozo_arista e on e.a = l.pozo_id
)
select pozo_id, 'p' || min(etiqueta) as pad_id from lab group by pozo_id order by pozo_id;

-- Hijo: primera etapa del pozo en el resumen de fracturas, en la ventana, con ubicacion, horizontal, con produccion Montney/Doig
-- (gas o liquido) y fecha no dudosa (no mas de {fecha_dudosa_dias} dias despues del primer mes con produccion, gas o liquido;
-- enmienda 5cd04f7: Colorado mide desde el primer liquido y su hijo no pide produccion).
create or replace table co_hijo as
with f as (
    select pozo_id, min(fecha) as fecha_frac from stg_bc_frac where pozo_id is not null and fecha is not null group by pozo_id
), x as (
    select
        f.pozo_id, f.fecha_frac,
        date_trunc('month', f.fecha_frac)::date as mes_frac,
        f.fecha_frac between date '{ventana_ini}' and date '{ventana_fin}' as en_ventana,
        coalesce(d.en_archivo_pozos, false) as en_archivo_pozos,
        coalesce(d.lat is not null and d.lon is not null, false) as con_coordenadas,
        coalesce(d.horizontal, false) as horizontal,
        d.primer_mes_petroleo, d.primer_mes_produccion,
        date_diff('day', d.primer_mes_produccion, f.fecha_frac) as dias_desde_primer_petroleo
    from f left join dim_pozo d using (pozo_id)
)
select
    pozo_id, fecha_frac, mes_frac, en_ventana, en_archivo_pozos, con_coordenadas, horizontal,
    coalesce(dias_desde_primer_petroleo > {fecha_dudosa_dias}, false) as fecha_dudosa,
    primer_mes_petroleo, primer_mes_produccion, dias_desde_primer_petroleo,
    en_ventana and en_archivo_pozos and con_coordenadas and horizontal and primer_mes_produccion is not null
        and not coalesce(dias_desde_primer_petroleo > {fecha_dudosa_dias}, false) as hijo
from x
order by pozo_id;
