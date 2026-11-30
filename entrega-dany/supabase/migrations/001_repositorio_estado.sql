begin;

create table if not exists public.repositorio_estado (
    id smallint primary key check (id = 1),
    revision uuid not null default gen_random_uuid(),
    estado jsonb check (jsonb_typeof(estado) = 'object')
);

alter table public.repositorio_estado enable row level security;
revoke all on table public.repositorio_estado from public, anon, authenticated;
grant select, update on table public.repositorio_estado to service_role;

insert into public.repositorio_estado (id) values (1)
on conflict (id) do nothing;

notify pgrst, 'reload schema';

commit;
