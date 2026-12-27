// Two scenes from the Command Center design: 3D shield core and attack globe.
const BOTS = [[40.7,-74,"192.0.2.14"],[-23.5,-46.6,"198.51.100.23"],[51.5,-.1,"203.0.113.8"],[6.5,3.4,"192.0.2.77"],[55.7,37.6,"198.51.100.90"],[19,72.8,"203.0.113.45"],[39.9,116.4,"192.0.2.131"],[-33.9,151.2,"198.51.100.201"]];
const LAND = [[[-168,66],[-130,70],[-60,60],[-52,47],[-80,25],[-97,16],[-85,10],[-106,23],[-125,40],[-135,58]],[[-80,10],[-50,0],[-35,-7],[-48,-28],[-68,-55],[-75,-20],[-81,-5]],[[-17,21],[-5,36],[32,31],[51,11],[40,-15],[20,-35],[12,-5],[-8,5]],[[-10,36],[-5,58],[25,71],[100,77],[180,68],[140,50],[122,30],[105,10],[80,8],[68,24],[45,13],[35,32],[25,37]],[[114,-22],[131,-12],[153,-27],[146,-39],[115,-35]]];
const still = matchMedia("(prefers-reduced-motion:reduce)").matches;

function inside(x, y, p) {
  let c = false;
  for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
    const [a, b] = p[i], [d, e] = p[j];
    if ((b > y) != (e > y) && x < (d - a) * (y - b) / (e - b) + a) c = !c;
  }
  return c;
}

function loadThree() {
  return (window.__ssThree ||= fetch(new URL("app/static/vendor/three.min.js", document.baseURI))
    .then(r => { if (!r.ok) throw new Error(r.status); return r.text(); })
    .then(code => { const s = document.createElement("script"); s.textContent = code; document.head.append(s); return window.THREE; }));
}

async function banner(wrap) {
  wrap.innerHTML = `<div class="word">SECURE</div><canvas></canvas><div class="lead"><h1>DDoS<span></span></h1><p></p></div>
    <span class="chip" style="right:6%;top:14%">SYN</span><span class="chip" style="right:8%;bottom:7%;animation-delay:1s">UDP</span><span class="chip" style="right:4%;bottom:36%;animation-delay:2s">HTTP</span>`;
  const canvas = wrap.querySelector("canvas");
  let THREE, R;
  try { THREE = await loadThree(); R = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true }); }
  catch (e) { return; } // no WebGL: the typography still renders
  const S = new THREE.Scene(), C = new THREE.PerspectiveCamera(45, 1, .1, 100), G = new THREE.Group();
  C.position.z = 9; S.add(G, new THREE.AmbientLight(0x441111, 1.5));
  [[0xff1f3d,5,4,5],[0xff8a1a,-6,-2,4],[0xffffff,0,5,6]].forEach(([c,x,y,z]) => { const l = new THREE.PointLight(c, 1.6); l.position.set(x,y,z); S.add(l); });
  const neon = new THREE.MeshBasicMaterial({ color: 0xff1f3d });
  const add = (g, m) => { const o = new THREE.Mesh(g, m); G.add(o); return o; };
  add(new THREE.IcosahedronGeometry(1.4, 0), new THREE.MeshStandardMaterial({ color: 0x1b1418, metalness: .85, roughness: .25 }));
  add(new THREE.IcosahedronGeometry(1.8, 1), new THREE.MeshBasicMaterial({ color: 0xff1f3d, wireframe: true }));
  const rings = [2.4, 2.9, 3.4].map((r, i) => { const o = add(new THREE.TorusGeometry(r, .025, 8, 120), neon); o.rotation.x = 1.1 + i * .5; return o; });
  const p = []; for (let i = 0; i < 1500; i++) p.push((Math.random()-.5)*26, (Math.random()-.5)*12, (Math.random()-.5)*10);
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(p, 3));
  const stars = new THREE.Points(g, new THREE.PointsMaterial({ color: 0xff7a4a, size: .04 })); S.add(stars);
  let mx = 0, my = 0;
  wrap.onpointermove = e => { const r = wrap.getBoundingClientRect(); mx = (e.clientX - r.left)/r.width - .5; my = (e.clientY - r.top)/r.height - .5; };
  (function draw(t) {
    if (!canvas.isConnected) { R.dispose(); return; }
    const w = canvas.clientWidth, h = canvas.clientHeight, s = still ? 0 : (t || 0) / 1000;
    R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.setSize(w, h, false); C.aspect = w / h; C.updateProjectionMatrix();
    G.position.set(w > 700 ? 1.2 : 0, .25 + Math.sin(s) * .15, 0);
    G.rotation.set(my * .5, s * (wrap.__d.attack ? 1.1 : .35) + mx, 0);
    rings.forEach((o, i) => o.rotation.z = s * (i + 1) * .3); stars.rotation.y = s * .03;
    R.render(S, C); if (!still) requestAnimationFrame(draw);
  })();
}

function globe(wrap) {
  wrap.innerHTML = `<canvas role="img" aria-label="Simulated attack map"></canvas>`;
  const canvas = wrap.querySelector("canvas"), dots = [];
  for (let la = -56; la < 78; la += 3.5) for (let lo = -170; lo < 180; lo += 3.5) if (LAND.some(p => inside(lo, la, p))) dots.push([lo, la]);
  let t = 0;
  (function frame(now = 0) {
    if (!canvas.isConnected) return;
    const d = wrap.__d, a = !!d.attack, def = d.mitigation > 0, col = a ? "#ff2338" : "#ff7a1a";
    t += still ? 0 : .005;
    const dpr = devicePixelRatio || 1, w = canvas.clientWidth, h = canvas.clientHeight;
    if (canvas.width !== Math.round(w * dpr)) { canvas.width = w * dpr; canvas.height = h * dpr; }
    const x = canvas.getContext("2d"); x.setTransform(dpr, 0, 0, dpr, 0, 0); x.clearRect(0, 0, w, h);
    const P = (lo, la) => [(lo + 180) / 360 * w, (80 - la) / 140 * h * .78 + 10], sx = w / 2, sy = h * .64, k = Math.min(1, w / 700);
    x.fillStyle = a ? "#7c2a55" : "#5a241c";
    for (const p of dots) { x.beginPath(); x.arc(...P(...p), 1.4 * k + .4, 0, 7); x.fill(); }
    BOTS.forEach((b, i) => {
      const [bx, by] = P(b[1], b[0]), on = a && d.sources.includes(b[2]), c = on ? "#ff2338" : "#ff7a1a";
      const mx = (bx + sx) / 2, my = Math.min(by, sy) - 90 * k;
      x.strokeStyle = c; x.globalAlpha = on ? .55 : .18; x.lineWidth = on ? 2 : 1; x.shadowColor = c; x.shadowBlur = on ? 14 : 0;
      x.beginPath(); x.moveTo(bx, by); x.quadraticCurveTo(mx, my, sx, sy - 40 * k); x.stroke(); x.globalAlpha = 1;
      const n = on ? (d.mitigation > .7 ? 1 : def ? 3 : 6) : a ? 0 : 1;
      for (let j = 0; j < n; j++) {
        const u = (t * (on ? (def ? 1.5 : 3.5) : 1.2) + j / n + i * .13) % 1, q = 1 - u;
        if (on && def && u > .6) continue;
        x.fillStyle = c; x.beginPath(); x.arc(q*q*bx + 2*q*u*mx + u*u*sx, q*q*by + 2*q*u*my + u*u*(sy - 40*k), on ? 3.2 : 2, 0, 7); x.fill();
      }
      x.fillStyle = "#12060a"; x.lineWidth = 2; x.beginPath(); x.rect(bx - 12, by - 9, 24, 17); x.fill(); x.stroke();
      x.shadowBlur = 0; x.fillStyle = c; x.fillRect(bx - 7, by + 11, 14, 2); x.fillRect(bx - 6, by - 4, 3, 3); x.fillRect(bx + 3, by - 4, 3, 3);
    });
    const W = 130 * k + 20, H = 140 * k + 20, L = sx - W / 2, U = sy - H / 2 + 20;
    x.shadowColor = col; x.shadowBlur = a ? 40 : 20; x.fillStyle = "#17070b"; x.strokeStyle = col; x.lineWidth = 2;
    x.fillRect(L, U, W, H); x.strokeRect(L, U, W, H); x.shadowBlur = 0;
    for (let i = 0; i < 6; i++) {
      const ry = U + 8 + i * (H - 12) / 6; x.fillStyle = "#33101a"; x.fillRect(L + 8, ry, W - 16, (H - 12) / 6 - 6);
      for (let j = 0; j < 5; j++) { x.fillStyle = Math.sin(now / 420 + i * 3 + j * 5) > 0 ? col : "#4a1c24"; x.fillRect(L + 14 + j * 9, ry + 4, 5, 4); }
    }
    x.fillStyle = "#dbe6ff"; x.textAlign = "center"; x.font = "600 13px sans-serif";
    x.fillText(a ? (d.outage ? "SERVER OVERLOAD" : "SERVER PROTECTED") : "SERVER ONLINE", sx, U + H + 20);
    if (!still) requestAnimationFrame(frame);
  })();
}

export default function ({ data, parentElement }) {
  const wrap = parentElement.querySelector(".wrap");
  wrap.__d = data;
  wrap.style.setProperty("--c", data.attack ? "#ff2338" : "#ff7a1a");
  if (wrap.dataset.kind !== data.kind) {
    wrap.dataset.kind = data.kind;
    wrap.className = "wrap " + data.kind;
    data.kind === "banner" ? banner(wrap) : globe(wrap);
  } else if (still && data.kind === "globe") {
    globe(wrap);
  }
  if (data.kind === "banner") {
    const span = wrap.querySelector(".lead span"), p = wrap.querySelector(".lead p");
    if (span) span.textContent = data.attack ? "ATTACK" : "WATCH";
    if (p) p.textContent = data.attack ? `Model verdict: ${data.verdict}` : "Many machines. One target. K-Means threat discovery, simulated.";
  }
}
