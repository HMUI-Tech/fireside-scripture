// Opens a locked page. The password never leaves this device; the page is unlocked here.
(async () => {
  const SALT = '__SALT__', ROUNDS = Number('__ROUNDS__'), NAME = `key-${SALT}`;
  const $ = (id) => document.getElementById(id), bytes = (b64) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
  const store = (s, value) => { try { return value === undefined ? s().getItem(NAME) : s().setItem(NAME, value); } catch { return null; } };
  const kept = store(() => sessionStorage) ?? store(() => localStorage);

  const open = async (raw, sealed) => {
    const key = await crypto.subtle.importKey('raw', raw, 'AES-GCM', false, ['decrypt']);
    const zipped = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: sealed.slice(0, 12) }, key, sealed.slice(12));
    return new Response(new Blob([zipped]).stream().pipeThrough(new DecompressionStream('gzip'))).text();
  };
  const show = async (raw) => {
    const html = await open(raw, bytes($('sealed').textContent));
    window.unlockData = (buffer) => open(raw, new Uint8Array(buffer));
    document.open(); document.write(html); document.close();
    const go = () => { const at = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1))); if (at) at.scrollIntoView(); };
    if (document.readyState === 'complete') go(); else addEventListener('load', go, { once: true });
  };
  if (kept) { try { return await show(bytes(kept)); } catch { /* an old key: ask again */ } }

  $('door').hidden = false; $('p').focus();
  $('f').addEventListener('submit', async (event) => {
    event.preventDefault(); $('m').textContent = 'Opening …';
    const material = await crypto.subtle.importKey('raw', new TextEncoder().encode($('p').value.trim()), 'PBKDF2', false, ['deriveBits']);
    const raw = new Uint8Array(await crypto.subtle.deriveBits({ name: 'PBKDF2', hash: 'SHA-256', salt: bytes(SALT), iterations: ROUNDS }, material, 256));
    const text = btoa(String.fromCharCode(...raw)), keep = $('k').checked;
    try { await open(raw, bytes($('sealed').textContent)); } catch { $('m').textContent = 'That password does not work. Please check it and try again.'; return; }
    store(() => sessionStorage, text); if (keep) store(() => localStorage, text);
    await show(raw);
  });
})();
