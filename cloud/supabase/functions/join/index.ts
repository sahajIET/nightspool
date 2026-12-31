// The door for invited people: email and invitation code become a login, without a second code. Everything else is decided in the database (check_invite, accept_invite).
// deno-lint-ignore-file no-explicit-any
const env = (k: string) => Deno.env.get(k) ?? "", U = env("SUPABASE_URL");
const KEY = (() => { try { return JSON.parse(env("SUPABASE_SECRET_KEYS")).default; } catch { return env("SUPABASE_SERVICE_ROLE_KEY"); } })();
const api = async (path: string, body: unknown) => {
  const r = await fetch(U + path, { method: "POST", headers: { apikey: KEY, ...(KEY.startsWith("sb_") ? {} : { authorization: `Bearer ${KEY}` }), "content-type": "application/json" }, body: JSON.stringify(body) }), t = await r.text();
  if (!r.ok) throw new Error(`${path} ${r.status} ${t.slice(0, 160)}`);
  return t ? JSON.parse(t) : null;
};
// the public key of this studio: with it another studio's website can knock here. It opens nothing by itself
const PUBLIC = (() => { try { return JSON.parse(env("SUPABASE_PUBLISHABLE_KEYS")).default; } catch { return env("SUPABASE_ANON_KEY"); } })();
const CORS = { "access-control-allow-origin": "*", "access-control-allow-headers": "content-type, apikey, authorization, x-client-info", "access-control-allow-methods": "POST, OPTIONS" };
const say = (status: number, body: unknown) => Response.json(body, { status, headers: CORS });
const NO = "This code does not work. Look at the newest invitation, and use the address it was sent to";

export async function join(q: Request): Promise<Response> {
  if (q.method === "OPTIONS") return new Response(null, { headers: CORS });
  if (q.method !== "POST") return say(405, { error: "not here" });
  const b: any = await q.json().catch(() => ({})), email = String(b?.email ?? "").trim().toLowerCase(), code = String(b?.code ?? "");
  if (!/^[^@\s<>"]{1,100}@[^@\s<>"]{1,150}$/.test(email) || code.replace(/[^A-Za-z0-9]/g, "").length !== 10) return say(400, { error: NO });
  try {
    if (!(await api("/rest/v1/rpc/check_invite", { p_email: email, p_code: code }))) return say(400, { error: NO });
    await api("/auth/v1/admin/users", { email, email_confirm: true }).catch((e) => { if (!/registered|exists/i.test(e.message)) throw e; });
    const link = await api("/auth/v1/admin/generate_link", { type: "magiclink", email }), token = link?.hashed_token ?? link?.properties?.hashed_token;
    return token ? say(200, { token_hash: token, key: PUBLIC }) : say(500, { error: "That did not work. Please try again" });
  } catch (e) {
    console.error((e as Error).message);
    return say(500, { error: "That did not work. Please try again" });
  }
}
Deno.serve(join);
