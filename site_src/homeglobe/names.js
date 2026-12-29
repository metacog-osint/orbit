// The satellites the globe names (data/globe-news.json), the times in their sentences, and the list of them under the globe.
// Nothing here needs 3D graphics, so the list also works where the globe can't be drawn.

export const $ = (id) => document.getElementById(id);

export function make(tag, text, cls) {
  const e = document.createElement(tag);
  if (text != null) e.textContent = text;
  if (cls) e.className = cls;
  return e;
}

export async function getJson(url) {
  const r = await fetch(url);
  // Pages answers a missing file with a page and a 200, so the content type is the real test.
  if (!r.ok || !/json/i.test(r.headers.get("content-type") || "")) throw new Error(`${url} could not be read`);
  return r.json();
}

let asked = null;
export const news = () => (asked ||= getJson("data/globe-news.json"));

// Times follow the site's own Time menu and always name their zone.
export const stamp = (ms, seconds) => window.TicTime.format(new Date(ms), { year: true, seconds: !!seconds });
export const dated = (text) => text.replace(/\{([^}]+)\}/g, (_, iso) => stamp(Date.parse(iso)));
export const sentence = (n) => dated(n.text) + (n.source ? ` Source: ${n.source}.` : "");

export async function nameList() {
  const box = $("hg-list"), list = $("hg-list-items");
  let doc;
  try { doc = await news(); } catch { return; }
  if (!doc.names.length) return;
  const draw = () => {
    list.replaceChildren(...doc.names.map((n) => {
      const li = make("li"), a = make("a", n.label);
      a.href = `object.html?n=${n.norad}`;
      li.append(a, ". ", sentence(n));
      return li;
    }));
  };
  draw();
  box.hidden = false;
  window.TicTime.onChange(draw);
}
