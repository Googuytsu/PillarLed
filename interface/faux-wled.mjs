// Quatre faux modules WLED, pour essayer la page sans matériel : node interface/faux-wled.mjs
// Puis, dans la page, partie « Modules », ajouter 127.0.0.1:8101 et chercher les autres.
// Le quatrième imite un panneau HUB75 de 64 x 64. /essai montre ce que chaque module a reçu.
import http from 'node:http'; import { createHash } from 'node:crypto';
const PORTS = [8101, 8102, 8103, 8104], EFFETS = ['Solid', 'Blink', 'Strobe', 'RSVD', 'Rainbow', 'GEQ', 'Metaballs'];
const INFOS = ['', '', '', '', '!,!;;!', 'Fade speed;!,,Peaks;!;2f;c1=255', '!;;!;2'], PALETTES = ['Default', '* Random Cycle', '* Color 1', '* Colors 1&2', '* Color Gradient', '* Colors Only', 'Party', 'Cloud', 'Lava', 'Ocean', 'Forest', 'Rainbow'];
for (const port of PORTS) {
  const cote = port === 8104 ? 64 : 16, etat = { on: true, bri: 128, seg: { fx: 0, sx: 128, pal: 0, col: [[255, 160, 0], [0, 0, 0]] } };
  const recu = { json: [], images: 0, paquets: 0, trop: 0, px: Buffer.alloc(cote * cote * 3) }; let vuImage = 0;
  const info = () => ({ ver: '16.1.0', brand: 'WLED', name: 'PillarLed ' + (port - 8100), mac: 'a0b1c2d3e4' + (port - 8100).toString(16).padStart(2, '0'), leds: { count: cote * cote, matrix: { w: cote, h: cote } }, live: Date.now() - vuImage < 2500 });
  const serveur = http.createServer((q, r) => {
    const rep = { '/json/info': info, '/json/eff': () => EFFETS, '/json/fxdata': () => INFOS, '/json/pal': () => PALETTES, '/json/si': () => ({ state: etat, info: info() }),
      '/json/nodes': () => ({ nodes: PORTS.filter(p => p !== port).map(p => ({ name: 'PillarLed', ip: '127.0.0.1:' + p })) }), '/essai': () => ({ ...recu, px: [...recu.px], etat }) }[q.url];
    r.writeHead(rep ? 200 : 404, { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*' }); r.end(JSON.stringify(rep ? rep() : {}));
  });
  serveur.on('upgrade', (q, s) => {
    s.write('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: ' + createHash('sha1').update(q.headers['sec-websocket-key'] + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64') + '\r\n\r\n');
    const dire = (d, type = 1) => { d = Buffer.from(d); const t = d.length < 126 ? Buffer.from([0x80 | type, d.length]) : Buffer.from([0x80 | type, 126, d.length >> 8, d.length & 255]); if (!s.destroyed) s.write(Buffer.concat([t, d])); };
    dire(JSON.stringify({ state: etat, info: info() })); let tampon = Buffer.alloc(0), direct = false, n = 0;
    const flux = setInterval(() => {          // ce que montrerait la puce : un dégradé qui avance
      if (!direct) return; n++; const c = cote > 32 ? cote / 2 : cote, o = Buffer.alloc(4 + c * c * 3); o.set([76, 2, c, c]);
      for (let y = 0; y < c; y++) for (let x = 0; x < c; x++) o.set([(x * 255 / c + n * 4) % 256, y * 255 / c, etat.on ? 90 : 0], 4 + (y * c + x) * 3); dire(o, 2);
    }, 60);
    s.on('error', () => {}); s.on('close', () => clearInterval(flux));
    s.on('data', d => {
      tampon = Buffer.concat([tampon, d]);
      while (tampon.length >= 6) {
        let l = tampon[1] & 127, p = 2; if (l === 126) { if (tampon.length < 8) return; l = tampon.readUInt16BE(2); p = 4; } else if (l === 127) return s.destroy();
        if (tampon.length < p + 4 + l) return; const cle = tampon.subarray(p, p + 4), m = Buffer.from(tampon.subarray(p + 4, p + 4 + l)), type = tampon[0] & 15; tampon = tampon.subarray(p + 4 + l);
        for (let i = 0; i < l; i++) m[i] ^= cle[i & 3];
        if (type === 8) return s.end(); if (l > 1428) { recu.trop++; continue; }
        if (type === 1) {
          const t = m.toString(); if (t === 'p') { dire('pong'); continue; } const j = JSON.parse(t); recu.json.push(j); recu.json.splice(0, recu.json.length - 40);
          if ('lv' in j) direct = j.lv; else { if (j.seg) Object.assign(etat.seg, j.seg); if ('on' in j) etat.on = j.on; if (j.bri) etat.bri = j.bri; if (j.live === false) vuImage = 0; } dire('{"success":true}');
        } else if (type === 2 && m[0] === 2 && m[3 + 0] === 0x0B) { recu.paquets++; vuImage = Date.now(); m.subarray(11, 11 + m.readUInt16BE(9)).copy(recu.px, m.readUInt32BE(5)); if (m[1] & 1) recu.images++; }
      }
    });
  });
  serveur.listen(port, '127.0.0.1', () => console.log('Faux module sur 127.0.0.1:' + port));
}
