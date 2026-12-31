// Puts approved reels online: Instagram and YouTube. Fetches the comments under them and carries out what the database allows: reply, hide, take back. Called only by the clock in the database, with its own secret word.
// Whether a reel may go out is not decided here: claim_reel in the database says yes or gives nothing.
import { AsyncLocalStorage } from "node:async_hooks";
const env = (k: string) => Deno.env.get(k) ?? "", U = env("SUPABASE_URL"), V = "v27.0", IGF = "https://graph.facebook.com", YT = "https://www.googleapis.com";
const KEY = (() => { try { return JSON.parse(env("SUPABASE_SECRET_KEYS")).default; } catch { return env("SUPABASE_SERVICE_ROLE_KEY"); } })();
const wait = (s: number) => new Promise((r) => setTimeout(r, s * 1000)), iso = () => new Date().toISOString(), enc = encodeURIComponent;
class KeyGone extends Error {}                                                 // the owner has to log in again
class NotYet extends Error {}                                                  // nothing is wrong, the app needs more time: the next round goes on
// deno-lint-ignore no-explicit-any
type J = Record<string, any>;
async function db(m: string, p: string, body?: unknown, extra = {}) { const r = await fetch(U + p, { method: m, headers: { apikey: KEY, ...(KEY.startsWith("sb_") ? {} : { authorization: `Bearer ${KEY}` }), "content-type": "application/json", ...extra }, body: body === undefined ? undefined : JSON.stringify(body) }), t = await r.text(); if (!r.ok) throw new Error(`${p.split("?")[0]} ${r.status} ${t.slice(0, 200)}`); return t ? JSON.parse(t) : null; }
// which channel this job works for. Two jobs can run in this program at the same moment, so it is never kept in a common variable
const job_ = new AsyncLocalStorage<{ id: string; lang: string }>(), here = () => job_.getStore()?.id ?? "", key_ = (n: string) => { const c = here(); if (!c) throw new Error("this job has no channel"); return rpc("channel_key", { p_channel: c, p_name: n }); };
const rpc = (f: string, b: J) => db("POST", `/rest/v1/rpc/${f}`, b), diary = (channel_id: string, kind: string, ok: boolean, detail: string) => db("POST", "/rest/v1/events", { channel_id, kind, ok, detail: detail.slice(0, 500) }).catch(() => {});
const sign = async (path: string) => `${U}/storage/v1${(await db("POST", `/storage/v1/object/sign/films/${path}`, { expiresIn: 86400 })).signedURL}`;
const save = async (p: J, x: J) => { Object.assign(p, x); await db("PATCH", `/rest/v1/posts?id=eq.${p.id}`, x); };
const clean = (s: string) => s.replace(/[<>]/g, "");                             // YouTube takes neither of the two signs

// ------------------------------------------------------------------ YouTube
const google = new Map<string, { t: string; till: number }>();      // per channel: never the login of another one
async function ytToken() {
  const ch = here(), had = google.get(ch); if (had && had.till > Date.now()) return had.t; const k = await key_("youtube"); if (!k) throw new KeyGone("YouTube is not connected");
  const r = await fetch("https://oauth2.googleapis.com/token", { method: "POST", body: new URLSearchParams({ client_id: k.id, client_secret: k.secret, refresh_token: k.refresh, grant_type: "refresh_token" }) }), d = await r.json().catch(() => ({}));
  if (!r.ok) throw new (d.error === "invalid_grant" ? KeyGone : Error)(`Google did not take the key: ${d.error_description ?? d.error ?? r.status}`); google.set(ch, { t: d.access_token, till: Date.now() + 3e6 }); return d.access_token;
}
async function yt(m: string, path: string, body?: BodyInit | null, h: J = {}): Promise<J> {
  const r = await fetch(path.startsWith("http") ? path : YT + path, { method: m, headers: { authorization: `Bearer ${await ytToken()}`, ...(typeof body === "string" ? { "content-type": "application/json" } : {}), ...h }, body }), t = await r.text(); let d: J = {}; try { d = JSON.parse(t); } catch { /* empty answers are fine */ }
  if (!r.ok && r.status !== 308) { if (r.status === 401) google.delete(here()); throw new Error(`YouTube said ${r.status}: ${d.error?.message ?? t.slice(0, 200)}`); } return { ...d, _place: r.headers.get("location"), _range: r.headers.get("range"), _status: r.status };
}
const facts = (r: J) => ({ title: clean(r.youtube_title || r.title).slice(0, 100), description: clean(r.youtube_description ?? "").slice(0, 4900), categoryId: "27", defaultLanguage: job_.getStore()?.lang ?? "en", defaultAudioLanguage: job_.getStore()?.lang ?? "en" }), rules = (privacyStatus: string) => ({ privacyStatus, selfDeclaredMadeForKids: false, embeddable: true, license: "youtube", publicStatsViewable: true });
async function ytUpload(r: J, p: J) {                                             // normally the Mac has done this at night. The film travels in pieces, so the memory stays small
  const url = await sign(r.film_path), head = await fetch(url, { headers: { range: "bytes=0-0" } }), size = +(head.headers.get("content-range")?.split("/")[1] ?? 0); await head.body?.cancel(); if (!size) throw new Error("the film is not in the storeroom");
  const s = await yt("POST", "/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,paidProductPlacementDetails", JSON.stringify({ snippet: facts(r), status: rules("private"), paidProductPlacementDetails: { hasPaidProductPlacement: false } }), { "x-upload-content-length": String(size), "x-upload-content-type": "video/mp4" }); if (!s._place) throw new Error("YouTube gave no place for the film");
  const step = 8 * 1048576; let v: J = {}; for (let a = 0; a < size && !v.id; a += step) { const b = Math.min(a + step, size) - 1, piece = await (await fetch(url, { headers: { range: `bytes=${a}-${b}` } })).arrayBuffer(); if (piece.byteLength !== b - a + 1) throw new Error("a piece of the film is missing"); v = await yt("PUT", s._place, piece, { "content-range": `bytes ${a}-${b}/${size}`, "content-type": "video/mp4" }); }
  if (!v.id) throw new Error("the film did not get through"); await save(p, { remote_id: v.id, cover: null });
}
const video = async (id: string) => (await yt("GET", `/youtube/v3/videos?part=status,snippet,processingDetails&id=${enc(id)}`)).items?.[0];
async function ytCover(r: J, p: J) {
  if (p.cover === r.cover || !r.cover_paths?.[r.cover - 1]) return; const v = await video(p.remote_id); if (v?.processingDetails?.processingStatus !== "succeeded") throw new NotYet("YouTube still works on the film");
  await yt("POST", `/upload/youtube/v3/thumbnails/set?uploadType=media&videoId=${enc(p.remote_id)}`, await (await fetch(await sign(r.cover_paths[r.cover - 1]))).arrayBuffer(), { "content-type": "image/jpeg" }); await save(p, { cover: r.cover });
}
async function youtube(r: J, p: J, go: boolean) {
  if (p.state === "online") return; if (!p.remote_id) await ytUpload(r, p); if (!go) return await ytCover(r, p);
  let v = await video(p.remote_id); if (!v) { await save(p, { remote_id: null }); throw new Error("the video is no longer on YouTube, it goes up again"); }
  const k = await key_("youtube"); if (v.snippet.channelId !== k.channel) throw new Error("this video belongs to another channel"); if (["failed", "rejected", "deleted"].includes(v.status.uploadStatus)) throw new Error(`YouTube did not take the film: ${v.status.rejectionReason ?? v.status.failureReason ?? v.status.uploadStatus}`);
  await ytCover(r, p).catch((e) => diary(r.channel_id, "post", false, `${r.slug}: the YouTube cover is not set: ${e.message}`));       // a cover never holds a reel back
  if (v.status.privacyStatus !== "public") { v = await yt("PUT", "/youtube/v3/videos?part=snippet,status", JSON.stringify({ id: p.remote_id, snippet: { ...facts(r), ...(v.snippet.tags ? { tags: v.snippet.tags } : {}) }, status: rules("public") })); if (v.status?.privacyStatus !== "public") throw new Error("YouTube left the video private"); }
  await save(p, { state: "online", url: `https://www.youtube.com/shorts/${p.remote_id}`, posted_at: iso(), last_error: null });
}

// ------------------------------------------------------------------ Instagram
type Ig = { host: string; id: string; token: string; name: string; at?: string };
const igKey = async (n: string): Promise<Ig> => { const k = await key_(n); if (!k) throw new KeyGone("Instagram is not connected"); return k; };
async function ig(k: Ig, m: string, path: string, q: J = {}): Promise<J> {
  const b = new URLSearchParams(Object.entries(q).map(([a, v]) => [a, typeof v === "string" ? v : JSON.stringify(v)])), get = m === "GET", r = await fetch(`${k.host}/${V}/${path}${get && [...b].length ? "?" + b : ""}`, { method: m, headers: { authorization: `Bearer ${k.token}` }, body: get ? undefined : b }), d = await r.json().catch(() => ({})), e = d.error;
  if (!r.ok || e) { const x = new (e?.code === 190 ? KeyGone : e?.error_subcode === 2207027 ? NotYet : Error)(`Instagram said ${e?.code ?? r.status}${e?.error_subcode ? "/" + e.error_subcode : ""}: ${e?.error_user_msg ?? e?.message ?? "no reason"}`); throw x; } return d;
}
const songs = async (k: Ig): Promise<J[]> => k.host === IGF ? ((await ig(k, "GET", "ig_audio", { audio_type: "music", user_id: k.id })).audio ?? []) : [];
const sum = async (s: string) => [...new Uint8Array(await crypto.subtle.digest("SHA-1", new TextEncoder().encode(s)))].map((b) => b.toString(16).padStart(2, "0")).join("");
const pack = (k: Ig, film: string, cover: string | null, caption: string, s: J | null) => ig(k, "POST", `${k.id}/media`, { media_type: "REELS", video_url: film, caption, share_to_feed: "true", ...(cover ? { cover_url: cover } : {}), ...(s ? { audio_configuration: { audio_id: s.id, audio_volume: 1, video_volume: 100 } } : {}) });
async function box(k: Ig, r: J, p: J, want: J | null) {                           // Instagram fetches the film and packs it. Nobody sees it yet. The song is only there if the owner tapped it
  const of = await sum(`${r.film_sha}|${r.cover}|${r.caption}|${want?.id ?? ""}`); if (p.box && p.box_of === of && Date.parse(p.box_at) > Date.now() - 20 * 36e5) return;
  const film = await sign(r.film_path), cover = r.cover_paths?.[r.cover - 1] ? await sign(r.cover_paths[r.cover - 1]) : null; let s = want?.id && k.host === IGF && p.tries < 2 && !p.song?.off ? { id: String(want.id), title: want.title ?? "", artist: want.artist ?? "" } as J : null, b: J;
  try { b = await pack(k, film, cover, r.caption, s); } catch (e) { if (!s || e instanceof KeyGone) throw e; await diary(r.channel_id, "post", false, `${r.slug}: goes out without a song: ${(e as Error).message}`); s = null; b = await pack(k, film, cover, r.caption, null); }
  await save(p, { box: b.id, box_at: iso(), box_of: of, song: s, state: "started" });
}
const status = async (k: Ig, b: string) => await ig(k, "GET", b, { fields: "status_code,status" });
async function ready(k: Ig, b: string, till: number) { for (;;) { const s = await status(k, b); if (s.status_code !== "IN_PROGRESS") return s; if (Date.now() + 8000 > till) throw new NotYet("Instagram still works on the film"); await wait(8); } }
async function online(k: Ig, r: J, p: J, id?: string) {                             // which post is it? If the answer to the last call got lost, look for it on the page
  if (!id) { const M = (await ig(k, "GET", `${k.id}/media`, { fields: "id,caption,timestamp", limit: "5" })).data ?? []; id = M.find((m: J) => (m.caption ?? "").trim() === r.caption.trim() && Date.parse(m.timestamp) > Date.parse(p.box_at) - 6e4)?.id; if (!id) throw new NotYet("the reel is out, but Instagram does not show it yet"); }
  const url = (await ig(k, "GET", id!, { fields: "permalink" }).catch(() => ({} as J))).permalink ?? null; await save(p, { state: "online", remote_id: id, url, posted_at: iso(), last_error: null });
}
async function instagram(r: J, p: J, go: boolean, want: J | null, till: number) {
  if (p.state === "online") return; const k = await igKey("instagram");
  if (p.state === "going" && p.box && (await status(k, p.box)).status_code === "PUBLISHED") return await online(k, r, p);          // never publish the same reel twice
  await box(k, r, p, want); if (!go) return; const s = await ready(k, p.box, till);
  if (s.status_code === "PUBLISHED") return await online(k, r, p);
  if (s.status_code !== "FINISHED") { await save(p, { box: null, song: p.song ? { off: true } : p.song }); throw new Error(`Instagram did not take the film (${s.status_code}: ${s.status ?? ""})`); }
  await save(p, { state: "going" }); let id; try { id = (await ig(k, "POST", `${k.id}/media_publish`, { creation_id: p.box })).id; }
  catch (e) { if (e instanceof KeyGone) throw e; await wait(5); if ((await status(k, p.box)).status_code !== "PUBLISHED") throw e; }     // an error, and still it is out: that counts
  await online(k, r, p, id);
}

// ------------------------------------------------------------------ comments
async function first(r: J, p: J) {                                               // our own first comment: a question, and where to follow. No app lets a tool pin it, that is the owner's tap
  const text = (r[`comment_${p.platform}`] ?? "").trim();                        // exactly what stands on the website (app.comment_of, set_texts)
  if (!text || p.commented || !p.remote_id) return; await save(p, { commented: true });
  for (let i = 0; ; i++) try { if (p.platform === "youtube") await yt("POST", "/youtube/v3/commentThreads?part=snippet", JSON.stringify({ snippet: { videoId: p.remote_id, topLevelComment: { snippet: { textOriginal: text } } } })); else await ig(await igKey("instagram"), "POST", `${p.remote_id}/comments`, { message: text }); return; }
    catch (e) { if (i) return await diary(r.channel_id, "post", false, `${r.slug}: the first comment is missing on ${p.platform}: ${(e as Error).message}`); await wait(6); }
}
async function comments(id: string) {                                             // what people wrote. Our own comments are left out; a comment we already answered by hand counts as answered
  const p = (await db("GET", `/rest/v1/posts?id=eq.${id}&select=*`))[0]; if (!p?.remote_id || p.state !== "online") return { done: "nothing to do" }; let L: J[];
  if (p.platform === "youtube") { const me = (await key_("youtube"))?.channel, by = (s: J) => s.authorChannelId?.value === me;
    L = ((await yt("GET", `/youtube/v3/commentThreads?part=snippet,replies&videoId=${enc(p.remote_id)}&order=time&maxResults=100&textFormat=plainText`)).items ?? []).map((t: J) => ({ id: t.id, s: t.snippet.topLevelComment.snippet, r: t.replies?.comments ?? [] })).filter((x: J) => !by(x.s)).map((x: J) => ({ id: x.id, author: x.s.authorDisplayName, text: x.s.textDisplay, at: x.s.publishedAt, mine: x.r.find((c: J) => by(c.snippet))?.snippet.textDisplay ?? null })); }
  else { const k = await igKey("instagram"), by = (c: J) => c.from?.id === k.id || (!!k.name && c.username === k.name);
    L = ((await ig(k, "GET", `${p.remote_id}/comments`, { fields: "id,text,username,timestamp,from,replies{id,text,username,from}", limit: "50" })).data ?? []).filter((c: J) => !by(c)).map((c: J) => ({ id: c.id, author: c.username, text: c.text, at: c.timestamp, mine: (c.replies?.data ?? []).find(by)?.text ?? null })); }
  return { done: "comments", found: L.length, fresh: await rpc("take_comments", { p_post: id, p_list: L }) };
}
async function comment(id: string) {                                              // one reply, one hiding, or one of our replies taken back. claim_comment says yes or gives nothing
  const j = await rpc("claim_comment", { p_comment: id }); if (!j) return { done: "nothing to do" }; const c: J = j.comment, tube = j.post.platform === "youtube", done = (ok: boolean, reply: string | null, why: string | null) => rpc("done_comment", { p_comment: id, p_ok: ok, p_reply: reply, p_why: why });
  try {
    const k = tube ? null : await igKey("instagram"); let said: string | null = null;
    if (c.state === "going") {
      if (c.tries > 1) said = tube ? (await yt("GET", `/youtube/v3/comments?part=snippet&parentId=${enc(c.remote_id)}&maxResults=100&textFormat=plainText`)).items?.find((x: J) => x.snippet.textDisplay.trim() === c.reply.trim())?.id ?? null : ((await ig(k!, "GET", `${c.remote_id}/replies`, { fields: "id,text" })).data ?? []).find((x: J) => (x.text ?? "").trim() === c.reply.trim())?.id ?? null;      // the answer to the last try got lost: was it said already?
      said ??= tube ? (await yt("POST", "/youtube/v3/comments?part=snippet", JSON.stringify({ snippet: { parentId: c.remote_id, textOriginal: c.reply } }))).id : (await ig(k!, "POST", `${c.remote_id}/replies`, { message: c.reply })).id; if (!said) throw new Error("the app gave no answer");
    } else if (c.state === "hiding") { if (tube) await yt("POST", `/youtube/v3/comments/setModerationStatus?id=${enc(c.remote_id)}&moderationStatus=rejected`); else await ig(k!, "POST", c.remote_id, { hide: "true" }); }
    else if (tube) await yt("DELETE", `/youtube/v3/comments?id=${enc(c.reply_id)}`); else await ig(k!, "DELETE", c.reply_id);
    return { done: await done(true, said, null) };
  } catch (e) { const why = String((e as Error).message ?? e).slice(0, 300); if (e instanceof KeyGone) await diary(j.channel, "key", false, `${j.post.platform}: ${why}`); return { done: await done(false, null, why), why }; }
}

// ------------------------------------------------------------------ the work
async function reel(id: string, go: boolean) {
  const till = Date.now() + 110e3, c = await rpc("claim_reel", { p_reel: id, p_go: go }); if (!c) return { done: "nothing to do" }; const r: J = c.reel;
  await Promise.all((c.posts as J[]).map(async (p) => {
    if (p.state === "failed") return; try { await (p.platform === "youtube" ? youtube(r, p, go) : instagram(r, p, go, c.song ?? null, till)); if (go && p.state === "online") await first(r, p); }
    catch (e) {
      const why = String((e as Error).message ?? e).slice(0, 300); if (e instanceof NotYet) return await save(p, { last_error: why }).catch(() => {});
      if (e instanceof KeyGone) await diary(r.channel_id, "key", false, `${p.platform}: ${why}`); const tries = (p.tries ?? 0) + (go ? 1 : 0); await save(p, { tries, last_error: why, ...(tries >= 3 ? { state: "failed" } : {}) }).catch(() => {}); await diary(r.channel_id, "post", false, `${r.slug}: ${p.platform}, ${go ? `try ${tries}` : "preparing"}: ${why}`);      // only real tries count, preparing does not
    } })).finally(() => rpc("release_reel", { p_reel: id }));
  return { done: go ? "out" : "prepared" };
}
async function numbers(id: string) {
  const p = (await db("GET", `/rest/v1/posts?id=eq.${id}&select=*,reels(channel_id,slug)`))[0]; if (!p?.remote_id || p.state !== "online") return { done: "nothing to do" }; let data: J = {};
  if (p.platform === "instagram") { const k = await igKey("instagram"), get = async (m: string) => Object.fromEntries(((await ig(k, "GET", `${p.remote_id}/insights`, { metric: m })).data ?? []).map((x: J) => [x.name, x.total_value?.value ?? x.values?.[0]?.value])); data = await get("views,reach,likes,comments,saved,shares"); for (const m of ["ig_reels_avg_watch_time", "ig_reels_video_view_total_time", "reels_skip_rate", "facebook_views"]) Object.assign(data, await get(m).catch(() => ({}))); }
  else { const v = (await yt("GET", `/youtube/v3/videos?part=statistics&id=${enc(p.remote_id)}`)).items?.[0]; if (!v) throw new Error("the video is no longer on YouTube"); data = { views: +v.statistics.viewCount, likes: +(v.statistics.likeCount ?? 0), comments: +(v.statistics.commentCount ?? 0) };
    const a = await yt("GET", `https://youtubeanalytics.googleapis.com/v2/reports?ids=channel==MINE&startDate=${p.posted_at.slice(0, 10)}&endDate=${iso().slice(0, 10)}&metrics=engagedViews,averageViewDuration,averageViewPercentage,shares,subscribersGained&filters=video==${enc(p.remote_id)}`).catch(() => ({} as J)); (a.columnHeaders ?? []).forEach((h: J, i: number) => { if (a.rows?.[0]) data[h.name] = a.rows[0][i]; }); }
  const v = data, put = (k: string, x: unknown) => { if (x != null && !Number.isNaN(+x)) data[k] = Math.round(+x * 10) / 10; };      // the names the website and the insights analyst use
  put("watch", p.platform === "youtube" ? v.averageViewDuration : v.ig_reels_avg_watch_time != null ? v.ig_reels_avg_watch_time / 1000 : null); put("sends", v.shares); put("saves", v.saved); put("follows", v.subscribersGained); put("skip", v.reels_skip_rate);
  await db("POST", "/rest/v1/numbers", { post_id: p.id, age_hours: Math.round((Date.now() - Date.parse(p.posted_at)) / 36e4) / 10, data }); return { done: "numbers", data };
}
async function keys(channel: string, only?: string[]) {                                            // once a day: do both keys still open the door?
  const c = (await db("GET", `/rest/v1/channels?id=eq.${channel}&select=apps`))[0], out: J = {};
  for (const a of only ?? c?.apps ?? []) try {
    if (a === "youtube") { google.delete(channel); out[a] = (await yt("GET", "/youtube/v3/channels?part=snippet&mine=true")).items?.[0]?.snippet?.customUrl; }
    else { const k = await igKey("instagram"); out[a] = (await ig(k, "GET", k.id, { fields: "username" })).username; if (k.host !== IGF && Date.now() - Date.parse(k.at ?? "2026-01-01") > 6048e5) { const r = await fetch(`${k.host}/refresh_access_token?grant_type=ig_refresh_token&access_token=${enc(k.token)}`), d = await r.json(); if (d.access_token) await rpc("set_channel_key", { p_channel: channel, p_name: "instagram", p_value: { ...k, token: d.access_token, at: iso() } }); else throw new Error("the Instagram key could not be renewed"); } }
  } catch (e) { out[a] = (e as Error).message; await diary(channel, "key", false, `${a}: ${(e as Error).message}`); }
  return out;
}
async function trial(q: J) {                                                       // a rehearsal. Publishing works only on the test account, never on the channel itself
  const k = await igKey(q.key === "test" ? "instagram_test" : "instagram"), who = (await ig(k, "GET", k.id, { fields: "username" })).username, main = (await key_("instagram"))?.id, own = String((await db("GET", `/rest/v1/channels?id=eq.${here()}&select=handle`))[0]?.handle ?? "").replace("@", "").toLowerCase(); if (q.publish && (q.key !== "test" || k.id === main || String(who).toLowerCase() === own)) throw new Error("publishing in a rehearsal is only for the test account");
  if (q.list) return { who, songs: (await songs(k)).slice(0, 25) }; const s: J | null = q.song ? { id: String(q.song) } : null;
  const b = q.box ?? (await pack(k, await sign(q.film), null, q.caption ?? "test", s)).id, st = await ready(k, b, Date.now() + 100e3); if (!q.publish || st.status_code !== "FINISHED") return { who, box: b, song: s, ...st };
  const id = (await ig(k, "POST", `${k.id}/media_publish`, { creation_id: b })).id; return { who, box: b, song: s, id, ...(await ig(k, "GET", id, { fields: "permalink" })) };
}
const LANG: Record<string, string> = { English: "en", Hindi: "hi", Hinglish: "hi", German: "de", Spanish: "es", French: "fr", Portuguese: "pt" };
async function channelOf(b: J) {                                                  // asked in the storeroom, never taken from the caller
  const path = b.kind === "reel" ? `reels?id=eq.${b.reel}&select=c:channels(id,language)` : b.kind === "comment" ? `comments?id=eq.${b.comment}&select=posts(reels(c:channels(id,language)))` : b.kind === "keys" || b.kind === "trial" ? `channels?id=eq.${b.channel}&select=id,language` : `posts?id=eq.${b.post}&select=reels(c:channels(id,language))`;
  const x = (await db("GET", `/rest/v1/${path}`))[0], c = x?.c ?? x?.reels?.c ?? x?.posts?.reels?.c ?? (x?.id ? x : null); if (!c) throw new Error("this channel is not known"); return { id: c.id as string, lang: LANG[c.language] ?? "en" };
}
Deno.serve(async (q) => {
  const token = env("STUDIO_TOKEN"); if (!token || q.headers.get("x-studio") !== token) return new Response("not found", { status: 404 });
  const b: J = await q.json().catch(() => ({})), id = /^[0-9a-f-]{36}$/, job = b.kind === "reel" && id.test(b.reel) ? () => reel(b.reel, b.go === true) : b.kind === "numbers" && id.test(b.post) ? () => numbers(b.post) : b.kind === "comments" && id.test(b.post) ? () => comments(b.post) : b.kind === "comment" && id.test(b.comment) ? () => comment(b.comment) : b.kind === "keys" && /^[a-z0-9_]+$/.test(b.channel) ? () => keys(b.channel, Array.isArray(b.apps) ? b.apps.map(String) : undefined) : b.kind === "trial" && /^[a-z0-9_]+$/.test(b.channel) ? () => trial(b) : null;
  if (!job) return new Response("bad request", { status: 400 }); const run = channelOf(b).then((c) => job_.run(c, job)).catch((e) => ({ error: String((e as Error).message ?? e).slice(0, 400) }));
  // deno-lint-ignore no-explicit-any
  const rt = (globalThis as any).EdgeRuntime; if (b.kind !== "trial" && !b.wait && rt?.waitUntil) { rt.waitUntil(run); return Response.json({ started: true }, { status: 202 }); } return Response.json(await run);
});
