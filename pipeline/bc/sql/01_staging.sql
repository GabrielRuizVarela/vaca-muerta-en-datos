-- Staging de BCER: los CSV tal como vienen, todo como texto, y despues tipado. Los archivos de BCER traen una linea de titulo
-- ("WELLS FILE") antes del encabezado, salvo hydraulic_fracture.csv; skip lo dice por grupo.
-- Parametros: {prod_csvs}, {pozos_csv}, {frac_csv}, {relev_csv}, {skip_prod}, {skip_pozos}, {skip_frac}, {skip_relev}.

-- Grados decimales desde GGMMSSss (latitud, 8 digitos) o GGGMMSSss (longitud, 9 digitos).
create or replace macro bc_dms(s, ancho) as
    case when nullif(trim(s), '') is null or not regexp_full_match(trim(s), '[0-9]+') then null else
        cast(substr(lpad(trim(s), ancho, '0'), 1, ancho - 6) as double)
        + cast(substr(lpad(trim(s), ancho, '0'), ancho - 5, 2) as double) / 60
        + cast(substr(lpad(trim(s), ancho, '0'), ancho - 3, 4) as double) / 100 / 3600 end;

create or replace table stg_bc_produccion as
select
    try_cast(wa_num as integer)                                         as pozo_id,
    trim(compltn_event_seq)                                             as terminacion,
    try_strptime(trim(prod_period) || '01', '%Y%m%d')::date             as mes,
    trim(formtn_code)                                                   as formacion,
    trim(pool_seq)                                                      as pool,
    try_cast(oil_prod_vol_m3 as double)                                 as oil_m3,
    try_cast(cond_prod_vol_m3 as double)                                as cond_m3,
    try_cast(gas_prod_vol_e3m3 as double)                               as gas_e3m3,
    try_cast(water_prod_vol_m3 as double)                               as agua_m3,
    try_cast(prod_days as integer)                                      as dias
from read_csv({prod_csvs}, skip={skip_prod}, header=true, delim=',', quote='"', all_varchar=true, normalize_names=true, union_by_name=true);

create or replace table stg_bc_pozos as
select
    try_cast(wa_num as integer)                                         as pozo_id,
    trim(well_name)                                                     as nombre,
    trim(well_surf_loc)                                                 as ubicacion_dls,
    bc_dms(surf_nad83_lat, 8)                                           as lat,
    -bc_dms(surf_nad83_long, 9)                                         as lon,
    nullif(trim(oper_abbrev), '')                                       as operador,
    nullif(trim(well_area_name), '')                                    as area,
    nullif(trim(directional_flag), '')                                  as marca_direccional
from read_csv('{pozos_csv}', skip={skip_pozos}, header=true, delim=',', quote='"', all_varchar=true, normalize_names=true);

create or replace table stg_bc_frac as
select
    try_cast(wa_num as integer)                                         as pozo_id,
    trim(compltn_event)                                                 as terminacion,
    trim(compltn_date)                                                  as fecha_cruda,
    try_strptime(trim(compltn_date), '%d-%b-%y')::date                  as fecha,
    try_cast(frac_stage_num as integer)                                 as etapa
from read_csv('{frac_csv}', skip={skip_frac}, header=true, delim=',', quote='"', all_varchar=true, normalize_names=true);

create or replace table stg_bc_relevamiento as
select
    try_cast(wa_num as integer)                                         as pozo_id,
    trim(drilling_event)                                                as evento,
    try_cast(measured_depth_m as double)                                as md_m,
    try_cast(inclination_deg as double)                                 as inclinacion
from read_csv('{relev_csv}', skip={skip_relev}, header=true, delim=',', quote='"', all_varchar=true, normalize_names=true);
