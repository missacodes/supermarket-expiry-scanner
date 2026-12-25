/* Where things go on the photo. Three functions, and nothing to install.

   pack     { state, left, top, right, bottom, date }, in the picture's own pixels.
            state is "fine", "remove" or "check".
            date is the printed date, { left, top, right, bottom }. Leave it out when it isn't visible.
   picture  { width, height }, the picture's own size.
   space    { width, height }, the size of its .photo on the screen, in px.
            When that size changes, ask again.

   Everything that comes back is in px, measured from the top left of the .photo. */

const AIR = 3;  // between a pack and its line, when there is room
const EDGE = 2; // the white edge outside the line

/* The line and the mark at each size. The same numbers as the box in tokens.css. Change both. */
const SIZES = {
  close: { fine: [7, 60], work: [7, 60] },
  normal: { fine: [3, 28], work: [5, 36] },
  tight: { fine: [3, 24], work: [5, 32] },
  tiny: { fine: [2, 16], work: [4, 22] },
};
const lineAndMark = (size, state) => SIZES[size][state === "fine" ? "fine" : "work"];

/* One size for the whole photo, set by the middle pack, so the marks match.
   Only a pack too narrow for that size drops to a smaller one. */
const ORDER = ["tiny", "tight", "normal"];
const forPhoto = (width) => (width < 48 ? "tiny" : width < 80 ? "tight" : "normal");
const forPack = (width) => (width < 40 ? "tiny" : width < 64 ? "tight" : "normal");
const smaller = (a, b) => ORDER[Math.min(ORDER.indexOf(a), ORDER.indexOf(b))];
const middle = (list) => [...list].sort((a, b) => a - b)[Math.floor(list.length / 2)];

const overlap = (a1, a2, b1, b2) => Math.min(a2, b2) - Math.max(a1, b1);

/* How a .photo shows its picture: all of it, standing on the shelf edge.
   With data-live it fills the space instead, and what doesn't fit is cut off. */
function fit(picture, space, live) {
  const across = space.width / picture.width;
  const down = space.height / picture.height;
  const scale = live ? Math.max(across, down) : Math.min(across, down);
  return {
    scale,
    left: (space.width - picture.width * scale) / 2,
    top: (space.height - picture.height * scale) * (live ? 0.5 : 1),
  };
}

const moved = (r, { scale, left, top }) => ({
  left: r.left * scale + left,
  top: r.top * scale + top,
  right: r.right * scale + left,
  bottom: r.bottom * scale + top,
});

/* The first corner where the mark doesn't touch the printed date, or the one that covers least of it. */
function freeCorner(box, mark, date) {
  const covered = (corner) => {
    if (!date) return 0;
    const x = corner.endsWith("left") ? box.left : box.right - mark;
    const y = corner.startsWith("top") ? box.top : box.bottom - mark;
    const w = overlap(x, x + mark, date.left, date.right);
    const h = overlap(y, y + mark, date.top, date.bottom);
    return w > 0 && h > 0 ? w * h : 0;
  };
  const corners = ["top-left", "top-right", "bottom-left", "bottom-right"];
  return corners.reduce((best, next) => (covered(next) < covered(best) ? next : best));
}

/* A box for every pack, in the same order: [{ state, size, corner, left, top, width, height, hidden }]
   live: true on the camera and the scan, where the picture fills the screen.
   hidden: true when a pack is off the edge of the screen there. Don't draw that one. */
export function placeBoxes(packs, picture, space, live = false) {
  if (!packs.length) return [];
  const f = fit(picture, space, live);
  const seen = packs.map((p) => ({ ...moved(p, f), state: p.state, date: p.date && moved(p.date, f) }));
  const usual = forPhoto(middle(seen.map((p) => p.right - p.left)));

  return seen.map((pack, i) => {
    const size = smaller(usual, forPack(pack.right - pack.left));
    const [line, mark] = lineAndMark(size, pack.state);

    // The gap on each side: to the next pack, or twice the way to the edge of the photo.
    const gap = {
      left: 2 * pack.left,
      right: 2 * (space.width - pack.right),
      top: 2 * pack.top,
      bottom: 2 * (space.height - pack.bottom),
    };
    seen.forEach((other, j) => {
      if (i === j) return;
      const side = overlap(pack.top, pack.bottom, other.top, other.bottom);
      const above = overlap(pack.left, pack.right, other.left, other.right);
      if (side > 0 && side >= above) {
        if (other.left > pack.left) gap.right = Math.min(gap.right, other.left - pack.right);
        else gap.left = Math.min(gap.left, pack.left - other.right);
      } else if (above > 0) {
        if (other.top > pack.top) gap.bottom = Math.min(gap.bottom, other.top - pack.bottom);
        else gap.top = Math.min(gap.top, pack.top - other.bottom);
      }
    });

    // Out by the line and its air when there is room, less when there isn't, inwards when packs touch.
    const out = (g) => Math.min(line + AIR, g / 2 - EDGE);
    const box = {
      left: pack.left - out(gap.left),
      top: pack.top - out(gap.top),
      right: pack.right + out(gap.right),
      bottom: pack.bottom + out(gap.bottom),
    };
    const width = box.right - box.left;
    const height = box.bottom - box.top;
    return {
      state: pack.state,
      size,
      corner: freeCorner(box, mark, pack.date),
      left: box.left,
      top: box.top,
      width,
      height,
      hidden: width < mark || height < mark,
    };
  });
}

/* One pack, as big as it fits, in the middle and clear of the phone's clock.
   Gives back { picture, box }. Put picture's left, top, width and height on the <img>. */
export function closeUp(pack, picture, space) {
  const [line, mark] = lineAndMark("close", pack.state);
  const out = line + AIR;
  const room = { left: 24, top: 60, width: space.width - 48, height: space.height - 84 };
  const width = pack.right - pack.left;
  const height = pack.bottom - pack.top;
  const scale = Math.min((room.width - 2 * out) / width, (room.height - 2 * out) / height);
  const f = {
    scale,
    left: room.left + room.width / 2 - ((pack.left + pack.right) / 2) * scale,
    top: room.top + room.height / 2 - ((pack.top + pack.bottom) / 2) * scale,
  };
  const p = moved(pack, f);
  const box = { left: p.left - out, top: p.top - out, right: p.right + out, bottom: p.bottom + out };
  return {
    picture: { left: f.left, top: f.top, width: picture.width * scale, height: picture.height * scale },
    box: {
      state: pack.state,
      size: "close",
      corner: freeCorner(box, mark, pack.date && moved(pack.date, f)),
      left: box.left,
      top: box.top,
      width: box.right - box.left,
      height: box.bottom - box.top,
    },
  };
}

/* The small square picture in a row. It shows the printed date and what is above it,
   or the middle of the pack when there is no date.
   Gives back left, top, width and height for the <img> inside .crop. */
export function smallPicture(pack, picture, size = 58) {
  const width = pack.right - pack.left;
  const height = pack.bottom - pack.top;
  const side = Math.min(width, height) * 0.95;
  const best = pack.date ? pack.date.bottom + side * 0.2 - side : (pack.top + pack.bottom - side) / 2;
  const top = Math.min(Math.max(best, pack.top), pack.bottom - side);
  const left = (pack.left + pack.right - side) / 2;
  const scale = size / side;
  return { left: -left * scale, top: -top * scale, width: picture.width * scale, height: picture.height * scale };
}
