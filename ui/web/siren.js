// Siren: starts muted; browsers only allow sound after a click.
export default function ({ data, parentElement }) {
  const S = (window.__ssSiren ||= { on: false, el: null, active: false });
  const button = parentElement.querySelector("button");
  const sync = () => {
    button.textContent = S.on ? "Siren on (click to mute)" : "Siren muted (click to enable)";
    button.setAttribute("aria-pressed", S.on);
    if (!S.el) return;
    if (S.on && S.active) S.el.play().catch(() => {});
    else { S.el.pause(); S.el.currentTime = 0; }
  };
  const load = async () => {
    if (S.el) return;
    const res = await fetch(new URL("app/static/siren.mp3", document.baseURI));
    const blob = new Blob([await res.arrayBuffer()], { type: "audio/mpeg" });
    if (S.el) return;
    S.el = new Audio(URL.createObjectURL(blob));
    S.el.loop = true;
  };
  S.active = data.active;
  button.onclick = async () => { S.on = !S.on; await load(); sync(); };
  sync();
}
