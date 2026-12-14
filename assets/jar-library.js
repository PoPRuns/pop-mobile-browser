/* PoP Mobile — browser-owned JAR library; manually imported files are SHA-256 verified before caching. */
(() => {
  'use strict';
  const CACHE_NAME = 'pop-mobile-verified-jars-v1';
  const MAX_BYTES = 8 * 1024 * 1024;
  const HASH = /^[a-f0-9]{64}$/;
  // #92: These exact builds are absent from the J2ME index but included
  // in the legacy speedrun.com resource. Do not infer this from missing metadata.
  const LEGACY_RESOURCE_HASHES = new Set([
    'd4f915ad4ab035d68c5c312be5e743f378bbc09b7df09361c86d6554182455c3', // sot A8BAB5B9
    'e86df5a172aa6cee793ad0df449d9fe104662ce8342159ffc61a3e03a10cdba6', // ww C89A5F96
    'd691f257ab0fd7f71eecb0b8a8aa6b78118f5a24c138d8ffda87c7021a7880e9', // t2t FAFECD5C
    '38a65a812ad6224c23b256ff99161aee1f678d1c0c4e44670e4261b825936dc5', // classic 8E521AF5
    'fb7cbac42bdd3a1d7c50df3661cfa0cb2622baf4ab3b61d75e90699c8f213ce8', // 2008 72001488
    '36e45f8db8c308f49e898f22aeea673ed560145353c0ffc2c23673cfe189ca40', // tfs 807E21BB
  ]);
  const LEGACY_RESOURCE_URL = 'https://www.speedrun.com/pop_mobile/resources/02zly';
  let workerPromise;

  function jarRequest(sha) {
    if (!HASH.test(sha)) throw new Error('Invalid SHA-256');
    return new Request(new URL('emulator/jar/' + sha + '.jar', document.baseURI).href);
  }

  // A registered, ACTIVE worker is sufficient for a *new* emulator iframe.
  // The outer catalogue page need not have a controller: Firefox can report
  // navigator.serviceWorker.controller === null on the first visit or after a
  // hard reload (Ctrl+Shift+R), even though new in-scope frames are controlled.
  async function ensureWorker() {
    if (!('serviceWorker' in navigator) || !('caches' in window) || !crypto.subtle) {
      throw new Error('Browser storage needs a secure origin (HTTPS or localhost), Service Workers, Cache Storage and Web Crypto.');
    }
    if (!workerPromise) {
      workerPromise = (async () => {
        const script = new URL('sw-jar.js', document.baseURI);
        const scope = new URL('./', document.baseURI);
        const registration = await navigator.serviceWorker.register(script.href, {
          scope: scope.pathname
        });
        // `ready` resolves when the registration serving this page has an
        // active worker. Bound the wait: disabled SW/storage must not leave
        // the Play button spinning forever.
        const ready = await Promise.race([
          navigator.serviceWorker.ready,
          new Promise((_, reject) => setTimeout(() =>
            reject(new Error('Service worker did not activate. Check Firefox Settings → Privacy & Security, or try a normal Ctrl+R refresh.')), 12000))
        ]);
        const active = registration.active || ready.active;
        if (!active || active.scriptURL !== script.href ||
            new URL(registration.scope).href !== scope.href) {
          throw new Error('The JAR service worker is not the active worker for this website. Check browser site storage and reload normally.');
        }
        return true;
      })().catch(error => { workerPromise = null; throw error; });
    }
    return workerPromise;
  }

  async function cached(build) {
    const cache = await caches.open(CACHE_NAME);
    const response = await cache.match(jarRequest(build.sha256));
    if (!response?.ok || response.headers.get('X-PoP-Verified-SHA256') !== build.sha256 ||
        Number(response.headers.get('X-PoP-JAR-Size')) !== Number(build.size)) return false;
    // Check the actual cached byte length too: a metadata-only hit is unsafe.
    return (await response.blob()).size === Number(build.size);
  }

  async function reachableLocal(build) {
    // Used only for server-matched JARs. Never probe a browser-cached JAR
    // through the outer page: it can be uncontrolled after Firefox hard reloads
    // even though the new emulator iframe will be controlled by the worker.
    try {
      const response = await fetch(new Request(jarRequest(build.sha256), {method: 'HEAD', cache: 'no-store'}));
      if (!response.ok) return {ok:false,reason:`HTTP ${response.status}`};
      if (Number(response.headers.get('Content-Length')) !== Number(build.size)) {
        return {ok:false,reason:'unexpected file size'};
      }
      return {ok:true};
    } catch (error) {
      return {ok:false,reason:String(error?.message || error)};
    }
  }

  async function forget(build) {
    return (await caches.open(CACHE_NAME)).delete(jarRequest(build.sha256));
  }

  function verifyInfo(build) {
    const size = Number(build.size);
    if (!HASH.test(build.sha256) || !Number.isSafeInteger(size) || size < 4 || size > MAX_BYTES) {
      throw new Error('Invalid catalogue size or SHA-256');
    }
    return size;
  }

  function hasGameJarSignature(bytes) {
    // Some archived JARs retain this MIME header before the ZIP local header.
    // Accept only this known prefix, not arbitrary data before a ZIP signature.
    const prefix = 'Content-Type: application/x-zip-compressed\r\n\r\n';
    const zipAt = offset => bytes.length >= offset + 4 &&
      bytes[offset] === 80 && bytes[offset + 1] === 75 &&
      bytes[offset + 2] === 3 && bytes[offset + 3] === 4;
    return zipAt(0) || (zipAt(prefix.length) &&
      Array.from(prefix).every((c, i) => bytes[i] === c.charCodeAt(0)));
  }

  async function storeBytes(build, bytes) {
    await ensureWorker();
    const size = verifyInfo(build);
    if (bytes.byteLength !== size) throw new Error(`Wrong file size: expected ${size} bytes, got ${bytes.byteLength}`);
    if (!hasGameJarSignature(new Uint8Array(bytes)))
      throw new Error('This is not a JAR/ZIP file');
    const digest = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)))
      .map(n => n.toString(16).padStart(2, '0')).join('');
    if (digest !== build.sha256) throw new Error(`SHA-256 mismatch (downloaded ${digest.slice(0, 16)}…, expected ${build.sha256.slice(0, 16)}…). No file was cached.`);
    const cache = await caches.open(CACHE_NAME);
    const blob = new Blob([bytes], {type: 'application/java-archive'});
    await cache.put(jarRequest(build.sha256), new Response(blob, {headers: {
      'Content-Type': 'application/java-archive',
      'X-PoP-Verified-SHA256': build.sha256,
      'X-PoP-JAR-Size': String(size)
    }}));
    return {sha256: digest, size};
  }

  async function storeFile(build, file) {
    if (!file || file.size !== verifyInfo(build))
      throw new Error(`Wrong file size: expected ${build.size} bytes, got ${file?.size ?? 'no file'}.`);
    return storeBytes(build, await file.arrayBuffer());
  }

  function jarSourceLink(build) {
    if (!HASH.test(build.sha256)) throw new Error('Invalid SHA-256');
    if (LEGACY_RESOURCE_HASHES.has(build.sha256)) {
      return {href: LEGACY_RESOURCE_URL, label: 'Find JAR ↗'};
    }
    return {
      href: `https://toca-1.github.io/new-j2me-software-archive-search/?sha256=${build.sha256}`,
      label: 'Find JAR on the J2ME index ↗'
    };
  }

  window.PoPJarLibrary = Object.freeze({ ensureWorker, cached, reachableLocal, forget, storeBytes, storeFile, jarSourceLink });
})();
