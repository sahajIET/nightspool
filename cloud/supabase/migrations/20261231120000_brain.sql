-- the living brain: what a channel's studio is made of and what it has learned. The Mac writes it, the people of the channel see it, an admin can stop a lesson
create table public.brains (channel_id text primary key references public.channels, map jsonb not null default '{}' check (pg_column_size(map) < 400000), stopped text[] not null default '{}', at timestamptz not null default now());
alter table public.brains enable row level security; revoke all on public.brains from anon, authenticated; grant select on public.brains to authenticated; grant all on public.brains to service_role;
create policy see on public.brains for select to authenticated using (app.sees(channel_id));

create function public.stop_lesson(p_channel text, p_id text) returns void language plpgsql security definer set search_path = '' as $$
declare me public.people := app.me(); w text; begin
  if me.id is null or not app.approves(p_channel) then raise exception 'not found'; end if;
  select coalesce(b.map #>> '{learning,experiment,change}', '') into w from public.brains b where b.channel_id = p_channel and b.map #>> '{learning,experiment,id}' = p_id;
  if w is null then select l ->> 'change' into w from public.brains b, jsonb_array_elements(coalesce(b.map #> '{learning,lessons}', '[]')) l where b.channel_id = p_channel and l ->> 'id' = p_id; end if;
  if w is null then raise exception 'this is not used any more'; end if;
  update public.brains set stopped = (select array_agg(distinct x) from unnest(stopped || p_id) x), at = now() where channel_id = p_channel;
  insert into public.events (channel_id, kind, detail) values (p_channel, 'decision', me.name || ' stopped: ' || left(w, 300));
end $$;
revoke execute on function public.stop_lesson(text, text) from public, anon; grant execute on function public.stop_lesson(text, text) to authenticated;
do $$ begin if exists (select 1 from pg_publication where pubname = 'supabase_realtime') and not exists (select 1 from pg_publication_tables where pubname = 'supabase_realtime' and tablename = 'brains') then alter publication supabase_realtime add table public.brains; end if; end $$;
