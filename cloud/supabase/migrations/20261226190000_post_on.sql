-- a reel can belong to a certain day: its place is looked for from that day on
alter table public.reels add column post_on date;
create or replace function app.next_slot_for(r_id uuid) returns timestamptz language sql stable security definer set search_path = '' as
$$ select app.next_slot(r.channel_id, greatest(now(), coalesce((r.post_on::timestamp at time zone c.timezone), now()))) from public.reels r join public.channels c on c.id = r.channel_id where r.id = r_id $$;
revoke execute on function app.next_slot_for(uuid) from public, anon, authenticated; grant execute on function app.next_slot_for(uuid) to service_role;
do $$ declare d text := pg_get_functiondef('public.decide(uuid,text,text,text,int,text,boolean)'::regprocedure); begin
  if position('app.next_slot(r.channel_id)' in d) = 0 then raise exception 'decide() looks different than expected'; end if;
  execute replace(d, 'app.next_slot(r.channel_id)', 'app.next_slot_for(r.id)'); end $$;
