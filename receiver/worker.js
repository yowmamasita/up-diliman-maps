// Takes one building hunt log, keeps it in R2, then posts it to a private Discord channel.
// The log is booked under its id before the post, so a repeated send never posts twice.
const ORIGINS = new Set([
  "https://bensarmiento.com",
  "https://yowmamasita.github.io",
  "http://127.0.0.1:8765",
]);
const KINDS = {
  found: "Found it",
  nosign: "There, but no sign",
  gone: "No building there",
  blocked: "Couldn't reach it",
};
const LIMITS = { title: 120, what: 200, note: 500, nick: 40 };
const MAX_PHOTO = 3_000_000;
const MAX_PHOTOS = 6;
const MAX_BODY = 9_000_000 + 20_000;
const DAILY = 100;

const plain = (s) => s.replace(/[\\*_~`|>[\]()#<@:-]/g, "\\$&");

async function receive(request, env) {
  const ip = request.headers.get("CF-Connecting-IP") || "local";
  if (!(await env.LIMIT.limit({ key: ip })).success) return [429, "Too many logs at once. Try again in a minute."];
  const size = Number(request.headers.get("Content-Length"));
  if (!size) return [411, "Missing length."];
  if (size > MAX_BODY) return [413, "Those photos are too large."];

  let form;
  try { form = await request.formData(); } catch { return [400, "Unreadable log."]; }
  const text = (k) => { const v = form.get(k); return typeof v === "string" ? v.trim() : ""; };
  const log = {};
  for (const k of ["id", "code", "osm", "kind", "seen", ...Object.keys(LIMITS)]) log[k] = text(k);
  if (!/^[0-9a-f-]{36}$/.test(log.id)) return [400, "Bad log id."];
  if (!/^UPD-\d{2,4}$/.test(log.code) || !/^[wr]\d{1,12}$/.test(log.osm)) return [400, "Unknown building."];
  if (!Object.hasOwn(KINDS, log.kind)) return [400, "Unknown answer."];
  if (!/^\d{4}-\d\d-\d\d$/.test(log.seen)) return [400, "Bad date."];
  if (log.kind === "found" && !log.what) return [400, "Say what the building is."];
  for (const [k, max] of Object.entries(LIMITS)) if (log[k].length > max) return [400, `The ${k} is too long.`];

  const photos = [];
  for (const file of form.getAll("photo")) {
    if (typeof file === "string" || !file.size) continue;
    if (photos.length === MAX_PHOTOS) return [413, `Send at most ${MAX_PHOTOS} photos.`];
    if (file.size > MAX_PHOTO) return [413, "That photo is too large."];
    const photo = await file.arrayBuffer();
    const b = new Uint8Array(photo);
    if (b[0] !== 0xff || b[1] !== 0xd8 || b[2] !== 0xff) return [400, "The photo must be a JPEG."];
    photos.push(photo);
  }

  const key = `logs/${log.id}.json`;
  const repeat = async () => {
    if (await env.LOGS.head(`alerted/${log.id}`)) return [200, null, { saved: true, alerted: true }];
    const earlier = await env.LOGS.head(key);
    const settled = await env.LOGS.head(`failed/${log.id}`) || Date.now() - earlier.uploaded > 60000;
    return settled ? [200, null, { saved: true, alerted: false }] : [503, "Still sending. Try again in a minute."];
  };
  if (await env.LOGS.head(key)) return repeat();
  const day = new Date().toISOString().slice(0, 10);
  const today = await env.LOGS.list({ prefix: `day/${day}/`, limit: DAILY });
  if (today.objects.length >= DAILY) return [429, "The hunt has had too many logs today. Try again tomorrow."];

  await Promise.all(photos.map((photo, i) =>
    env.LOGS.put(`photos/${log.id}${i ? "-" + (i + 1) : ""}.jpg`, photo, { httpMetadata: { contentType: "image/jpeg" } })));
  const booked = await env.LOGS.put(
    key,
    JSON.stringify({ ...log, photos: photos.length, received: new Date().toISOString() }),
    { onlyIf: new Headers({ "If-None-Match": "*" }) },
  );
  if (!booked) return repeat();
  await env.LOGS.put(`day/${day}/${log.id}`, "");

  let alerted = false;
  try { alerted = await post(log, photos, env); } catch (e) { console.error("Discord", e.message); }
  await env.LOGS.put(`${alerted ? "alerted" : "failed"}/${log.id}`, "");
  return [200, null, { saved: true, alerted }];
}

async function post(log, photos, env) {
  const field = (name, value, inline = false) => value ? [{ name, value: plain(value), inline }] : [];
  const embed = {
    title: `${log.code} · ${KINDS[log.kind]}`,
    url: `https://bensarmiento.com/up-diliman-maps/hunt.html#${log.code}`,
    description: plain(log.title),
    color: { found: 0x00713a, nosign: 0xb36b00, gone: 0x7b1113, blocked: 0x565e52 }[log.kind],
    fields: [
      ...field("What it is", log.what),
      ...field("Note", log.note),
      ...field("Visited", log.seen, true),
      ...field("Credit", log.nick, true),
      ...field("Building ID", log.osm, true),
      ...field("Photos", photos.length === 1 ? "" : photos.length ? `${photos.length} sent` : "None sent", true),
    ],
    footer: { text: "Log " + log.id },
  };
  // The first photo sits in the card. Discord shows the rest beside it.
  if (photos.length) embed.image = { url: "attachment://photo-1.jpg" };
  const body = new FormData();
  body.set("payload_json", JSON.stringify({ embeds: [embed], allowed_mentions: { parse: [] } }));
  photos.forEach((photo, i) => body.set(`files[${i}]`, new Blob([photo], { type: "image/jpeg" }), `photo-${i + 1}.jpg`));
  const r = await fetch(env.DISCORD_WEBHOOK + "?wait=true", { method: "POST", body, signal: AbortSignal.timeout(30000) });
  if (!r.ok) console.error("Discord answered", r.status);
  return r.ok;
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get("Origin");
    const headers = { Vary: "Origin", "Cache-Control": "no-store" };
    if (new URL(request.url).pathname !== "/log") return new Response("Not found", { status: 404, headers });
    if (!ORIGINS.has(origin)) return new Response("Not allowed", { status: 403, headers });
    headers["Access-Control-Allow-Origin"] = origin;
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: { ...headers, "Access-Control-Allow-Methods": "POST", "Access-Control-Max-Age": "86400" } });
    }
    if (request.method !== "POST") return new Response("POST only", { status: 405, headers });
    let status, error, body;
    try { [status, error, body] = await receive(request, env); }
    catch (e) { console.error(e.message); [status, error] = [500, "The receiver failed. Try again."]; }
    return Response.json(body || { error }, { status, headers });
  },
};
