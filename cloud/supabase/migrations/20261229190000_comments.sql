-- comments under our reels: the cloud fetches them, Claude on the Mac suggests a reply, the owner sends it. With the switch on, the first 10 normal comments of each reel and app are answered without a tap
alter table public.channels add column replies boolean not null default false;      -- the owner's switch, off by default
alter table public.posts add column read_at timestamptz;                            -- comments were fetched
create table public.comments (id uuid primary key default gen_random_uuid(), post_id uuid not null references public.posts on delete cascade, remote_id text not null, author text not null default '', text text not null, at timestamptz not null default now(), created_at timestamptz not null default now(),
  kind text check (kind in ('easy', 'owner', 'spam')), draft text not null default '', why text not null default '',        -- from Claude: easy may be answered without the owner, owner may not
  state text not null default 'new' check (state in ('new', 'going', 'answered', 'hiding', 'hidden', 'unsaying', 'ignored')),
  reply text, reply_id text, by_studio boolean not null default false, replied_at timestamptz, busy_till timestamptz, tries int not null default 0, last_error text, unique (post_id, remote_id));
create index comments_open on public.comments (state, post_id);
alter table public.comments enable row level security; revoke all on public.comments from anon, authenticated; grant select on public.comments to authenticated; grant all on public.comments to service_role;
create policy see on public.comments for select to authenticated using (exists (select 1 from public.posts p where p.id = comments.post_id));

create function app.comment_channel(c_id uuid) returns text language sql stable security definer set search_path = '' as $$ select r.channel_id from public.comments c join public.posts p on p.id = c.post_id join public.reels r on r.id = p.reel_id where c.id = c_id $$;

-- what the cloud found under a reel. mine: our own answer is already there, written by hand in the app
create function public.take_comments(p_post uuid, p_list jsonb) returns int language plpgsql security definer set search_path = '' as $$
declare n int; begin
  insert into public.comments (post_id, remote_id, author, text, at, state, reply, replied_at) select p_post, x.id, left(coalesce(x.author, ''), 80), left(x.text, 1000), coalesce(x.at, now()), case when x.mine is not null then 'answered' else 'new' end, x.mine, case when x.mine is not null then now() end
    from jsonb_to_recordset(p_list) x(id text, author text, text text, at timestamptz, mine text) where length(trim(coalesce(x.text, ''))) > 0 on conflict (post_id, remote_id) do nothing; get diagnostics n = row_count;
  update public.comments c set state = 'answered', reply = x.mine, replied_at = now() from jsonb_to_recordset(p_list) x(id text, mine text) where c.post_id = p_post and c.remote_id = x.id and x.mine is not null and c.state in ('new', 'ignored');
  update public.posts set read_at = now() where id = p_post; return n; end $$;

-- Claude's suggestions. They change nothing by themselves
create function public.save_drafts(p_list jsonb) returns int language sql security definer set search_path = '' as $$
  with u as (update public.comments c set kind = x.kind, draft = left(coalesce(x.draft, ''), 300), why = left(coalesce(x.why, ''), 200) from jsonb_to_recordset(p_list) x(id uuid, kind text, draft text, why text) where c.id = x.id and c.state = 'new' and c.kind is null returning 1) select count(*)::int from u $$;

-- the owner's taps
create function public.answer_comment(p_comment uuid, p_text text) returns public.comments language plpgsql security definer set search_path = '' as $$
declare c public.comments; ch text := app.comment_channel(p_comment); t text := trim(coalesce(p_text, '')); begin
  if ch is null or not app.sees(ch) then raise exception 'not found'; end if; if not app.approves(ch) then raise exception 'you can watch this channel, but not answer for it'; end if;
  if t = '' then raise exception 'please write a reply'; end if; if length(t) > 500 then raise exception 'please keep the reply under 500 letters'; end if;
  select * into c from public.comments where id = p_comment for update; if c.state not in ('new', 'ignored') then raise exception 'this comment already has its answer'; end if;
  update public.comments set state = 'going', reply = t, by_studio = false, tries = 0, last_error = null, busy_till = null where id = c.id returning * into c; perform app.call('post', jsonb_build_object('kind', 'comment', 'comment', c.id)); return c; end $$;
create function public.comment_do(p_comment uuid, p_what text) returns public.comments language plpgsql security definer set search_path = '' as $$
declare c public.comments; ch text := app.comment_channel(p_comment); s text; begin
  if ch is null or not app.sees(ch) then raise exception 'not found'; end if; if not app.approves(ch) then raise exception 'you can watch this channel, but not answer for it'; end if;
  select * into c from public.comments where id = p_comment for update;
  s := case when p_what = 'ignore' and c.state = 'new' then 'ignored' when p_what = 'back' and (c.state = 'ignored' or c.state = 'new' and c.kind = 'spam') then 'new' when p_what = 'hide' and c.state in ('new', 'ignored', 'answered') then 'hiding' when p_what = 'unsay' and c.state = 'answered' and c.reply_id is not null then 'unsaying' end;
  if s is null then raise exception 'that is not possible any more, please look again'; end if;
  update public.comments set state = s, tries = 0, last_error = null, busy_till = null, kind = case when p_what in ('back', 'unsay') then 'owner' else kind end where id = c.id returning * into c;      -- what the owner took back is never answered by the studio again
  if s in ('hiding', 'unsaying') then perform app.call('post', jsonb_build_object('kind', 'comment', 'comment', c.id)); end if; return c; end $$;

-- how many replies the studio has written by itself under this post
create function app.own_replies(p uuid) returns bigint language sql stable security definer set search_path = '' as $$ select count(*) from public.comments where post_id = p and by_studio and state in ('going', 'answered', 'hiding', 'hidden') $$;
-- the first 10 normal comments, two in one round, so they do not all come in the same second
create function app.auto_replies(at timestamptz default now()) returns int language plpgsql security definer set search_path = '' as $$
declare p record; n int := 0; k int; begin
  for p in select q.id from public.posts q join public.reels r on r.id = q.reel_id join public.channels c on c.id = r.channel_id where c.replies and not c.paused and q.state = 'online' and q.posted_at > auto_replies.at - interval '14 days' loop
    with pick as (select x.id from public.comments x where x.post_id = p.id and x.state = 'new' and x.kind = 'easy' and x.draft <> '' and x.at > auto_replies.at - interval '3 days' order by x.at, x.id limit least(2, greatest(0, 10 - app.own_replies(p.id)))),
      u as (update public.comments x set state = 'going', reply = x.draft, by_studio = true, tries = 0, last_error = null, busy_till = null from pick where x.id = pick.id returning 1) select count(*) into k from u; n := n + k; end loop; return n; end $$;

-- the worker asks here before it touches anything
create function public.claim_comment(p_comment uuid, p_at timestamptz default now()) returns jsonb language plpgsql security definer set search_path = '' as $$
declare c public.comments; p public.posts; h public.channels; begin
  select * into c from public.comments where id = p_comment for update; if c.id is null or c.state not in ('going', 'hiding', 'unsaying') or c.busy_till > p_at then return null; end if;
  select * into p from public.posts where id = c.post_id; select x.* into h from public.reels r join public.channels x on x.id = r.channel_id where r.id = p.reel_id; if h.paused then return null; end if;
  if c.state = 'going' and c.by_studio and (not h.replies or app.own_replies(p.id) > 10) then update public.comments set state = 'new', reply = null, by_studio = false where id = c.id; return null; end if;
  update public.comments set busy_till = p_at + interval '2 minutes', tries = tries + 1 where id = c.id returning * into c;
  return jsonb_build_object('comment', to_jsonb(c), 'post', to_jsonb(p), 'channel', h.id); end $$;
create function public.done_comment(p_comment uuid, p_ok boolean, p_reply text default null, p_why text default null) returns text language plpgsql security definer set search_path = '' as $$
declare c public.comments; begin
  select * into c from public.comments where id = p_comment for update; if c.state not in ('going', 'hiding', 'unsaying') then return c.state; end if;
  if p_ok then update public.comments set state = case c.state when 'going' then 'answered' when 'hiding' then 'hidden' else 'new' end, reply_id = case c.state when 'going' then p_reply when 'unsaying' then null else reply_id end, reply = case when c.state = 'unsaying' then null else reply end, by_studio = by_studio and c.state <> 'unsaying', replied_at = case c.state when 'going' then now() when 'unsaying' then null else replied_at end, busy_till = null, last_error = null where id = c.id returning * into c;
  elsif c.tries >= 3 then update public.comments set state = case when c.reply_id is not null or c.state = 'unsaying' then 'answered' else 'new' end, kind = 'owner', draft = case when c.state = 'going' then coalesce(c.reply, draft) else draft end, reply = case when c.reply_id is null then null else reply end, by_studio = by_studio and c.reply_id is not null, busy_till = null, last_error = left(p_why, 300) where id = c.id returning * into c;      -- back to the owner, with the reason
  else update public.comments set busy_till = null, last_error = left(p_why, 300) where id = c.id returning * into c; end if; return c.state; end $$;

-- every 5 minutes: which posts to look at (often in the first hours, seldom later), and which replies still have to go out
create function app.comments_due(at timestamptz default now()) returns table (post uuid) language sql stable security definer set search_path = '' as $$
  select p.id from public.posts p join public.reels r on r.id = p.reel_id join public.channels c on c.id = r.channel_id where not c.paused and p.platform = any (c.apps) and p.state = 'online' and p.remote_id is not null and p.posted_at > comments_due.at - interval '14 days'
    and coalesce(p.read_at, '-infinity') <= comments_due.at - case when p.posted_at > comments_due.at - interval '6 hours' then interval '4 minutes' when p.posted_at > comments_due.at - interval '2 days' then interval '29 minutes' else interval '6 hours' end order by p.posted_at desc limit 12 $$;
create function app.replies_due(at timestamptz default now()) returns table (comment uuid) language sql stable security definer set search_path = '' as $$ select id from public.comments where state in ('going', 'hiding', 'unsaying') and coalesce(busy_till, '-infinity') <= replies_due.at order by created_at limit 12 $$;
do $$ declare f text := pg_get_functiondef('app.tick()'::regprocedure); a text := 'for j in select * from app.numbers_due() loop'; begin if position(a in f) = 0 then raise exception 'tick() looks different than expected'; end if;
  execute replace(f, a, 'perform app.auto_replies();
  for j in select * from app.replies_due() loop perform app.call(''post'', jsonb_build_object(''kind'', ''comment'', ''comment'', j.comment)); n := n + 1; end loop;
  for j in select * from app.comments_due() loop perform app.call(''post'', jsonb_build_object(''kind'', ''comments'', ''post'', j.post)); n := n + 1; end loop;
  ' || a); end $$;

revoke execute on function public.take_comments(uuid, jsonb), public.save_drafts(jsonb), public.claim_comment(uuid, timestamptz), public.done_comment(uuid, boolean, text, text) from public, anon, authenticated; grant execute on function public.take_comments(uuid, jsonb), public.save_drafts(jsonb), public.claim_comment(uuid, timestamptz), public.done_comment(uuid, boolean, text, text) to service_role;
revoke execute on function public.answer_comment(uuid, text), public.comment_do(uuid, text) from public, anon; grant execute on function public.answer_comment(uuid, text), public.comment_do(uuid, text) to authenticated;
revoke execute on function app.comment_channel(uuid), app.own_replies(uuid), app.auto_replies(timestamptz), app.comments_due(timestamptz), app.replies_due(timestamptz), app.tick() from public, anon, authenticated;
