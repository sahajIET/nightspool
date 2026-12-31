-- topics can be saved for later and chosen on any later day; and no reel stays stuck because somebody left the channel or the rule changed
alter table public.topics drop constraint if exists topics_state_check; alter table public.topics add constraint topics_state_check check (state in ('offered', 'saved', 'chosen', 'making', 'made', 'dropped'));
alter table public.topics add column saved_by uuid references public.people, add column saved_at timestamptz, add column tag text not null default '' check (length(tag) <= 40);      -- tag: why now, "For 1 January" or "Trending: ..."

create function app.topic_day(ch text, at timestamptz default now()) returns date language sql stable security definer set search_path = '' as      -- the night that can still take a choice: the running one until it closes, then the next
$$ select n.day from public.channels c cross join lateral generate_series(((at at time zone c.timezone)::date - 1)::timestamp, ((at at time zone c.timezone)::date + 2)::timestamp, interval '1 day') g cross join lateral app.night(ch, g::date) n where c.id = ch and n.closes > at order by n.day limit 1 $$;

create or replace function public.choose_topic(p_topic uuid, p_on boolean default true) returns public.topics language plpgsql security definer set search_path = '' as $$
declare t public.topics; me public.people := app.me(); n int; m int; d date;
begin
  select * into t from public.topics where id = p_topic for update;
  if me.id is null or t.id is null or not app.approves(t.channel_id) then raise exception 'not found'; end if;
  if t.state not in ('offered', 'saved', 'chosen') then raise exception 'this topic is already being made'; end if; d := t.offered_for;
  if p_on and t.state <> 'chosen' then
    perform 1 from public.channels where id = t.channel_id for update; if t.state = 'saved' then d := app.topic_day(t.channel_id); end if;
    select count(*) into n from public.topics where channel_id = t.channel_id and offered_for = d and state in ('chosen', 'making', 'made');
    m := app.per_night(t.channel_id);
    if n >= m then raise exception 'you already chose % for this day, take one off first', m; end if;
  end if;
  update public.topics set offered_for = d, state = case when p_on then 'chosen' when saved_at is not null then 'saved' when state = 'chosen' then 'offered' else state end, chosen_by = case when p_on then me.id end, chosen_at = case when p_on then now() end where id = t.id returning * into t;      -- a saved topic that is taken off goes back to the saved ones
  return t;
end $$;
create function public.save_topic(p_topic uuid, p_on boolean default true) returns public.topics language plpgsql security definer set search_path = '' as $$
declare t public.topics; me public.people := app.me(); begin
  select * into t from public.topics where id = p_topic for update;
  if me.id is null or t.id is null or not app.approves(t.channel_id) then raise exception 'not found'; end if;
  if t.state in ('making', 'made') then raise exception 'this topic is already being made'; end if;
  if p_on and (select count(*) from public.topics where channel_id = t.channel_id and state = 'saved') >= 50 then raise exception '50 topics are saved already, please remove some first'; end if;
  if p_on and t.state = 'dropped' and exists (select 1 from public.topics o where o.channel_id = t.channel_id and lower(o.question) = lower(t.question) and o.state <> 'dropped') then raise exception 'this topic is in your list already'; end if;
  update public.topics set state = case when p_on then 'saved' else 'dropped' end, chosen_by = null, chosen_at = null, saved_by = case when p_on then me.id end, saved_at = case when p_on then now() end where id = t.id returning * into t; return t;
end $$;
revoke execute on function app.topic_day(text, timestamptz), public.save_topic(uuid, boolean) from public, anon, authenticated; grant execute on function app.topic_day(text, timestamptz) to service_role; grant execute on function public.save_topic(uuid, boolean) to authenticated;

-- everybody who must say yes has said it: the reel gets its place, also when the last missing person has just left or the rule was changed
create function app.settle(ch text) returns int language plpgsql security definer set search_path = '' as $$
declare r record; n int := 0; begin
  for r in select id, slug, film_sha from public.reels where channel_id = ch and state = 'waiting' order by post_on nulls last, created_at loop
    continue when not app.cleared(r.id); n := n + 1;
    insert into public.passes (reel_id, film_sha, rule) select r.id, r.film_sha, c.approval_rule from public.channels c where c.id = ch;
    if app.kept_back(r.id) then update public.reels set state = 'backup', slot = null where id = r.id;
    else delete from public.mails where name = 'post:' || ch || ':' || r.id; update public.reels set state = 'approved', slot = app.next_slot_for(r.id) where id = r.id; end if;
    insert into public.events (channel_id, kind, detail) values (ch, 'decision', r.slug || ': every yes it needs is there now');
  end loop; return n; end $$;
revoke execute on function app.settle(text) from public, anon, authenticated;
do $$ declare f text; x text[]; begin
  foreach x slice 1 in array array[
    ['public.remove_person(text,uuid)', 'out of the channel'' end from public.people p where p.id = p_person;', 'out of the channel'' end from public.people p where p.id = p_person;
  perform app.settle(p_channel);'],
    ['public.set_channel(text,jsonb)', 'where id = c.id returning * into c; return c;', 'where id = c.id returning * into c; if p_change ? ''approval_rule'' then perform app.settle(c.id); end if; return c;']] loop
    f := pg_get_functiondef(x[1]::regprocedure); if (length(f) - length(replace(f, x[2], ''))) / length(x[2]) <> 1 then raise exception '% looks different than expected', x[1]; end if; execute replace(f, x[2], x[3]); end loop; end $$;
