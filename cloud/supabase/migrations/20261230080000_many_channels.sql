-- several channels in one studio: every channel has its own drawer of keys, its own goodbye, its own Gmail, and its owner decides the first posting day and where it posts by itself
alter table public.channels add column texts jsonb not null default '{}';              -- {"youtube": "Subscribe to ...", "instagram": "Follow ..."}: the end of our own first comment
create function public.channel_key(p_channel text, p_name text) returns jsonb language sql stable security definer set search_path = '' as
$$ select s.decrypted_secret::jsonb from vault.decrypted_secrets s where s.name = 'key_' || p_name || ':' || p_channel $$;
create function public.set_channel_key(p_channel text, p_name text, p_value jsonb) returns void language plpgsql security definer set search_path = '' as $$
declare i uuid; n text := 'key_' || p_name || ':' || p_channel; begin
  if p_name !~ '^[a-z_]{2,30}$' or not exists (select 1 from public.channels where id = p_channel) then raise exception 'bad name'; end if;
  select id into i from vault.secrets where name = n; if i is null then perform vault.create_secret(p_value::text, n); else perform vault.update_secret(i, p_value::text); end if; end $$;
revoke execute on function public.channel_key(text, text), public.set_channel_key(text, text, jsonb) from public, anon, authenticated; grant execute on function public.channel_key(text, text), public.set_channel_key(text, text, jsonb) to service_role;
-- the keys of the first channel move into its own drawer. The old ones stay until the new way has worked for a while; nobody reads them any more
do $$ declare r record; c text; begin
  select id into c from public.channels order by created_at limit 1; if c is null then return; end if;
  for r in select name, decrypted_secret v from vault.decrypted_secrets where name in ('key_youtube', 'key_instagram', 'key_instagram_test') loop perform public.set_channel_key(c, substr(r.name, 5), r.v::jsonb); end loop;
end $$;

do $$ declare f text; x text[]; begin
  foreach x slice 1 in array array[
    ['public.health()', 'where v.name = ''key_'' || a)', 'where v.name = ''key_'' || a || '':'' || c.id)'],
    ['public.set_channel(text,jsonb)', 'soon timestamptz := now() + interval ''30 minutes''; n int;', 'soon timestamptz := now() + interval ''30 minutes''; n int; d date; q record;'],
    ['public.set_channel(text,jsonb)', 'if k in (''approval_rule'', ''timezone'') and not', 'if k in (''approval_rule'', ''timezone'', ''apps'', ''starts_on'') and not'],
    ['public.set_channel(text,jsonb)', '      else raise exception ''this cannot be changed here''; end case;', '      when ''apps'' then
        if exists (select 1 from jsonb_array_elements_text(v) a where a not in (''instagram'', ''youtube'')) then raise exception ''this app is not known''; end if;
        if exists (select 1 from jsonb_array_elements_text(v) a where a <> all (c.apps) and not exists (select 1 from vault.secrets s where s.name = ''key_'' || a || '':'' || c.id)) then raise exception ''connect it on your Mac first''; end if;
        c.apps := array(select distinct a from jsonb_array_elements_text(v) a order by a); update public.channels set apps = c.apps where id = c.id; w := ''posts by itself on: '' || coalesce(nullif(array_to_string(c.apps, '' and ''), ''''), ''nothing'');
      when ''starts_on'' then
        d := (v #>> ''{}'')::date; if d < (now() at time zone c.timezone)::date then raise exception ''this day is over''; end if; if d > (now() at time zone c.timezone)::date + 365 then raise exception ''that is too far away''; end if;
        if exists (select 1 from public.reels r where r.channel_id = c.id and r.state in (''posting'', ''posted'')) then raise exception ''this channel has started already''; end if;
        if d is distinct from c.starts_on then
          create temp table if not exists waiting_ (id uuid, slot timestamptz) on commit drop; delete from waiting_; insert into waiting_ select r.id, r.slot from public.reels r where r.channel_id = c.id and r.state = ''approved'';
          update public.reels r set slot = null from waiting_ x where r.id = x.id; update public.channels set starts_on = d where id = c.id; c.starts_on := d;
          for q in select id from waiting_ order by slot loop update public.reels r set slot = app.next_slot_for(q.id) where r.id = q.id; end loop;      -- the same order, from the first day on
          w := ''set the first posting day to '' || to_char(d, ''FMDD Mon YYYY'');
        end if;
      else raise exception ''this cannot be changed here''; end case;']] loop
    f := pg_get_functiondef(x[1]::regprocedure); if position(x[2] in f) = 0 then raise exception '% looks different than expected: %', x[1], left(x[2], 90); end if; execute replace(f, x[2], x[3]); end loop; end $$;
