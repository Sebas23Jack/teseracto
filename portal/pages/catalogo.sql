-- Ejecutar una vez en SQL Editor. Editar únicamente desde Table Editor.
begin;
create table if not exists public.teseracto_apps (
  id uuid primary key default gen_random_uuid(),
  name text not null check (char_length(trim(name)) between 2 and 80),
  description text not null check (char_length(trim(description)) between 5 and 1800),
  status text not null default 'Borrador' check (status in ('Borrador','Próximamente','Publicada')),
  features text[] not null check (cardinality(features) between 1 and 1200),
  images text[] not null default '{}' check (cardinality(images)<=8),
  price text not null default '', version text not null default '',
  updated_at timestamptz not null default now()
);
alter table public.teseracto_apps add column if not exists category text, add column if not exists icon_url text, add column if not exists video_url text, add column if not exists download_url text;
alter table public.teseracto_apps enable row level security;
revoke all on public.teseracto_apps from public,anon,authenticated;
grant select (id,name,description,status,features,images,price,version,updated_at,category,icon_url,video_url) on public.teseracto_apps to anon,authenticated;
drop policy if exists catalogo_edicion on public.teseracto_apps;
drop policy if exists catalogo_visible on public.teseracto_apps;
create policy catalogo_visible on public.teseracto_apps for select to anon,authenticated
using(status in ('Publicada','Próximamente'));

-- Solo archivos públicos. Para borradores, espera a publicar antes de subir imágenes sensibles.
insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
values ('teseracto-publico','teseracto-publico',true,5242880,array['image/jpeg','image/png','image/webp'])
on conflict(id) do nothing;

insert into public.teseracto_apps(id,name,description,status,features)
select '91beb300-3dd3-43eb-a8ea-68e020e040ae','Finanzas personales',
'Organiza tus cuentas y registra tus ingresos y gastos para saber cuánto tienes disponible.',
'Próximamente',array['Consulta el saldo de cada cuenta','Registra gastos e ingresos con sus comprobantes','Revisa deudas, préstamos y metas de ahorro']
where not exists(select 1 from public.teseracto_apps where name='Finanzas personales')
on conflict(id) do nothing;
commit;
