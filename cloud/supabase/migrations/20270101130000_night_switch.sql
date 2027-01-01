-- the night run is a switch on the website. Off: no topics and no new reels at night; what is approved still goes out. The Mac asks before it starts and before every new reel (night/night.py)
do $$ declare f text; g text; x text[]; begin
  foreach x slice 1 in array array[
    ['public.set_channel(text,jsonb)', 'when ''songs'' then', 'when ''night'' then
        if (v #>> ''{}'')::boolean and not c.night and not coalesce((select (p.data -> ''night'' ->> ''on'')::boolean from public.pulse p where p.channel_id = p_channel), false) then raise exception ''set the night run up on your Mac first''; end if;
        c.night := (v #>> ''{}'')::boolean; w := ''switched the night run '' || case when c.night then ''on'' else ''off'' end;
      when ''songs'' then'],
    ['public.set_channel(text,jsonb)', 'update public.channels set paused = c.paused, songs = c.songs,', 'update public.channels set paused = c.paused, night = c.night, songs = c.songs,'],
    ['public.night_plan(text,date)', '''timezone'', c.timezone)', '''timezone'', c.timezone, ''night'', c.night, ''paused'', c.paused)']] loop
    f := pg_get_functiondef(x[1]::regprocedure); if position(x[2] in f) = 0 then raise exception '% looks different than expected: %', x[1], left(x[2], 90); end if; g := replace(f, x[2], x[3]); execute g;
  end loop; end $$;
-- a Mac whose alarm for the night is set makes reels every night: the switch says so from the first day
update public.channels c set night = true from public.pulse p where p.channel_id = c.id and not c.night and (p.data -> 'night' ->> 'on')::boolean;
