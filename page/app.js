/* The phone. Six screens from the design: the shelves, the camera, the scan, the result, one pack, done.
   What it shows was worked out earlier by the real tool, and saved with the page. Nothing is read here and now. */
const { today: TODAY, above: ABOVE_IT, below: BELOW_IT, beside: BESIDE_IT, shelves: SHELVES } = JSON.parse(document.getElementById("shelves").textContent);
const app = document.getElementById("phone"), screen = app.querySelector(".screen"), calm = matchMedia("(prefers-reduced-motion: reduce)");
const MARKS = { fine: "tick", remove: "cross", check: "question" }, TO_DO = { fine: "Fine", remove: "Take it off the shelf", check: "Check it by hand" };
const use = (id, kind) => `<svg class="${kind}" viewBox="0 0 24 24" aria-hidden="true"><use href="#${id}"></use></svg>`;
const day = new Date(`${TODAY}T12:00:00`), long = (d) => d.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
const SIDES = ["left", "top", "width", "height"], putAt = (el, at) => SIDES.forEach((s) => { el.style[s] = `${at[s]}px`; });
const made = (html) => { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; };
const today = `Today: ${long(day)}`;
app.style.setProperty("--wall", `url(${ABOVE_IT}) 0 0 / 100% 100%`);     // where a photo is smaller than its space, the shelf's wall carries on
app.style.setProperty("--beside", `url(${BESIDE_IT}) 0 0 / 100% 100%`); // and beside a photo that shows a whole shelf, the two boards carry on
let run = 0, watching;                                     // run: goes up each time the screen changes, so an old scan can't finish on a new screen

const dealt = SHELVES.map((s) => s.packs.map(() => null)); // null, "removed" or "fine", for each pack
const stateOf = (i, j) => dealt[i][j] ?? SHELVES[i].packs[j].state;
const useBy = (p) => {                                     // "Use by 25 March", "Use by 24 Sep", "Use by 31 Jan 2022": short enough for one line on a phone
  if (!p.useBy) return p.unclear ? "Date not clear" : "Date not visible";
  const d = new Date(`${p.useBy}T12:00:00`), month = (size) => d.toLocaleDateString("en-GB", { month: size }), thisYear = d.getFullYear() === day.getFullYear();
  return `Use by ${d.getDate()} ${thisYear && month("long").length < 6 ? month("long") : month("short").slice(0, 3)}${thisYear ? "" : ` ${d.getFullYear()}`}`;
};
const label = (i, j) => { const s = stateOf(i, j), p = SHELVES[i].packs[j]; return s === "removed" ? "Removed." : `${TO_DO[s]}. ${useBy(p)}`; };

function howLong(p) {
  const days = Math.round((new Date(`${p.useBy}T12:00:00`) - day) / 864e5), n = Math.abs(days), months = Math.round(n / 30.4);
  const span = n < 60 ? `${n} day${n === 1 ? "" : "s"}` : months < 24 ? `${months} months` : `${Math.floor(months / 12)} years`;
  return days < 0 ? (n === 1 ? "This date passed yesterday." : `This date passed ${span} ago.`) : days === 0 ? "Today is the last day." : `${span[0].toUpperCase()}${span.slice(1)} left.`;
}

function toDo(i) {
  const left = SHELVES[i].packs.map((_, j) => stateOf(i, j)), n = (s) => left.filter((x) => x === s).length, words = [];
  if (n("remove")) words.push(`remove ${n("remove")}`); if (n("check")) words.push(`check ${n("check")}`);
  const line = words.join(", "); return line ? line[0].toUpperCase() + line.slice(1) : dealt[i].some(Boolean) ? "" : "All fine";
}

function show(...parts) { run += 1; watching?.disconnect(); screen.replaceChildren(...parts); return run; }
const edge = (first, second, fresh) => made(`<div class="edge" ${fresh ? "data-new" : ""}><h2 tabindex="-1">${first}</h2><p>${second}</p></div>`);
const small = matchMedia("(max-width: 899px)");
const say = (el) => {                                      // a new screen: tell a screen reader, and on a real phone start at the top of it
  el.querySelector("h2").focus({ preventScroll: true });
  if (small.matches) app.scrollIntoView({ block: app.getBoundingClientRect().top < 0 ? "start" : "nearest" });
};
const tell = (what) => app.dispatchEvent(new CustomEvent("shelf", { detail: what }));

function drawBoxes(photo, i, live, press) {
  const s = SHELVES[i], boxes = s.packs.map((p, j) => {
    const now = stateOf(i, j), box = made(`<${press ? 'button type="button"' : 'div role="img"'} class="box" data-state="${now}" aria-label="${label(i, j)}">${now === "removed" ? "Removed" : use(MARKS[now], "mark")}</${press ? "button" : "div"}>`);
    if (press) box.addEventListener("click", () => press(j)); photo.append(box); return box;
  });
  const packs = s.packs.map((p, j) => ({ ...p, state: stateOf(i, j) === "removed" ? "remove" : stateOf(i, j) })), high = s.width * SCENE;
  const up = (p) => live ? { ...p, top: p.top + s.width * ABOVE, bottom: p.bottom + s.width * ABOVE, date: p.date && { ...p.date, top: p.date.top + s.width * ABOVE, bottom: p.date.bottom + s.width * ABOVE } } : p;
  const place = () => {
    const space = { width: photo.clientWidth, height: photo.clientHeight }, picture = { width: s.width, height: live ? high : s.height };
    if (live) { const k = Math.max(space.width / s.width, space.height / high); Object.assign(photo.querySelector(".scene").style, { width: `${s.width * k}px`, height: `${high * k}px`, left: `${(space.width - s.width * k) / 2}px`, top: `${(space.height - high * k) / 2}px` }); }
    placeBoxes(packs.map(up), picture, space, live).forEach((at, j) => { boxes[j].hidden = at.hidden; boxes[j].dataset.size = at.size; boxes[j].dataset.corner = at.corner; putAt(boxes[j], at); });
  };
  watching = new ResizeObserver(place); watching.observe(photo); place(); return boxes;
}

/* A phone sees more than the shelf: some wall above it, and the shade under it. All as shares of the photo's width. */
const SCENE = 844 / 390, ABOVE = 0.29, WHOLE = 4 / 3;
const strip = (src, top, height) => `<img src="${src}" alt="" style="top:${(100 * top) / SCENE}%;height:${(100 * height) / SCENE + 0.1}%">`;
const scene = (i) => `<div class="scene">${strip(ABOVE_IT, 0, ABOVE)}${strip(SHELVES[i].src, ABOVE, WHOLE).replace('alt=""', `alt="${SHELVES[i].name}, through the camera"`)}${strip(BELOW_IT, ABOVE + WHOLE, SCENE - ABOVE - WHOLE)}</div>`;

function todaysShelves() {
  const late = SHELVES.map((_, i) => i).filter((i) => !finished(i)), list = made('<div class="list"></div>');
  [...late, ...SHELVES.map((_, i) => i).filter(finished)].forEach((i) => {
    const done = finished(i), band = made(`<${done ? "div" : 'button type="button"'} class="band" data-state="${done ? "done" : "todo"}"><span class="photo" ${done ? 'data-state="done"' : ""}><img src="${SHELVES[i].src}" alt=""></span><span class="name"><span>${SHELVES[i].name}</span><span>${done ? "Done" : "To do"}</span>${done ? "" : use("go", "icon")}</span></${done ? "div" : "button"}>`);
    if (!done) band.addEventListener("click", () => camera(i)); list.append(band);
  });
  const title = made(`<div class="title"><h2 tabindex="-1">Today's shelves</h2><p>${long(day)}</p></div>`); show(title, list); say(title); tell({ screen: "shelves" });
}
const finished = (i) => dealt[i].started && !SHELVES[i].packs.some((_, j) => ["remove", "check"].includes(stateOf(i, j)));

function camera(i, quiet) {
  dealt[i].fill(null); dealt[i].started = false;
  const photo = made(`<div class="photo" data-live>${scene(i)}<div class="photo-label"><b>${SHELVES[i].name}</b>${today}</div><button type="button" class="button" data-size="scan">Scan</button></div>`);
  show(photo); photo.querySelector("button").addEventListener("click", () => scan(i)); drawBoxes(photo, i, true).forEach((b) => b.remove()); if (!quiet) photo.querySelector("button").focus({ preventScroll: true }); tell({ screen: "camera", shelf: i });
}

function scan(i) {
  const photo = screen.querySelector(".photo"), button = photo.querySelector("button"), mine = (run += 1);
  app.scrollIntoView({ block: "nearest", behavior: calm.matches ? "auto" : "smooth" });
  button.setAttribute("aria-busy", "true"); button.textContent = "Reading the dates"; tell({ screen: "scan", shelf: i }); watching.disconnect();
  const finish = () => { if (run === mine) { dealt[i].started = true; result(i, true); } };
  const boxes = drawBoxes(photo, i, true); if (calm.matches) return setTimeout(finish, 600);
  const sweep = made('<div class="sweep"></div>'); photo.querySelector(".scene").after(sweep); boxes.forEach((b) => { b.style.visibility = "hidden"; });
  const land = () => {                                     // a box lands once the line has passed the bottom of its pack
    if (run !== mine) return; const line = sweep.getBoundingClientRect().top - photo.getBoundingClientRect().top;
    boxes.forEach((b) => { if (b.style.visibility && line >= parseFloat(b.style.top) + parseFloat(b.style.height)) { b.style.visibility = ""; b.dataset.new = ""; } });
    requestAnimationFrame(land);
  };
  requestAnimationFrame(land); sweep.addEventListener("animationend", () => setTimeout(finish, 200)); setTimeout(finish, 6000);
}

function result(i, fresh) {
  const s = SHELVES[i], line = toDo(i); if (!line) return done(i);
  const photo = made(`<div class="photo" data-whole><img decoding="sync" src="${s.src}" alt="${s.name}. ${line}"></div>`), top = edge(line, today, fresh), list = made(`<div class="list" ${fresh ? "data-new" : ""}></div>`);
  const order = s.packs.map((p, j) => ({ ...p, j })).filter((p) => p.state !== "fine").sort((a, b) => (a.state === "check") - (b.state === "check") || (a.useBy || "").localeCompare(b.useBy || ""));
  order.forEach((p) => {
    const now = stateOf(i, p.j), over = now !== p.state, words = now === "removed" ? "Removed" : now === "fine" ? "Checked. It's fine" : TO_DO[p.state];
    const row = made(`<${over ? "div" : 'button type="button"'} class="row" data-state="${over ? "removed" : p.state}"><span class="thumb">${over ? "" : use(MARKS[p.state], "mark")}<span class="crop"><img src="${s.src}" alt=""></span></span><span class="words"><b>${useBy(p)}</b><span>${words}</span></span>${over ? "" : use("go", "icon")}</${over ? "div" : "button"}>`);
    putAt(row.querySelector("img"), smallPicture(p, s)); if (!over) row.addEventListener("click", () => onePack(i, p.j)); list.append(row);
  });
  show(photo, top, ...(line === "All fine" ? [made('<div class="notice"><p>Nothing to remove or check on this shelf.</p></div>')] : [list])); drawBoxes(photo, i, false, (j) => onePack(i, j)); say(top); tell({ screen: "result", shelf: i, line });
}

function onePack(i, j) {
  const s = SHELVES[i], p = s.packs[j], now = stateOf(i, j);
  const why = p.state === "check" ? p.unclear || "The camera can't see its date." : howLong(p);
  const photo = made(`<div class="photo"><img decoding="sync" src="${s.src}" alt="One pack, close up"><div role="img" class="box" data-state="${now === "removed" ? "remove" : now}" data-size="close" aria-label="${label(i, j)}">${use(MARKS[now === "removed" ? "remove" : now], "mark")}</div></div>`);
  const pad = made(`<div class="pad"><p class="why">${why}</p></div>`), back = made(`<button type="button" class="button" data-kind="link">${use("back", "icon")}Back to the shelf</button>`);
  const press = (words, what) => { const b = made(`<button type="button" class="button">${words}</button>`); b.addEventListener("click", () => { dealt[i][j] = what; result(i); }); return b; };
  if (now === "remove") pad.append(press("I removed it", "removed"));
  if (now === "check") { const pair = made('<div class="pair"></div>'); pair.append(press("It's fine", "fine"), press("It's out of date", "removed")); pad.append(pair); }
  const foot = made('<div class="foot"></div>'); foot.append(back); pad.append(foot); back.addEventListener("click", () => result(i));
  const top = edge(useBy(p), today); show(photo, top, pad); say(top); tell({ screen: "pack", shelf: i, pack: j });
  const place = () => {
    const at = closeUp({ ...p, state: now === "removed" ? "remove" : now }, s, { width: photo.clientWidth, height: photo.clientHeight }), img = photo.querySelector("img"), box = photo.querySelector(".box");
    const { left, width } = at.picture, gap = photo.clientWidth - left - width, move = width < photo.clientWidth ? 0 : left > 0 ? -left : Math.max(gap, 0); // no empty strip beside the photo
    at.picture.left += move; at.box.left += move;
    Object.assign(img.style, { inset: "auto", maxWidth: "none", objectFit: "fill" }); putAt(img, at.picture); putAt(box, at.box); box.dataset.corner = at.box.corner;
  };
  watching = new ResizeObserver(place); watching.observe(photo); place();
}

function done(i) {
  const s = SHELVES[i], next = SHELVES.findIndex((_, k) => !finished(k)), now = new Date();
  const photo = made(`<div class="photo" data-fill><img decoding="sync" src="${s.src}" alt="${s.name}, done"></div>`), top = edge(`${s.name} is done`, `${long(day)}, ${now.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" })}`);
  const pad = made(`<div class="pad"><button type="button" class="button" data-size="big">${next < 0 ? "Start again" : `Next: ${SHELVES[next].name.toLowerCase()}`}</button></div>`);
  pad.firstElementChild.addEventListener("click", () => { if (next < 0) { SHELVES.forEach((_, k) => { dealt[k].fill(null); dealt[k].started = false; }); camera(0); } else todaysShelves(); });
  show(photo, top, pad); drawBoxes(photo, i, false); say(top); tell({ screen: "done", shelf: i });
}

/* The three shelves above the phone. Choosing one points the camera at it. */
const tabs = [...document.querySelectorAll(".tab")];
tabs.forEach((tab, i) => {
  tab.addEventListener("click", () => camera(i, true));
  tab.addEventListener("keydown", (e) => { const to = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key]; if (to === undefined) return; e.preventDefault(); const next = tabs[(to + tabs.length) % tabs.length]; next.focus(); next.click(); });
});
app.addEventListener("shelf", ({ detail }) => { if (detail.shelf === undefined) return; tabs.forEach((tab, i) => { tab.setAttribute("aria-selected", i === detail.shelf); tab.tabIndex = i === detail.shelf ? 0 : -1; }); app.setAttribute("aria-labelledby", tabs[detail.shelf].id); });

/* Every out-of-date pack from the test, close to its date, with the box the app gave it */
const wall = document.getElementById("wall"), caught = JSON.parse(document.getElementById("caught").textContent), count = (s) => caught.filter((c) => c.state === s).length;
wall.setAttribute("aria-label", `All ${caught.length} out-of-date packs. ${count("remove")} got a red box, ${count("check")} an orange one and ${count("fine")} a green one.`);
wall.append(...caught.map((c) => made(`<div class="bit"><img src="${c.src}" alt="">${c.state ? `<div class="box" data-size="tiny" data-state="${c.state}">${use(MARKS[c.state], "mark")}</div>` : ""}</div>`)));

/* Light or dark, as the phone or the viewer is set */
const root = document.documentElement, dark = matchMedia("(prefers-color-scheme: dark)");
const setTheme = () => { const now = root.dataset.theme || (dark.matches ? "dark" : "light"); document.querySelectorAll(".app").forEach((a) => { a.dataset.theme = now; }); document.body.dataset.theme = now; };
dark.addEventListener("change", setTheme); new MutationObserver(setTheme).observe(root, { attributes: true, attributeFilter: ["data-theme"] }); setTheme();

window.phone = { camera, todaysShelves, shelves: SHELVES }; camera(0, true);
