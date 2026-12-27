// Storefront: all products, prices and reviews are fictional demo content.
const ART = {
  headphones: '<path d="M30 95V76a55 55 0 01110 0v19"/><rect x="20" y="86" width="30" height="50" rx="14"/><rect x="120" y="86" width="30" height="50" rx="14"/>',
  watch: '<rect x="50" y="48" width="70" height="74" rx="24"/><path d="M62 48l6-30h34l6 30M62 122l6 30h34l6-30M85 66v20l15 9"/>',
  camera: '<rect x="22" y="52" width="126" height="84" rx="18"/><path d="M55 52l10-18h40l10 18"/><circle cx="85" cy="94" r="28"/><circle cx="85" cy="94" r="12"/><path d="M128 70h6"/>',
  speaker: '<rect x="45" y="22" width="80" height="126" rx="30"/><circle cx="85" cy="102" r="26"/><circle cx="85" cy="102" r="8"/><circle cx="85" cy="50" r="10"/>',
  keyboard: '<rect x="14" y="52" width="142" height="66" rx="14"/><path d="M32 70h6M54 70h6M76 70h6M98 70h6M120 70h6M38 86h6M62 86h6M86 86h6M110 86h6M132 86h6M48 102h74"/>',
  earbuds: '<path d="M48 40a20 20 0 100 40h8v54a9 9 0 0018 0V60a20 20 0 00-26-20zM122 40a20 20 0 110 40h-8v54a9 9 0 01-18 0V60a20 20 0 0126-20z"/>',
};
const svg = name => `<svg viewBox="0 0 170 170" class="line" aria-hidden="true">${ART[name]}</svg>`;
const money = n => "$" + n.toFixed(2);

export default function ({ data, parentElement, setStateValue, setTriggerValue }) {
  const root = parentElement.querySelector("#shop");
  const $ = s => root.querySelector(s);
  root.__api = { data, setStateValue, setTriggerValue };
  const api = () => root.__api;
  const toast = text => {
    const t = $(".toast"); t.textContent = text; t.classList.add("on");
    clearTimeout(t.timer); t.timer = setTimeout(() => t.classList.remove("on"), 2600);
  };

  function cart() {
    const items = Object.entries(root.cart).filter(([, q]) => q > 0);
    const count = items.reduce((a, [, q]) => a + q, 0);
    $(".count").textContent = count;
    const byId = Object.fromEntries(api().data.products.map(p => [p.id, p]));
    const total = items.reduce((a, [id, q]) => a + byId[id].price * q, 0);
    $(".items").innerHTML = items.length
      ? items.map(([id, q]) => `<div class="item"><span>${byId[id].name}<br>${money(byId[id].price)} x ${q}</span><span><button data-act="less" data-id="${id}" aria-label="Remove one">-</button> <button data-act="more" data-id="${id}" aria-label="Add one">+</button></span></div>`).join("")
        + `<div class="item"><b>Total</b><b class="price">${money(total)}</b></div><p style="margin-top:14px"><button class="solid" data-act="checkout">Demo checkout</button></p>`
      : '<div class="item">Your bag is empty. Add something from the collection.</div>';
  }

  function change(id, delta, from) {
    if (delta > 0 && api().data.outage) return toast("Request failed: simulated outage. Try again after defence is on.");
    root.cart[id] = Math.max(0, (root.cart[id] || 0) + delta);
    cart();
    if (delta > 0 && from && !matchMedia("(prefers-reduced-motion:reduce)").matches) {
      const a = from.getBoundingClientRect(), b = $(".bagbtn").getBoundingClientRect();
      const dot = document.createElement("i"); dot.className = "fly"; dot.style.left = a.x + a.width / 2 + "px"; dot.style.top = a.y + "px"; root.append(dot);
      dot.animate([{}, { transform: `translate(${b.x - a.x}px,${b.y - a.y}px) scale(.4)` }], { duration: 400, easing: "cubic-bezier(.5,-.4,.4,1)" }).onfinish = () => dot.remove();
    }
    api().setStateValue("cart", root.cart);
  }

  function grid() {
    const q = $("input").value.trim().toLowerCase(), cat = root.cat;
    const list = api().data.products.filter(p => (cat === "All" || p.category === cat) && p.name.toLowerCase().includes(q));
    $(".grid").innerHTML = list.length ? list.map((p, i) => `<article class="card" style="transition-delay:${i * 40}ms"><div class="art">${svg(p.art)}</div><h3>${p.name}</h3><p>${p.blurb}</p><div class="row"><span class="price">${money(p.price)}</span><button class="solid" data-act="more" data-id="${p.id}">Add to bag</button></div></article>`).join("")
      : '<p>No products match your search.</p>';
    const seen = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add("show"); seen.unobserve(e.target); } }));
    root.querySelectorAll(".card").forEach(c => seen.observe(c));
  }

  if (!root.dataset.built) {
    root.dataset.built = "1";
    root.cart = { ...data.cart }; root.cat = "All";
    const cats = ["All", ...new Set(data.products.map(p => p.category))];
    root.innerHTML = `
    <div class="alert"></div>
    <nav><div class="logo"><i></i>ShopSecure</div>
      <div class="links"><button data-act="scroll">Shop</button><button data-act="offer">Member offer</button><button data-act="go" data-id="learn">Learn</button><button data-act="go" data-id="command">Security<span class="badge">&#8250;</span></button></div>
      <div class="row"><button class="outline" data-act="go" data-id="command">Live Threat Scan</button><button class="bagbtn" data-act="open">Bag (<span class="count">0</span>)</button></div></nav>
    <section class="hero"><div class="word">SECURE</div>
      <div class="copy"><h1>Gear that<br>keeps up.</h1><h2>Protected by ShopSecure</h2><p>Six pieces of everyday tech in a demo store that is watched by a K-Means traffic monitor.</p><p><button class="solid" data-act="scroll">Shop the collection</button> <button data-act="demo">Run a safe demo</button></p></div>
      <div class="stage"><div class="orbit"></div><div class="orbit two"></div>${svg("headphones")}</div>
      <div class="tag" style="right:4%;top:40%">Nova headphones<small>40 h battery</small></div><div class="tag" style="right:36%;bottom:10%">Monitor status<small class="state"></small></div></section>
    <div class="strip"><span>Free demo shipping</span><span>30-day returns</span><span>Simulated checkout</span><span>No real payments</span></div>
    <div class="head"><div><small>THE COLLECTION</small><h2>Pick your signal.</h2></div><div class="tools">${cats.map(c => `<button data-act="cat" data-id="${c}">${c}</button>`).join("")}<input type="search" placeholder="Search products" aria-label="Search products"></div></div>
    <div class="grid"></div>
    <div class="promo"><div><h2>A little surprise for members</h2><p>Curious? This button starts a simulated traffic incident so you can watch the response.</p></div><button class="solid" data-act="offer">Reveal offer</button></div>
    <footer>Academic simulation. Fictional store, products and prices. No network attack traffic is ever sent.</footer>
    <div class="scrim" data-act="close"></div><aside class="drawer" aria-label="Shopping bag"><div class="row"><h2>Your bag</h2><button data-act="close">Close</button></div><div class="items"></div></aside><div class="toast" role="status"></div>`;
    root.addEventListener("click", e => {
      const b = e.target.closest("[data-act]"); if (!b) return;
      const { act, id } = b.dataset;
      if (act === "more") change(id, 1, b);
      if (act === "less") change(id, -1);
      if (act === "open") root.classList.add("open");
      if (act === "close") root.classList.remove("open");
      if (act === "scroll") $(".head").scrollIntoView({ behavior: "smooth" });
      if (act === "cat") { root.cat = id; grid(); }
      if (act === "go") api().setTriggerValue("go", id);
      if (act === "demo" || act === "offer") api().setTriggerValue("launch", act);
      if (act === "checkout") {
        if (api().data.outage) return toast("Checkout failed: simulated outage.");
        root.cart = {}; cart(); api().setStateValue("cart", root.cart); toast("Demo order placed. No payment was taken.");
      }
    });
    root.addEventListener("keydown", e => { if (e.key === "Escape") root.classList.remove("open"); });
    $("input").addEventListener("input", grid);
    grid();
  }
  root.classList.toggle("atk", !!data.attack);
  $(".state").textContent = data.attack ? (data.outage ? "Under simulated attack" : "Defence active") : "All systems normal";
  $(".alert").innerHTML = data.attack ? `<div class="banner" role="alert"><span><b>Simulated incident: ${data.attack}.</b> ${data.outage ? "Some shop requests are failing." : "Defences are absorbing the traffic."}</span><button class="solid" data-act="go" data-id="command">Open security monitor</button></div>` : "";
  cart();
}
