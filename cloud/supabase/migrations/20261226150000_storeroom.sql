-- Nightspool: the storeroom. Who may see what, and who may decide what, is settled here, in the database.
create schema if not exists app;                 -- helpers, not reachable from the website
revoke all on schema app from public, anon;
grant usage on schema app to authenticated, service_role;

create table public.channels (
  id text primary key, name text not null, handle text not null, language text not null default 'English',
  timezone text not null default 'Asia/Kolkata', post_times time[] not null default '{09:00,19:00}',
  approval_rule text not null default 'any' check (approval_rule in ('any', 'all')),       -- one approver is enough, or all must say yes
  paused boolean not null default false, created_at timestamptz not null default now());

create table public.people (
  id uuid primary key default gen_random_uuid(), email text not null unique check (email = lower(email)), name text not null,
  is_owner boolean not null default false, created_at timestamptz not null default now());
create unique index one_owner on public.people (is_owner) where is_owner;

create table public.channel_people (
  channel_id text not null references public.channels on delete cascade, person_id uuid not null references public.people on delete cascade,
  role text not null default 'approver' check (role in ('approver', 'viewer')), primary key (channel_id, person_id));

create table public.topics (
  id uuid primary key default gen_random_uuid(), channel_id text not null references public.channels, question text not null, surprise text not null default '',
  risk text not null default '', source text not null default '', score int check (score between 0 and 100), offered_for date not null,
  state text not null default 'offered' check (state in ('offered', 'chosen', 'making', 'made', 'dropped')),
  chosen_by uuid references public.people, chosen_at timestamptz, created_at timestamptz not null default now());
create unique index one_open_topic on public.topics (channel_id, lower(question)) where state <> 'dropped';
create index topics_day on public.topics (channel_id, offered_for, state);

create table public.reels (
  id uuid primary key default gen_random_uuid(), channel_id text not null references public.channels, slug text not null, title text not null, topic_id uuid references public.topics,
  film_path text not null, preview_path text, cover_paths text[] not null default '{}', cover int not null default 1, film_sha text not null, seconds numeric,
  caption text not null, youtube_title text not null default '', youtube_description text not null default '', first_comment text not null default '', note text not null default '',
  state text not null default 'waiting' check (state in ('waiting', 'approved', 'change', 'skipped', 'posting', 'posted', 'failed')),
  slot timestamptz, youtube_id text, created_at timestamptz not null default now(), unique (channel_id, slug));
create index reels_state on public.reels (channel_id, state, slot);
create unique index one_reel_per_slot on public.reels (channel_id, slot) where slot is not null and state in ('approved', 'posting', 'posted');

create table public.decisions (                   -- the history. nobody can change or delete a line, not even the owner
  id bigint generated always as identity primary key, reel_id uuid not null references public.reels, person_id uuid not null references public.people,
  answer text not null check (answer in ('yes', 'change', 'skip')), words text not null default '', film_sha text not null, bypass boolean not null default false, at timestamptz not null default now());
create index decisions_reel on public.decisions (reel_id, person_id, at desc);

create table public.posts (
  id uuid primary key default gen_random_uuid(), reel_id uuid not null references public.reels, platform text not null check (platform in ('instagram', 'youtube')),
  state text not null default 'started' check (state in ('started', 'online', 'failed')), remote_id text, url text, tries int not null default 0, last_error text, posted_at timestamptz,
  created_at timestamptz not null default now(), unique (reel_id, platform));       -- one row per app, so nothing can go up twice

create table public.numbers (
  id bigint generated always as identity primary key, post_id uuid not null references public.posts, taken_at timestamptz not null default now(), age_hours numeric not null, data jsonb not null);
create index numbers_post on public.numbers (post_id, taken_at);

create table public.events (id bigint generated always as identity primary key, at timestamptz not null default now(), channel_id text references public.channels, kind text not null, ok boolean not null default true, detail text not null default '');
create index events_at on public.events (at desc);

-- ------------------------------------------------------------------ who is asking
create function app.me() returns public.people language sql stable security definer set search_path = '' as
$$ select p.* from public.people p where p.email = lower(coalesce(auth.jwt() ->> 'email', '')) $$;
create function app.is_owner() returns boolean language sql stable security definer set search_path = '' as
$$ select coalesce((select is_owner from app.me()), false) $$;
create function app.sees(ch text) returns boolean language sql stable security definer set search_path = '' as
$$ select app.is_owner() or exists (select 1 from public.channel_people c where c.channel_id = ch and c.person_id = (select id from app.me())) $$;
create function app.approves(ch text) returns boolean language sql stable security definer set search_path = '' as
$$ select exists (select 1 from public.channel_people c where c.channel_id = ch and c.role = 'approver' and c.person_id = (select id from app.me())) $$;

-- the next free posting time of a channel
create function app.next_slot(ch text, after timestamptz default now()) returns timestamptz language sql stable security definer set search_path = '' as
$$ select min(s.t) from public.channels c cross join lateral (select ((d::date + pt) at time zone c.timezone) t from generate_series((after at time zone c.timezone)::date, (after at time zone c.timezone)::date + 30, interval '1 day') d, unnest(c.post_times) pt) s
   where c.id = ch and s.t > after + interval '5 minutes' and not exists (select 1 from public.reels r where r.channel_id = ch and r.slot = s.t and r.state in ('approved', 'posting', 'posted')) $$;

-- has this exact film the yes it needs? the poster asks this again just before it posts
create function app.cleared(r_id uuid) returns boolean language sql stable security definer set search_path = '' as
$$ with r as (select r.*, c.approval_rule from public.reels r join public.channels c on c.id = r.channel_id where r.id = r_id),
   last as (select distinct on (d.person_id) d.* from public.decisions d join r on r.id = d.reel_id where d.film_sha = r.film_sha order by d.person_id, d.at desc, d.id desc),
   need as (select cp.person_id from public.channel_people cp join r on r.channel_id = cp.channel_id where cp.role = 'approver')
   select exists (select 1 from r) and (
     exists (select 1 from last l join public.people p on p.id = l.person_id where l.bypass and l.answer = 'yes' and p.is_owner)
     or (not exists (select 1 from last l join need n using (person_id) where l.answer <> 'yes')
         and case (select approval_rule from r) when 'all' then exists (select 1 from need) and not exists (select 1 from need n where not exists (select 1 from last l where l.person_id = n.person_id and l.answer = 'yes'))
             else exists (select 1 from last l join need n using (person_id) where l.answer = 'yes') end)) $$;

-- ------------------------------------------------------------------ the only two things the website can do
create function public.decide(p_reel uuid, p_answer text, p_film_sha text, p_words text default '', p_cover int default null, p_caption text default null, p_bypass boolean default false)
returns public.reels language plpgsql security definer set search_path = '' as $$
declare r public.reels; me public.people := app.me();
begin
  select * into r from public.reels where id = p_reel for update;
  if me.id is null or r.id is null or not app.sees(r.channel_id) then raise exception 'not found'; end if;
  if p_bypass and not me.is_owner then raise exception 'not found'; end if;
  if not p_bypass and not app.approves(r.channel_id) then raise exception 'you can watch this channel, but not approve for it'; end if;
  if r.state in ('posting', 'posted') then raise exception 'this reel is already going out'; end if;
  if p_film_sha is distinct from r.film_sha then raise exception 'the film changed, please watch it again'; end if;
  if p_answer = 'change' and length(trim(coalesce(p_words, ''))) = 0 then raise exception 'please write what to change'; end if;
  insert into public.decisions (reel_id, person_id, answer, words, film_sha, bypass) values (r.id, me.id, p_answer, coalesce(p_words, ''), r.film_sha, p_bypass);
  if p_cover is not null then if p_cover not between 1 and cardinality(r.cover_paths) then raise exception 'no such cover'; end if; r.cover := p_cover; end if;
  if length(trim(coalesce(p_caption, ''))) > 0 then r.caption := p_caption; end if;
  if p_answer = 'change' then r.state := 'change'; r.slot := null;
  elsif p_answer = 'skip' then r.state := 'skipped'; r.slot := null;
  elsif app.cleared(r.id) then if r.state <> 'approved' then r.slot := app.next_slot(r.channel_id); end if; r.state := 'approved';
  else r.state := 'waiting'; r.slot := null; end if;
  update public.reels set state = r.state, slot = r.slot, cover = r.cover, caption = r.caption where id = r.id returning * into r;
  insert into public.events (channel_id, kind, detail) values (r.channel_id, 'decision', r.slug || ': ' || case when p_bypass then 'published by owner' else me.name || ' said ' || p_answer end);
  return r;
end $$;

create function public.choose_topic(p_topic uuid, p_on boolean default true) returns public.topics language plpgsql security definer set search_path = '' as $$
declare t public.topics; me public.people := app.me(); n int; m int;
begin
  select * into t from public.topics where id = p_topic for update;
  if me.id is null or t.id is null or not (app.approves(t.channel_id) or me.is_owner) then raise exception 'not found'; end if;
  if t.state not in ('offered', 'chosen') then raise exception 'this topic is already being made'; end if;
  if p_on and t.state = 'offered' then
    perform 1 from public.channels where id = t.channel_id for update;
    select count(*) into n from public.topics where channel_id = t.channel_id and offered_for = t.offered_for and state in ('chosen', 'making', 'made');
    select cardinality(post_times) into m from public.channels where id = t.channel_id;
    if n >= m then raise exception 'you already chose % for this day, take one off first', m; end if;
  end if;
  update public.topics set state = case when p_on then 'chosen' else 'offered' end, chosen_by = case when p_on then me.id end, chosen_at = case when p_on then now() end where id = t.id returning * into t;
  return t;
end $$;

-- no choice by 1:15 am: the best scored topics fill the open places. making is not posting, the reel still needs a yes
create function app.fill_topics(ch text, day date) returns int language sql security definer set search_path = '' as
$$ with m as (select cardinality(c.post_times) - (select count(*) from public.topics t where t.channel_id = ch and t.offered_for = day and t.state in ('chosen', 'making', 'made')) n from public.channels c where c.id = ch and not c.paused),
   pick as (select id from public.topics where channel_id = ch and offered_for = day and state = 'offered' order by score desc nulls last, created_at limit greatest(0, (select n from m))),
   up as (update public.topics t set state = 'chosen', chosen_at = now() from pick where t.id = pick.id returning 1) select count(*)::int from up $$;

-- a new film needs a new yes: the old one no longer counts
create function app.new_film() returns trigger language plpgsql set search_path = '' as $$
begin if new.film_sha is distinct from old.film_sha then if old.state in ('posting', 'posted') then raise exception 'this reel is already out'; end if; new.state := 'waiting'; new.slot := null; end if; return new; end $$;
create trigger new_film before update on public.reels for each row execute function app.new_film();
-- the lock: no reel may start posting without the yes, whoever asks
create function app.lock_posting() returns trigger language plpgsql security definer set search_path = '' as $$
begin if new.state in ('posting', 'posted') and old.state not in ('posting', 'posted') and not app.cleared(new.id) then raise exception 'no yes for this film: %', new.slug; end if; return new; end $$;
create trigger lock_posting before update on public.reels for each row execute function app.lock_posting();
create function app.lock_new() returns trigger language plpgsql set search_path = '' as $$ begin if new.state <> 'waiting' then raise exception 'a new reel always waits for a yes'; end if; return new; end $$;
create trigger lock_new before insert on public.reels for each row execute function app.lock_new();
create function app.keep_history() returns trigger language plpgsql set search_path = '' as $$ begin raise exception 'the history cannot be changed'; end $$;
create trigger keep_history before update or delete on public.decisions for each row execute function app.keep_history();

-- ------------------------------------------------------------------ what each person may see
do $$ declare t text; begin foreach t in array array['channels','people','channel_people','topics','reels','decisions','posts','numbers','events'] loop
  execute format('alter table public.%I enable row level security', t); execute format('revoke all on public.%I from anon, authenticated', t); execute format('grant select on public.%I to authenticated', t); execute format('grant all on public.%I to service_role', t); end loop; end $$;
grant update on public.channels to authenticated; grant insert, update, delete on public.people, public.channel_people to authenticated;      -- rows: only the owner, see below
create policy see on public.channels for select to authenticated using ((select app.is_owner()) or app.sees(id));
create policy owner_edits on public.channels for update to authenticated using ((select app.is_owner())) with check ((select app.is_owner()));
create policy see on public.people for select to authenticated using ((select app.is_owner()) or id = (select id from app.me()));
create policy owner_adds on public.people for insert to authenticated with check ((select app.is_owner()) and not is_owner);
create policy owner_edits on public.people for update to authenticated using ((select app.is_owner())) with check ((select app.is_owner()));
create policy owner_removes on public.people for delete to authenticated using ((select app.is_owner()) and not is_owner);
create policy see on public.channel_people for select to authenticated using ((select app.is_owner()) or person_id = (select id from app.me()));
create policy owner_adds on public.channel_people for insert to authenticated with check ((select app.is_owner()));
create policy owner_edits on public.channel_people for update to authenticated using ((select app.is_owner())) with check ((select app.is_owner()));
create policy owner_removes on public.channel_people for delete to authenticated using ((select app.is_owner()));
create policy see on public.topics for select to authenticated using ((select app.is_owner()) or app.sees(channel_id));
create policy see on public.reels for select to authenticated using ((select app.is_owner()) or app.sees(channel_id));
create policy see on public.decisions for select to authenticated using (exists (select 1 from public.reels r where r.id = reel_id));
create policy see on public.posts for select to authenticated using (exists (select 1 from public.reels r where r.id = reel_id));
create policy see on public.numbers for select to authenticated using (exists (select 1 from public.posts p where p.id = post_id));
create policy see on public.events for select to authenticated using ((select app.is_owner()));

revoke execute on all functions in schema app from public, anon, authenticated;
grant execute on function app.me(), app.is_owner(), app.sees(text) to authenticated;
grant execute on all functions in schema app to service_role;
revoke execute on function public.decide(uuid, text, text, text, int, text, boolean), public.choose_topic(uuid, boolean) from public, anon;
grant execute on function public.decide(uuid, text, text, text, int, text, boolean), public.choose_topic(uuid, boolean) to authenticated;

-- ------------------------------------------------------------------ the private place for films: channel/reel/file
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types) values ('films', 'films', false, 47185920, '{video/mp4,image/jpeg}');
create policy see_films on storage.objects for select to authenticated using (bucket_id = 'films' and app.sees((storage.foldername(name))[1]));
