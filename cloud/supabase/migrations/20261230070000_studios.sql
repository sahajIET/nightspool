-- the other studios a person has joined, so that every phone and computer of this person knows them. Only the public address and the public key stand here; the login of the other studio stays on each device
create table public.studios (person_id uuid not null references public.people on delete cascade, ref text not null check (ref ~ '^[a-z0-9]{20}$'), key text not null check (key ~ '^[A-Za-z0-9._-]{20,250}$'), added timestamptz not null default now(), primary key (person_id, ref));
alter table public.studios enable row level security; revoke all on public.studios from anon, authenticated; grant select, delete on public.studios to authenticated; grant select on public.studios to service_role;
create policy see on public.studios for select to authenticated using (person_id = (select id from app.me()));
create policy forget on public.studios for delete to authenticated using (person_id = (select id from app.me()));
create function public.add_studio(p_ref text, p_key text) returns void language plpgsql security definer set search_path = '' as $$
declare me public.people := app.me(); begin
  if me.id is null then raise exception 'not found'; end if; if (select count(*) from public.studios where person_id = me.id) >= 50 then raise exception 'that are too many studios'; end if;
  if p_key like 'sb_secret_%' or (p_key like 'eyJ%' and convert_from(decode(rpad(translate(split_part(p_key, '.', 2), '-_', '+/'), (ceil(length(split_part(p_key, '.', 2)) / 4.0) * 4)::int, '='), 'base64'), 'UTF8') like '%service_role%') then raise exception 'this is a secret key, it must not leave its studio'; end if;
  insert into public.studios (person_id, ref, key) values (me.id, p_ref, p_key) on conflict (person_id, ref) do update set key = excluded.key; end $$;
revoke execute on function public.add_studio(text, text) from public, anon; grant execute on function public.add_studio(text, text) to authenticated;
