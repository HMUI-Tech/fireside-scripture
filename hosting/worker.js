// Cloudflare Pages runs this before every request: no password, no page.
// tools/deploy.py puts the password's fingerprint below. The password itself is never stored here.
const PASSWORD_HASH = '__PASSWORD_HASH__';

const sha256 = async (text) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text)))]
  .map((b) => b.toString(16).padStart(2, '0')).join('');

// Compares every character, so the time taken gives nothing away.
const same = (a, b) => {
  let diff = a.length ^ b.length;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i % b.length);
  return diff === 0;
};

function givenPassword(request) {
  const [scheme, value] = (request.headers.get('Authorization') ?? '').split(' ');
  if (scheme !== 'Basic' || !value) return null;
  try {
    const text = new TextDecoder().decode(Uint8Array.from(atob(value), (c) => c.charCodeAt(0)));
    return text.slice(text.indexOf(':') + 1);      // any user name is accepted
  } catch { return null; }
}

const privately = (response) => {
  const out = new Response(response.body, response);
  out.headers.set('X-Robots-Tag', 'noindex, nofollow');
  out.headers.set('Cache-Control', 'private, max-age=300');
  out.headers.set('Referrer-Policy', 'no-referrer');
  out.headers.set('X-Content-Type-Options', 'nosniff');
  out.headers.set('X-Frame-Options', 'DENY');
  return out;
};

export default {
  async fetch(request, env) {
    if (!/^[0-9a-f]{64}$/.test(PASSWORD_HASH)) return new Response('This site has no password set, so it stays closed.', { status: 503 });
    const password = givenPassword(request);
    if (password === null || !same(await sha256(password.trim()), PASSWORD_HASH)) {
      return new Response('This is a private draft. Please ask Hilary for the password.', {
        status: 401, headers: { 'WWW-Authenticate': 'Basic realm="Fireside Scripture, private draft", charset="UTF-8"', 'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex' } });
    }
    return privately(await env.ASSETS.fetch(request));
  },
};
