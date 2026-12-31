-- the place a reel would get if it were approved now: shown next to the button, so nobody has to guess
create function public.next_free(p_reel uuid) returns timestamptz language sql stable security definer set search_path = '' as
$$ select app.next_slot_for(r.id) from public.reels r where r.id = p_reel and app.sees(r.channel_id) $$;
revoke execute on function public.next_free(uuid) from public, anon; grant execute on function public.next_free(uuid) to authenticated;

-- 1:15 am: the diary says what the owner chose and what the clock added
create or replace function app.tick() returns int language plpgsql security definer set search_path = '' as $$
declare j record; n int := 0; c record; own int;
begin
  for c in select id, (now() at time zone timezone)::date d from public.channels where not paused and (now() at time zone timezone)::time >= '01:15' and (now() at time zone timezone)::time < '01:50' loop
    select count(*) into own from public.topics where channel_id = c.id and offered_for = c.d and chosen_by is not null and state in ('chosen', 'making', 'made');
    if app.fill_topics(c.id, c.d) > 0 then insert into public.events (channel_id, kind, detail) values (c.id, 'topics', case when own = 0 then 'no choice by 1:15 am, the best scored topics were taken' else 'your choice is in; the free place went to the best scored topic' end); end if; end loop;
  for j in select * from app.due() loop
    perform net.http_post(url := (select decrypted_secret from vault.decrypted_secrets where name = 'studio_url') || '/functions/v1/mail', timeout_milliseconds := 60000,
      headers := jsonb_build_object('content-type', 'application/json', 'x-studio', (select decrypted_secret from vault.decrypted_secrets where name = 'studio_token')), body := jsonb_build_object('kind', j.kind, 'channel', j.channel, 'ref', j.ref));
    n := n + 1; end loop;
  return n;
end $$;
revoke execute on function app.tick() from public, anon, authenticated;
