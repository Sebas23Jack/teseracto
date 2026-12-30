-- Ejecutar en el SQL Editor de Supabase. El usuario administrador debe existir en Authentication.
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
alter table public.teseracto_apps enable row level security;
revoke all on public.teseracto_apps from public,anon,authenticated;
grant select on public.teseracto_apps to anon,authenticated;
grant insert,update,delete on public.teseracto_apps to authenticated;

create schema if not exists teseracto_private;
revoke all on schema teseracto_private from public,anon,authenticated;
create table if not exists teseracto_private.admins (
  user_id uuid primary key references auth.users(id) on delete cascade
);
alter table teseracto_private.admins enable row level security;
revoke all on teseracto_private.admins from public,anon,authenticated;

create or replace function public.teseracto_es_admin() returns boolean
language sql stable security definer set search_path = '' as $$
  select exists(select 1 from teseracto_private.admins where user_id=auth.uid())
$$;
revoke all on function public.teseracto_es_admin() from public,anon;
grant execute on function public.teseracto_es_admin() to authenticated;

drop policy if exists catalogo_visible on public.teseracto_apps;
create policy catalogo_visible on public.teseracto_apps for select to anon,authenticated
using(status in ('Publicada','Próximamente'));
drop policy if exists catalogo_edicion on public.teseracto_apps;
create policy catalogo_edicion on public.teseracto_apps for all to authenticated
using((select public.teseracto_es_admin())) with check((select public.teseracto_es_admin()));

insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
values ('teseracto-catalogo','teseracto-catalogo',false,5242880,array['image/jpeg','image/png','image/webp'])
on conflict(id) do nothing;
drop policy if exists teseracto_imagen_visible on storage.objects;
create policy teseracto_imagen_visible on storage.objects for select to anon,authenticated
using(bucket_id='teseracto-catalogo' and exists(
  select 1 from public.teseracto_apps a where storage.objects.name=any(a.images) and a.status in ('Publicada','Próximamente')
));
drop policy if exists teseracto_imagen_admin on storage.objects;
create policy teseracto_imagen_admin on storage.objects for all to authenticated
using(bucket_id='teseracto-catalogo' and (select public.teseracto_es_admin()))
with check(bucket_id='teseracto-catalogo' and (select public.teseracto_es_admin()));
commit;

-- Ejecuta aparte con el UUID de tu cuenta confirmada en Authentication > Users.
-- insert into teseracto_private.admins(user_id) values ('UUID_DEL_ADMIN') on conflict do nothing;
