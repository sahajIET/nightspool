// Sends the studio's emails. Called only by the clock in the database, with its own secret word. Buttons lead to the website; nothing can be approved from an email itself.
import nodemailer from "npm:nodemailer@6.9.16";
const env = (k: string) => Deno.env.get(k) ?? "", U = env("SUPABASE_URL"), SITE = env("STUDIO_SITE"), FROM = env("STUDIO_MAIL"), STUDIO = env("STUDIO_NAME") || "Nightspool";
const KEY = (() => { try { return JSON.parse(env("SUPABASE_SECRET_KEYS")).default; } catch { return env("SUPABASE_SERVICE_ROLE_KEY"); } })();
async function db(m: string, p: string, body?: unknown, extra = {}) { const r = await fetch(U + p, { method: m, headers: { apikey: KEY, ...(KEY.startsWith("sb_") ? {} : { authorization: `Bearer ${KEY}` }), "content-type": "application/json", ...extra }, body: body === undefined ? undefined : JSON.stringify(body) }), t = await r.text(); if (!r.ok) throw new Error(`${p.split("?")[0]} ${r.status} ${t.slice(0, 200)}`); return t ? JSON.parse(t) : null; }
const x = (s: unknown) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));
const btn = (t: string, u: string) => `<p style="margin:22px 0"><a href="${x(u)}" style="background:#0e1116;color:#ffffff;text-decoration:none;font-weight:bold;font-size:17px;padding:15px 24px;border-radius:12px;display:inline-block">${x(t)}</a></p>`;
const box = (t: string, s: string) => `<p style="font-size:14px;font-weight:bold;margin:22px 0 6px">${x(t)}</p><div style="background:#f1f3f6;border-radius:12px;padding:14px 16px;font-size:16px;line-height:1.45;white-space:pre-wrap">${x(s)}</div>`;
const page = (title: string, inner: string) => `<div style="font-family:Helvetica,Arial,sans-serif;max-width:520px;margin:0 auto;padding:26px 18px;color:#0e1116"><h1 style="font-size:25px;line-height:1.15;margin:0 0 10px">${x(title)}</h1>${inner}</div>`;
const p = (t: string) => `<p style="font-size:16.5px;line-height:1.5;margin:0 0 12px">${x(t)}</p>`;
type Mail = { subject: string; html: string } | null;
type Post = { commented?: boolean; platform: string; state: string; url: string | null; last_error: string | null; song?: { title?: string; artist?: string } | null };
const NAME: Record<string, string> = { instagram: "Instagram", youtube: "YouTube" };

const backups = (ch: string) => db("GET", `/rest/v1/reels?channel_id=eq.${ch}&state=eq.backup&order=created_at,id&select=title`);
const local = (d: string | Date, tz: string) => { const [a, b] = new Intl.DateTimeFormat("sv-SE", { timeZone: tz, dateStyle: "short", timeStyle: "short" }).format(new Date(d)).split(" "); return { day: a, at: b }; };
const clock = (t: string) => `${+t.slice(0, 2) % 12 || 12}:${t.slice(3, 5)} ${+t.slice(0, 2) < 12 ? "am" : "pm"}`;
type Channel = { timezone: string; post_times: string[]; special: Record<string, string[]>; starts_on: string | null; apps: string[] };
const channel = async (ch: string): Promise<Channel> => (await db("GET", `/rest/v1/channels?id=eq.${ch}&select=timezone,post_times,special,starts_on,apps`))[0];
async function write(kind: string, ch: string, ref: string): Promise<Mail> {
  if (kind === "topics") {
    const T = await db("GET", `/rest/v1/topics?channel_id=eq.${ch}&offered_for=eq.${ref}&state=in.(offered,chosen)&order=score.desc.nullslast`);
    if (!T.length) {                                                          // enough reels are planned, or the Mac was silent
      const c = (await db("GET", `/rest/v1/channels?id=eq.${ch}&select=stock`))[0], R = await db("GET", `/rest/v1/reels?channel_id=eq.${ch}&or=(and(state.eq.approved,slot.gt.${new Date().toISOString()}),and(state.eq.waiting,for_backup.is.false))&select=id`);
      if (c && R.length >= c.stock) return { subject: "Enough reels are ready", html: page("No topics tonight", p(`${R.length} reels are planned or wait for your yes. That is enough for now, so your Mac makes no new one tonight. Topics come back when a place gets free.`) + btn("Open the calendar", `${SITE}/#calendar`)) };
    }
    if (!T.length) return { subject: "No topics tonight", html: page("No topics tonight", p("Your Mac did not send any topics. It is probably asleep or has no internet. Nothing is lost: open it and the studio goes on.")) };
    const n = await db("POST", "/rest/v1/rpc/night_plan", { p_channel: ch, p_day: ref }), want = n?.want ?? 2, shut = n ? clock(local(n.closes, n.timezone).at) : "1:15 am";
    const set = T.filter((t: Record<string, string>) => t.state === "chosen"), todo = want - set.length, few = ["", "one", "two", "three", "four", "five"][Math.max(0, todo)];      // chosen before from the saved ones
    if (todo <= 0) return { subject: "Your topics for tonight are chosen", html: page("All set, sleep well", set.map((t: Record<string, string>) => p(t.question)).join("") + btn("Look at them", `${SITE}/#topics`)) };
    return { subject: `Tonight's ${T.length} topics`, html: page(`Tap ${todo === 1 ? "one topic" : `${few} topics`}, then sleep`, T.map((t: Record<string, string>) => `<div style="border-top:1px solid #d9dde2;padding:13px 0"><b style="font-size:18px;line-height:1.3">${x(t.score ?? "")}&nbsp; ${x(t.question)}</b>${t.state === "chosen" ? " (chosen)" : t.tag ? ` <span style="font-size:14px;color:#8a5a00">${x(t.tag)}</span>` : ""}<br><span style="font-size:15.5px;line-height:1.45;color:#59616c">${x(t.surprise)}</span></div>`).join("") + btn(`Choose ${few}`, `${SITE}/#topics`) + p(`If you fall asleep first, ${todo === 1 ? "the best score is" : `the ${few} best scores are`} taken at ${shut}. The numbers are estimates.`)) };
  }
  if (kind === "asleep") return { subject: "Your Mac is asleep", html: page("Your Mac is asleep", p("Topics are chosen, but your Mac is not working on them. If you are still awake: open it and plug it in. If not, no reel is made tonight and nothing else happens.")) };
  if (kind === "reels" || kind === "reminder") {
    const R = await db("GET", `/rest/v1/reels?channel_id=eq.${ch}&state=eq.waiting&for_backup=is.false&select=title,note,post_on&order=created_at.desc`), late = kind === "reminder"; if (late && !R.length) return null;
    const spare = (await backups(ch))[0]?.title, c = await channel(ch), day = ref.slice(0, 10), today = !(c.starts_on && c.starts_on > day) && R.some((r: { post_on: string | null }) => !r.post_on || r.post_on <= day);
    const times = (c.special?.[day] ?? c.post_times).map((t) => t.slice(0, 5)).sort(), noon = Date.parse(`${day}T12:00:00Z`), plan = await db("GET", `/rest/v1/reels?channel_id=eq.${ch}&state=eq.approved&slot=gte.${new Date(noon - 1296e5).toISOString()}&slot=lte.${new Date(noon + 1296e5).toISOString()}&select=title,slot`);
    const on: Record<string, string> = Object.fromEntries(plan.map((r: { title: string; slot: string }) => [local(r.slot, c.timezone), r.title] as const).filter(([l]: [{ day: string; at: string }, string]) => l.day === day).map(([l, t]: [{ day: string; at: string }, string]) => [l.at, t]));      // what stands in today's places
    const h = ref.slice(11), next = late ? (h ? `${h.slice(0, 2)}:${h.slice(2)}` : times[0]) : times.find((t) => !on[t]), taken = next && on[next], T = next && clock(next);      // the posting time this email is about
    const silence = !T ? "" : taken ? `Without your answer this one waits. At ${T} "${taken}" goes out, which you approved.` : spare ? `No answer by ${T}: your backup "${spare}" goes out instead, and this one keeps waiting.` : `No answer by ${T}: nothing is posted, because you have no backup reel.`;
    if (!R.length) { const ok = await db("GET", `/rest/v1/reels?channel_id=eq.${ch}&state=eq.approved&select=id`); return { subject: "No new reel today", html: page("No new reel today", p(ok.length ? `Nothing waits for you. ${ok.length} approved ${ok.length === 1 ? "reel is" : "reels are"} still on the way.` : "Nothing was finished last night, and no approved reel is left."), ) + "" }; }
    return { subject: late ? `${T} is near and your answer is missing` : R.length === 1 ? "1 reel waits for you" : `${R.length} reels wait for you`, html: page(late ? "Your answer is missing" : times[0] <= "12:00" ? "Good morning" : "New from your studio", R.map((r: Record<string, string>) => `<p style="font-size:18px;font-weight:bold;line-height:1.3;margin:0 0 8px">${x(r.title)}</p>`).join("") + btn("Watch and decide", `${SITE}/#reels`) + p(late ? `${silence} This is the only reminder for ${T}.` : `Approve, Change or Skip. Nothing is posted without your yes.${today && silence ? " " + silence : ""}`)) };
  }
  if (kind === "post" || kind === "failed") {                                 // what has to be posted by hand: everything the studio does not post itself, or what did not work
    const r = (await db("GET", `/rest/v1/reels?id=eq.${ref}&select=*`))[0], c = await channel(ch), P: Post[] = await db("GET", `/rest/v1/posts?reel_id=eq.${ref}&select=platform,state,url,last_error`), broken = P.filter((q) => q.state === "failed");
    const apps = kind === "failed" ? broken.map((q) => q.platform) : ["instagram", "youtube"].filter((a) => !(c.apps ?? []).includes(a)); if (!r || !apps.length || (kind === "failed" ? r.state !== "failed" : !["approved", "posting", "posted"].includes(r.state))) return null;
    const said = (await db("GET", `/rest/v1/decisions?reel_id=eq.${ref}&answer=eq.yes&order=at.desc,id.desc&limit=1&select=backup`))[0], left = said?.backup ? (await backups(ch)).length : 0;
    const why = kind === "failed" ? broken.map((q) => p(`${NAME[q.platform]} did not take the reel, after three tries. The reason: ${q.last_error ?? "unknown"}.`)).join("") + P.filter((q) => q.state === "online").map((q) => p(`${NAME[q.platform]} worked, it is online there.`)).join("") + p(`Please post it on ${apps.map((a) => NAME[a]).join(" and ")} by hand. Everything you need is here.`)
      : said?.backup ? p(`No approved reel was ready for ${clock(local(r.slot, c.timezone).at)}, so your backup goes out. ${left ? `${left} more ${left === 1 ? "backup is" : "backups are"} ready.` : "It was your last backup. Keep a new one on the website, under Backup."}`) : "";
    const sign = async (path: string, as: string) => `${U}/storage/v1${(await db("POST", `/storage/v1/object/sign/films/${path}`, { expiresIn: 86400 })).signedURL}&download=${encodeURIComponent(as)}`, only = apps.length === 1 ? ` on ${NAME[apps[0]]}` : "";
    const title = kind === "failed" ? `Not posted on ${apps.map((a) => NAME[a]).join(" and ")}` : `Time to post${only}`;
    return { subject: `${title}: ${r.title}`, html: page(title, p(r.title) + why + btn("1. Save the film", await sign(r.film_path, `${r.slug}.mp4`)) + (r.cover_paths[r.cover - 1] ? btn("2. Save the cover", await sign(r.cover_paths[r.cover - 1], `${r.slug}_cover.jpg`)) : "") + p("The two buttons work for 24 hours.")
      + (apps.includes("instagram") ? box("Instagram caption", r.caption) + (r.comment_instagram ? box("Instagram first comment, then pin it", r.comment_instagram) : "") : "") + (apps.includes("youtube") ? box("YouTube title", r.youtube_title) + box("YouTube description", r.youtube_description) + (r.comment_youtube ? box("YouTube first comment, then pin it", r.comment_youtube) : "") : "")) };
  }
  if (kind === "posted") {
    const r = (await db("GET", `/rest/v1/reels?id=eq.${ref}&select=title,state`))[0]; if (r?.state !== "posted") return null; const P: Post[] = await db("GET", `/rest/v1/posts?reel_id=eq.${ref}&state=eq.online&order=platform&select=platform,state,url,last_error,song,commented`), s = P.find((q) => q.song?.title)?.song;
    return { subject: `Live: ${r.title}`, html: page("Your reel is live", p(r.title) + P.filter((q) => q.url).map((q) => btn(`Live on ${NAME[q.platform]}`, q.url!)).join("") + (P.some((q) => q.commented) ? p("Our first comment is already there. Please pin it: on Instagram press and hold the comment, on YouTube tap the three dots next to it, then choose Pin.") : "") + (s ? p(`Trending song on Instagram: ${s.title}${s.artist ? `, ${s.artist}` : ""}.`) : "")) };
  }
  if (kind === "key") { const e = (await db("GET", `/rest/v1/events?channel_id=eq.${ch}&kind=eq.key&ok=is.false&order=at.desc&limit=1&select=detail`))[0]; if (!e) return null; const a = NAME[e.detail.split(":")[0]] ?? "One app", helper = (await db("GET", `/rest/v1/pulse?channel_id=eq.${ch}&select=data`).catch(() => []))[0]?.data?.engine?.name ?? "Claude Code"; return { subject: `${a} asks you to log in again`, html: page(`${a} asks you to log in again`, p(`The studio cannot post on ${a} right now, because its key no longer works. Open ${helper} on your Mac and write: connect ${a} again.`) + p(`What ${a} said: ${e.detail.split(": ").slice(1).join(": ")}`)) }; }
  throw new Error("unknown kind");
}

// the invitation: the code stands only in this email. The address gets a door to the login at the same moment, because sign-ups are closed
async function invited(ch: string, ref: string, code: string): Promise<{ email: string; mail: Mail }> {
  const i = (await db("GET", `/rest/v1/invites?id=eq.${ref}&channel_id=eq.${ch}&state=eq.open&select=email,share,people(name),channels(name,handle)`))[0]; if (!i || !/^[A-Z2-9]{5}-[A-Z2-9]{5}$/.test(code)) throw new Error("this invitation is not open");
  await db("POST", "/auth/v1/admin/users", { email: i.email, email_confirm: true }).catch((e) => { if (!/registered|exists/i.test((e as Error).message)) throw e; });
  const full = `${new URL(U).hostname.split(".")[0]}-${code}`;                 // the first part says which studio, so the code works on every Nightspool website
  const by = i.people?.name ?? "The owner", share = `${+i.share} %`;
  return { email: i.email, mail: { subject: `${by} invites you to ${i.channels.name}`, html: page(`Join ${i.channels.name}`, p(`${by} invites you to the channel ${i.channels.name} (${i.channels.handle}). Your share is ${share}, and you also become admin.`)
    + `<p style="font-size:14px;font-weight:bold;margin:22px 0 6px">Your invitation code</p><p style="font-size:19px;font-weight:bold;margin:0 0 6px;word-break:break-all;font-family:Menlo,Consolas,monospace">${x(full)}</p>` + btn("Join", `${SITE}/#join/${full}`) + p(`You have your own ${STUDIO}? Then write this code on your own website instead, under "Join a channel". The channel appears there next to yours.`) + p("The code works for 14 days, only with this email address.") + p("You do not know this person? Then do nothing.")) } };
}

Deno.serve(async (q) => {
  const token = env("STUDIO_TOKEN"); if (!token || q.headers.get("x-studio") !== token) return new Response("not found", { status: 404 });
  const { kind, channel, ref, test, code } = await q.json(), name = `${kind}:${channel}:${ref}`, trial = test === true;
  if (!/^[a-z0-9_]+$/.test(channel) || !/^[0-9a-f-]{10,36}$/.test(ref)) return new Response("bad request", { status: 400 });
  if (!trial && !(await db("POST", "/rest/v1/rpc/claim_mail", { p_name: name }))) return Response.json({ sent: 0, why: "already sent" });
  try {
    const guest = kind === "invite" ? await invited(channel, ref, String(code ?? "")) : null, mail = guest ? guest.mail : await write(kind, channel, ref); let to: string[] = [FROM];
    if (guest && !trial) to = [guest.email];
    else if (mail && !trial) to = (await db("GET", `/rest/v1/channel_people?channel_id=eq.${channel}&role=in.(owner,approver)&select=people(email)`)).map((c: { people: { email: string } }) => c.people.email);
    const own = await db("POST", "/rest/v1/rpc/channel_key", { p_channel: channel, p_name: "gmail" }).catch(() => null), box = own?.user && own?.password ? own : { user: FROM, password: env("STUDIO_SMTP_PASS") };      // the channel's own Gmail, else the one of the studio
    if (mail) { const s = nodemailer.createTransport({ host: "smtp.gmail.com", port: 465, secure: true, auth: { user: box.user, pass: box.password } }); for (const a of to) await s.sendMail({ from: `${STUDIO} <${box.user}>`, to: a, subject: (trial ? "[test] " : "") + mail.subject, html: mail.html }); s.close(); }
    if (!trial) { await db("PATCH", `/rest/v1/mails?name=eq.${encodeURIComponent(name)}`, { sent_at: new Date().toISOString(), last_error: null }); if (mail) await db("POST", "/rest/v1/events", { channel_id: channel, kind: "mail", detail: `email sent: ${mail.subject}` }); }
    return Response.json({ sent: mail ? to.length : 0, subject: mail?.subject });
  } catch (e) {
    const why = String((e as Error).message ?? e).slice(0, 300);
    if (!trial) { await db("PATCH", `/rest/v1/mails?name=eq.${encodeURIComponent(name)}`, { last_error: why }).catch(() => {}); await db("POST", "/rest/v1/events", { channel_id: channel, kind: "mail", ok: false, detail: `email "${kind}" failed: ${why}` }).catch(() => {}); }
    return Response.json({ error: why }, { status: 500 });
  }
});
