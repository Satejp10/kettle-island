// Fetches world.png and turns its bytes back into columns of numbers.
// The world travels as a grey picture because every web host serves pictures as they are.

export async function fetchWorld(url, size, onBytes) {
  const res = await fetch(url);
  if (!res.ok) throw new Error('world.png did not arrive (' + res.status + ')');
  const all = new Uint8Array(size + 65536), reader = res.body.getReader();
  let parts = null, got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    if (!parts && got + value.length <= all.length) all.set(value, got);
    else { parts ||= [all.slice(0, got)]; parts.push(value); }
    got += value.length;
    onBytes(got, Math.max(size, got));
  }
  const file = parts ? new Uint8Array(await new Blob(parts).arrayBuffer()) : all.subarray(0, got);
  return unpack(await pixels(file));
}

// Pixels are read straight from the file: some browsers change them a little when a page reads them back from a canvas.
async function pixels(f) {
  const v = new DataView(f.buffer, f.byteOffset, f.byteLength), W = v.getUint32(16), H = v.getUint32(20), z = [];
  for (let o = 8; o < f.length;) {
    const n = v.getUint32(o);
    if (v.getUint32(o + 4) === 0x49444154) z.push(f.subarray(o + 8, o + 8 + n));
    o += 12 + n;
  }
  const raw = new Uint8Array(await new Response(new Blob(z).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());
  const out = new Uint8Array(W * H);
  for (let y = 0; y < H; y++) out.set(raw.subarray(y * (W + 1) + 1, (y + 1) * (W + 1)), y * W);
  return out;
}

function unpack(b) {
  const n0 = new DataView(b.buffer).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(b.subarray(4, 4 + n0))), c = {};
  let o = 4 + n0;
  for (const [name, n, bits, step, grid] of head.cols) {
    const out = bits === 8 ? new Uint8Array(n) : bits === 16 ? new Uint16Array(n) : new Uint32Array(n), k = bits / 8, mask = bits === 8 ? 255 : bits === 16 ? 65535 : 16777215;
    const p0 = o, p1 = o + n, p2 = o + 2 * n;
    const get = k === 1 ? (i) => b[p0 + i] : k === 2 ? (i) => (b[p0 + i] << 8) | b[p1 + i] : (i) => (b[p0 + i] << 16) | (b[p1 + i] << 8) | b[p2 + i];
    if (step === 0) for (let i = 0; i < n; i++) out[i] = get(i);
    else if (step === 1) {
      let v = 0;
      for (let i = 0; i < n; i++) { const d = get(i); v = (v + (d & 1 ? -((d + 1) >> 1) : d >> 1)) & mask; out[i] = v; }
    } else {
      for (let i = 0; i < n; i++) {
        const d = get(i), x = i % grid, l = x ? out[i - 1] : 0, u = i >= grid ? out[i - grid] : 0, ul = x && i >= grid ? out[i - grid - 1] : 0;
        out[i] = (l + u - ul + (d & 1 ? -((d + 1) >> 1) : d >> 1)) & mask;
      }
    }
    o += k * n;
    c[name] = out;
  }
  return { head, c };
}

// Triangles are stored as the distance below the highest corner used so far.
export function corners(a, from, n, Kind) {
  const out = new Kind(n);
  let top = 0;
  for (let i = 0; i < n; i++) { const v = top - a[from + i]; out[i] = v; if (v === top) top++; }
  return out;
}
