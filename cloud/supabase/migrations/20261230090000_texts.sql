-- the words of a reel: caption, YouTube title and description, and one first comment per app. Everybody who approves may change them until the reel goes out. What stands here is exactly what goes out
alter table public.reels add column comment_instagram text, add column comment_youtube text, add column edited text[] not null default '{}';      -- edited: what somebody changed on the website

create function app.comment_of(p_first text, p_end text) returns text language sql immutable set search_path = '' as      -- the question of the reel, then the goodbye of the channel in the words of this app
$$ select case when trim(coalesce(p_first, '')) = '' then '' when coalesce(p_end, '') = '' then trim(p_first) else trim(regexp_replace(trim(p_first), '\s*Subscribe for the next [^.!?\n]{1,40}[.!]?$', '', 'i') || ' ' || p_end) end $$;
create function app.own_words() returns trigger language plpgsql set search_path = '' as $$
declare t jsonb; begin
  if tg_op = 'UPDATE' and current_user = 'service_role' then                     -- the Mac sends its words again with every new film: what somebody changed on the website stays
    if 'caption' = any (old.edited) then new.caption := old.caption; end if; if 'youtube_title' = any (old.edited) then new.youtube_title := old.youtube_title; end if; if 'youtube_description' = any (old.edited) then new.youtube_description := old.youtube_description; end if;
  end if;
  if tg_op = 'INSERT' or new.first_comment is distinct from old.first_comment then
    select texts into t from public.channels where id = new.channel_id;
    if tg_op = 'INSERT' or not 'comment_instagram' = any (old.edited) then new.comment_instagram := app.comment_of(new.first_comment, t ->> 'instagram'); end if;
    if tg_op = 'INSERT' or not 'comment_youtube' = any (old.edited) then new.comment_youtube := app.comment_of(new.first_comment, t ->> 'youtube'); end if;
  end if; return new; end $$;
create trigger own_words before insert or update on public.reels for each row execute function app.own_words();
update public.reels r set comment_instagram = app.comment_of(r.first_comment, c.texts ->> 'instagram'), comment_youtube = app.comment_of(r.first_comment, c.texts ->> 'youtube') from public.channels c where c.id = r.channel_id;

create function public.set_texts(p_reel uuid, p_new jsonb, p_was jsonb default '{}') returns public.reels language plpgsql security definer set search_path = '' as $$
declare r public.reels; me public.people := app.me(); k text; v text; o text; x jsonb := '{}'; n text[] := '{}'; most int; tags int;
  called constant jsonb := '{"caption":"Instagram caption","comment_instagram":"first comment on Instagram","youtube_title":"YouTube title","youtube_description":"YouTube description","comment_youtube":"first comment on YouTube"}';
begin
  select * into r from public.reels where id = p_reel for update;
  if me.id is null or r.id is null or not app.sees(r.channel_id) then raise exception 'not found'; end if;
  if not app.approves(r.channel_id) then raise exception 'you can read these texts, but not change them'; end if;
  if r.state in ('posting', 'posted') then raise exception 'this reel is already going out, so its texts cannot be changed here any more'; end if;
  for k, v in select key, trim(both E' \n\t' from replace(value, E'\r', '')) from jsonb_each_text(p_new) loop
    if not called ? k then raise exception 'this text is not known'; end if; o := coalesce(to_jsonb(r) ->> k, ''); v := coalesce(v, '');
    if p_was ? k and coalesce(p_was ->> k, '') <> o then raise exception 'somebody changed the % in the meantime. Please open the reel again', called ->> k; end if;
    if v = o then continue; end if;
    if exists (select 1 from public.posts p where p.reel_id = r.id and p.state = 'online' and p.platform = case when k in ('caption', 'comment_instagram') then 'instagram' else 'youtube' end) then raise exception 'it is already online there, please change it in the app'; end if;
    if v = '' and k in ('caption', 'youtube_title') then raise exception 'the % cannot be empty', called ->> k; end if;
    most := case k when 'caption' then 2200 when 'comment_instagram' then 300 when 'youtube_title' then 100 when 'youtube_description' then 4900 else 1000 end;      -- what the apps take
    if length(v) > most then raise exception 'the % is too long: % letters, % are allowed', called ->> k, length(v), most; end if; tags := regexp_count(v, '#[[:alnum:]_]');
    if k = 'caption' and tags > 30 then raise exception 'Instagram takes 30 hashtags at most'; end if; if k = 'comment_instagram' and tags > 4 then raise exception 'Instagram takes 4 hashtags at most in a comment'; end if;
    if k in ('youtube_title', 'youtube_description') and v ~ '[<>]' then raise exception 'YouTube does not take the signs < and >'; end if; if k = 'youtube_title' and v ~ '\n' then raise exception 'the YouTube title is one line'; end if;
    x := x || jsonb_build_object(k, v); n := n || (called ->> k);
  end loop;
  if x = '{}' then return r; end if;
  update public.reels set caption = coalesce(x ->> 'caption', caption), comment_instagram = coalesce(x ->> 'comment_instagram', comment_instagram), youtube_title = coalesce(x ->> 'youtube_title', youtube_title), youtube_description = coalesce(x ->> 'youtube_description', youtube_description), comment_youtube = coalesce(x ->> 'comment_youtube', comment_youtube),
    edited = array(select distinct e from unnest(edited || array(select jsonb_object_keys(x))) e order by e) where id = r.id returning * into r;
  insert into public.events (channel_id, kind, detail) values (r.channel_id, 'texts', r.slug || ': ' || me.name || ' changed the ' || array_to_string(n, ', ')); return r;
end $$;
revoke execute on function app.comment_of(text, text), app.own_words(), public.set_texts(uuid, jsonb, jsonb) from public, anon, authenticated; grant execute on function app.comment_of(text, text) to service_role; grant execute on function public.set_texts(uuid, jsonb, jsonb) to authenticated;
