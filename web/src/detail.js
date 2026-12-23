/**
 * The detail panel of one edition: facts, deadlines with their history,
 * rankings and the buttons to add dates to a calendar. It shows the summary
 * at once and fills in the full record when it has loaded.
 */
import { calendarItems, cityCountry } from "./calendar_items.js";
import { subscribeLinks } from "./calendar_links.js";
import { loadEdition, loadedEdition } from "./data.js";
import { countryKey, isRatingFamily, rankIn } from "./filters.js";
import { buildIcs } from "./ics.js";
import { isSafeSeriesId } from "./series_ics.js";
import { countryName, t, typeLabels } from "./i18n.js";
import { familyOf, groupRanks, runsText } from "./rank_groups.js";
import { extraLabel, isWorkshop, milestoneType, milestonesOf, shortName, sourceName, statusOf, valueOf, venuesOf } from "./model.js";
import { localDay } from "./events.js";
import { countdown, formatLocal, formatOriginal, formatRange, formatDay } from "./timefmt.js";

/**
 * Small glyphs for the calendar choices. Apple and Google Calendar are from
 * Simple Icons (CC0 1.0). Outlook and the download arrow are plain shapes.
 * They draw with ``currentColor``, so they read in dark and light.
 */
const CALENDAR_ICONS = {
  apple: '<svg class="cal-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701"/></svg>',
  google: '<svg class="cal-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M18.316 5.684H24v12.632h-5.684V5.684zM5.684 24h12.632v-5.684H5.684V24zM18.316 5.684V0H1.895A1.894 1.894 0 0 0 0 1.895v16.421h5.684V5.684h12.632zm-7.207 6.25v-.065c.272-.144.5-.349.687-.617s.279-.595.279-.982c0-.379-.099-.72-.3-1.025a2.05 2.05 0 0 0-.832-.714 2.703 2.703 0 0 0-1.197-.257c-.6 0-1.094.156-1.481.467-.386.311-.65.671-.793 1.078l1.085.452c.086-.249.224-.461.413-.633.189-.172.445-.257.767-.257.33 0 .602.088.816.264a.86.86 0 0 1 .322.703c0 .33-.12.589-.36.778-.24.19-.535.284-.886.284h-.567v1.085h.633c.407 0 .748.109 1.02.327.272.218.407.499.407.843 0 .336-.129.614-.387.832s-.565.327-.924.327c-.351 0-.651-.103-.897-.311-.248-.208-.422-.502-.521-.881l-1.096.452c.178.616.505 1.082.977 1.401.472.319.984.478 1.538.477a2.84 2.84 0 0 0 1.293-.291c.382-.193.684-.458.902-.794.218-.336.327-.72.327-1.149 0-.429-.115-.797-.344-1.105a2.067 2.067 0 0 0-.881-.689zm2.093-1.931l.602.913L15 10.045v5.744h1.187V8.446h-.827l-2.158 1.557zM22.105 0h-3.289v5.184H24V1.895A1.894 1.894 0 0 0 22.105 0zm-3.289 23.5l4.684-4.684h-4.684V23.5zM0 22.105C0 23.152.848 24 1.895 24h3.289v-5.184H0v3.289z"/></svg>',
  outlook: '<svg class="cal-icon" viewBox="0 0 24 24" aria-hidden="true"><path fill-rule="evenodd" d="M2 5.5 14 3v18L2 18.5zm6 3.2c-1.9 0-3.2 1.5-3.2 3.4S6.1 15.4 8 15.4s3.2-1.5 3.2-3.3S9.9 8.7 8 8.7zm0 1.6c.9 0 1.5.8 1.5 1.8S8.9 13.8 8 13.8s-1.5-.8-1.5-1.7.6-1.8 1.5-1.8zM15.5 7H21a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1h-5.5v-2.2l2.6 1.7 3.4-2.3V10l-3.4 2.3-2.6-1.7z"/></svg>',
  ics: '<svg class="cal-icon line" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11M7 10.5l5 5 5-5M5 19.5h14"/></svg>',
};

/** Readable names of the data sources, by their id in the data. */
const SOURCE_LABELS = {
  aideadlines: "AI Deadlines",
  ccfddl: "CCF Deadlines",
  conferencepartner: "Conference Partner",
  easychair: "EasyChair",
  eai: "EAI",
  edas: "EDAS",
  ieeecalendar: "IEEE Conference Calendar",
  official: "Official website",
  openreview: "OpenReview",
  sample: "Sample data",
  secdeadlines: "Security Deadlines",
  wikicfp: "WikiCFP",
};

/**
 * Readable name of the source of a record.
 *
 * Parameters
 * ----------
 * source
 *     Source entry with ``source`` and ``url``.
 *
 * Returns
 * -------
 * The name, or null when the source has neither id nor address.
 */
function sourceLabel(source) {
  const name = sourceName(source);
  return name ? SOURCE_LABELS[name] || name : null;
}

/**
 * Host of an address without "www.", or empty.
 *
 * Parameters
 * ----------
 * url
 *     Address.
 *
 * Returns
 * -------
 * The host.
 */
function hostOf(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "";
  }
}

/**
 * A tile that links to a page, in the style of the rank tiles: a small
 * caption over a bold name and an arrow.
 *
 * Parameters
 * ----------
 * href
 *     Address. Only http and https make a link.
 * name
 *     Main text.
 * caption
 *     Small text above the name, or empty.
 *
 * Returns
 * -------
 * A list item.
 */
function linkTile(href, name, caption = "") {
  const item = make("li");
  const tile = /^https?:\/\//i.test(String(href || "")) ? make("a", "link-tile") : make("span", "link-tile");
  if (tile.tagName === "A") {
    tile.href = href;
    tile.target = "_blank";
    tile.rel = "noopener noreferrer";
  }
  const text = make("span", "link-tile-text");
  if (caption) text.append(make("span", "link-tile-caption", caption));
  text.append(make("span", "link-tile-name", name));
  tile.append(text);
  if (tile.tagName === "A") {
    const arrow = make("span", "link-tile-arrow");
    arrow.setAttribute("aria-hidden", "true");
    arrow.innerHTML = '<svg viewBox="0 0 24 24"><path d="M8 16l8-8M10 8h6v6" /></svg>';
    tile.append(arrow);
  }
  item.append(tile);
  return item;
}

/**
 * Make an element with a class and text.
 *
 * Parameters
 * ----------
 * tag
 *     Tag name.
 * className
 *     Class names, or empty.
 * text
 *     Text content, or empty.
 *
 * Returns
 * -------
 * The new element.
 */
function make(tag, className = "", text = "") {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text) element.textContent = text;
  return element;
}

/**
 * A link that opens in a new tab.
 *
 * Parameters
 * ----------
 * href
 *     Address. Only http and https are allowed.
 * text
 *     Link text.
 * className
 *     Class names.
 *
 * Returns
 * -------
 * The link, or a plain span when the address is not http or https.
 */
function link(href, text, className = "") {
  if (!/^https?:\/\//i.test(String(href || ""))) return make("span", className, text);
  const anchor = make("a", className, text);
  anchor.href = href;
  anchor.target = "_blank";
  anchor.rel = "noopener noreferrer";
  return anchor;
}

/**
 * A titled section of the panel.
 *
 * Parameters
 * ----------
 * title
 *     Section title.
 *
 * Returns
 * -------
 * The section element.
 */
function section(title) {
  const element = make("section", "detail-section");
  element.append(make("h3", "", title));
  return element;
}

/**
 * Save text as a file in the browser.
 *
 * Parameters
 * ----------
 * text
 *     File content.
 * name
 *     File name.
 * type
 *     MIME type.
 */
export function downloadText(text, name, type = "text/calendar") {
  const url = URL.createObjectURL(new Blob([text], { type: `${type};charset=utf-8` }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

/**
 * Milestones of a detail record, grouped by track. Summaries have no tracks,
 * so their flat list becomes one group per track.
 *
 * Parameters
 * ----------
 * edition
 *     Edition detail or summary.
 *
 * Returns
 * -------
 * A list of ``{id, milestones}``.
 */
function tracksOf(edition) {
  if (Array.isArray(edition.tracks) && edition.tracks.length) {
    return edition.tracks.filter(Boolean).map((track) => ({
      id: track.id || "main",
      milestones: Array.isArray(track.milestones) ? track.milestones.filter(Boolean) : [],
    }));
  }
  const groups = new Map();
  for (const milestone of milestonesOf(edition)) {
    const track = milestone.track || "main";
    if (!groups.has(track)) groups.set(track, []);
    groups.get(track).push(milestone);
  }
  return [...groups].map(([id, milestones]) => ({ id, milestones }));
}

/**
 * Create the detail panel.
 *
 * Parameters
 * ----------
 * panel
 *     The aside that holds the panel.
 * context
 *     Object with ``rankings``, ``rankSources``, ``topics`` (id to name),
 *     ``editionsById``, ``onOpen(id)``, ``onClose()`` and
 *     ``findOpener(id)``, which returns an element to focus when the one
 *     that opened the panel is gone, or null.
 *
 * Returns
 * -------
 * An object with ``open(id, opener)``, ``close()``, ``isOpen()`` and
 * ``currentId()``.
 */
export function createDetail(panel, context) {
  let currentId = "";
  let opener = null;
  let openerId = "";
  let token = 0;

  function close() {
    if (!currentId) return;
    const active = document.activeElement;
    const hadFocus = !active || active === document.body || panel.contains(active);
    const closedId = currentId;
    currentId = "";
    token += 1;
    panel.hidden = true;
    panel.replaceChildren();
    if (hadFocus) {
      // The opener can be gone when the view was drawn again meanwhile.
      const target = opener && document.contains(opener)
        ? opener
        : context.findOpener && context.findOpener(openerId || closedId);
      if (target) target.focus();
    }
    opener = null;
    openerId = "";
    context.onClose();
  }

  panel.addEventListener("keydown", (event) => {
    if (event.key === "Escape") close();
  });

  function open(id, from = null) {
    const summary = context.editionsById.get(id);
    currentId = id;
    if (from) {
      opener = from;
      openerId = id;
    }
    token += 1;
    const mine = token;
    panel.hidden = false;
    if (context.onOpen) context.onOpen(id);
    if (!summary) {
      render({ id, missing: true }, null, true);
      return;
    }
    // A record that already arrived, as after a hover or an earlier open,
    // draws at once in full.
    const ready = loadedEdition(id);
    if (ready) {
      render({ ...summary, ...ready }, null, true);
      return;
    }
    // Otherwise draw the title and facts from the summary now, with fixed
    // placeholders for the rest, and put the rest in their place when the
    // record arrives, so nothing above moves.
    render(summary, "loading", true);
    loadEdition(id).then(
      (full) => mine === token && fill({ ...summary, ...full }),
      () => mine === token && fill(summary, true),
    );
  }

  /**
   * Put the sections that need the full record where the placeholders are.
   *
   * Parameters
   * ----------
   * edition
   *     The edition, full or only its summary.
   * failed
   *     True when the record could not be loaded.
   */
  function fill(edition, failed = false) {
    const skeleton = panel.querySelector(".detail-skeleton");
    if (!skeleton) {
      render(edition, failed ? "error" : null);
      return;
    }
    const hadFocus = skeleton.contains(document.activeElement);
    const parts = [];
    if (failed) parts.push(make("p", "note", t("detail.load_error")));
    parts.push(...laterSections(edition));
    skeleton.replaceWith(...parts);
    const badge = panel.querySelector(".head-rank");
    const fresh = rankBadge(edition);
    if (badge && fresh) badge.replaceWith(fresh);
    else if (!badge && fresh) panel.querySelector(".detail-head > div").append(fresh);
    if (hadFocus) panel.querySelector(".detail-head .btn.icon").focus();
  }

  /**
   * The best rank of an edition, as the badge under its name.
   *
   * Returns
   * -------
   * The badge, or null when no table lists it.
   */
  function rankBadge(edition) {
    if (edition.missing || !context.rankSources.length) return null;
    // A field rating (MSAR) is a number within one field, not a tier, so
    // it never stands as the conference's headline rank.
    const best = ranksOf(edition).find((entry) => entry.rank && !isRatingFamily(familyOf(entry.source)));
    if (!best) return null;
    const badge = make("p", "head-rank");
    badge.append(make("span", "rank-pill", best.rank), document.createTextNode(` ${best.source.label || best.source.id}`));
    return badge;
  }

  /**
   * Fixed placeholders for the sections that wait for the full record.
   *
   * Returns
   * -------
   * One element that holds them.
   */
  function skeletonSections() {
    const element = make("div", "detail-skeleton");
    element.setAttribute("aria-busy", "true");
    const status = make("p", "visually-hidden", t("detail.loading"));
    status.setAttribute("role", "status");
    element.append(status);
    for (const [title, kind] of [[t("detail.deadlines"), "rows"], [t("detail.add"), "choices"], [t("detail.ranks"), "tiles"]]) {
      const part = section(title);
      const block = make("div", `skeleton skeleton-${kind}`);
      block.setAttribute("aria-hidden", "true");
      const count = kind === "rows" ? 4 : kind === "choices" ? 4 : 2;
      for (let index = 0; index < count; index += 1) block.append(make("span", "skeleton-bar"));
      part.append(block);
      element.append(part);
    }
    return element;
  }

  /**
   * The sections after the facts, which need the full record.
   *
   * Returns
   * -------
   * A list of sections.
   */
  function laterSections(edition) {
    const parts = [deadlinesSection(edition), addSection(edition), ranksSection(edition)];
    const history = historySection(edition);
    if (history) parts.push(history);
    const extra = extraSection(edition);
    if (extra) parts.push(extra);
    return parts;
  }

  function render(edition, state, focus = false) {
    // Drawing again removes the focused element, so keep focus in the panel.
    const hadFocus = panel.contains(document.activeElement);
    panel.replaceChildren();
    const head = make("div", "detail-head");
    const titles = make("div");
    const title = make("h2", "", edition.missing ? t("detail.not_found") : shortName(edition));
    title.id = "detail-title";
    titles.append(title);
    if (edition.name) titles.append(make("p", "sub", edition.name));
    const badge = rankBadge(edition);
    if (badge) titles.append(badge);
    const closeButton = make("button", "btn icon");
    closeButton.type = "button";
    closeButton.setAttribute("aria-label", t("detail.close"));
    closeButton.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>';
    closeButton.addEventListener("click", close);
    head.append(titles, closeButton);
    const body = make("div", "detail-body");
    // The handle of the bottom sheet on phones, dragged down to close.
    const grabber = make("div", "sheet-grabber");
    grabber.setAttribute("aria-hidden", "true");
    panel.append(grabber, head, body);
    if (focus || hadFocus) closeButton.focus();
    if (edition.missing) return;

    if (state === "error") body.append(make("p", "note", t("detail.load_error")));
    body.append(factsSection(edition));
    if (state === "loading") body.append(skeletonSections());
    else body.append(...laterSections(edition));
  }

  function factsSection(edition) {
    const element = make("section", "detail-section");
    const facts = make("dl", "facts");
    const fact = (label, value) => {
      if (value === null || value === undefined || value === "") return;
      facts.append(make("dt", "", label));
      const cell = make("dd");
      if (value instanceof Node) cell.append(value);
      else cell.textContent = value;
      facts.append(cell);
    };
    fact(t("detail.kind"), isWorkshop(edition) ? t("kind.workshop") : t("kind.conference"));
    const range = formatRange(edition.start, edition.end);
    fact(t("detail.dates"), range && edition.start ? goButton(edition.start, range, "fact-go") : range || t("detail.no_info"));
    const country = countryKey(edition);
    const place = [edition.city, country === "unknown" ? null : countryName(country)].filter(Boolean).join(", ");
    const status = statusOf(edition.country);
    let placeText = place || t("detail.unknown_country");
    if (place && status === "ambiguous") placeText += ` (${t("detail.ambiguous_country").toLowerCase()})`;
    const venues = venuesOf(edition);
    if (venues.length) {
      // One line for each venue: the place, then its role and own days.
      const list = make("ul", "venue-list");
      for (const venue of venues) {
        const item = make("li", "venue");
        item.append(make("span", "venue-place", cityCountry(venue.city, venue.country, countryName)));
        const role = venue.role === "primary" ? "main" : venue.role;
        const notes = [role ? t(`venue.${role}`) : null, venue.start ? formatRange(venue.start, venue.end) : null].filter(Boolean);
        if (notes.length) item.append(make("span", "venue-note", notes.join(" · ")));
        list.append(item);
      }
      fact(t(venues.length > 1 ? "detail.places" : "detail.place"), list);
    } else fact(t("detail.place"), placeText);
    if (edition.homepage) fact(t("detail.homepage"), link(edition.homepage, edition.homepage.replace(/^https?:\/\//, "").replace(/\/$/, "")));
    fact(t("detail.publisher"), valueOf(edition.publisher));
    const topics = valueOf(edition.topics);
    if (Array.isArray(topics) && topics.length) {
      const list = make("ul", "tag-list");
      for (const topic of topics) list.append(make("li", "tag", context.topics.get(topic) || topic));
      fact(t("detail.topics"), list);
    }
    if (edition.parent_id) {
      const parent = context.editionsById.get(edition.parent_id);
      const button = make("button", "btn subtle", parent ? shortName(parent) : edition.parent_id);
      button.type = "button";
      button.style.padding = "0";
      button.style.minHeight = "0";
      button.addEventListener("click", () => open(edition.parent_id));
      fact(t("detail.parent"), button);
    }
    element.append(facts);
    if (Array.isArray(edition.flags) && edition.flags.length) {
      const list = make("ul", "tag-list");
      list.style.marginTop = "10px";
      list.setAttribute("aria-label", t("detail.flags"));
      for (const flag of edition.flags) list.append(make("li", "tag warn", t(`flag.${flag}`)));
      element.append(list);
    }
    return element;
  }

  /**
   * A button that shows a day in the calendar.
   *
   * Parameters
   * ----------
   * day
   *     Day as ``YYYY-MM-DD``, or a time stamp whose date is used.
   * text
   *     Text of the button, or empty to fill it later.
   * className
   *     Class of the button.
   *
   * Returns
   * -------
   * The button.
   */
  function goButton(day, text, className) {
    const target = String(day).slice(0, 10);
    const button = make("button", className, text);
    button.type = "button";
    button.title = t("detail.show_in_calendar", { day: formatDay(target) });
    button.addEventListener("click", () => {
      if (context.onGoToDate) context.onGoToDate(target);
    });
    return button;
  }

  function milestoneRow(milestone, labels) {
    const type = milestoneType(milestone.type);
    const row = make("li", "ms");
    row.style.setProperty("--ev", `var(--c-${type})`);
    const status = milestone.status || "confirmed";
    if (status === "tentative" || status === "predicted") row.classList.add("uncertain");
    const head = make("div", "ms-head");
    head.append(make("span", "", extraLabel(milestone.label, labels[type]) ? `${labels[type]}: ${milestone.label}` : labels[type]));
    if (status !== "confirmed") head.append(make("span", "tag", t(`status.${status}`)));
    if (milestone.extended_count > 0) head.append(make("span", "tag", t("detail.extended", { count: milestone.extended_count })));
    // The date part opens that day in the calendar, the links stay apart.
    const day = milestone.at && status !== "tbd" ? localDay(milestone.at) : "";
    const main = day ? goButton(day, "", "ms-go") : make("div", "ms-go");
    main.append(head);
    row.append(main);
    if (milestone.at && status !== "tbd") {
      const original = formatOriginal(milestone.at);
      const local = formatLocal(milestone.at);
      const time = make("div", "ms-time", original || local || "");
      if (local && local !== original) {
        time.append(document.createTextNode(" "));
        time.append(make("span", "ms-local", t("detail.local_time", { time: local })));
      }
      main.append(time);
      const left = countdown(milestone.at, new Date());
      if (left) {
        const text = left.days > 0 ? t("detail.countdown", left) : t("detail.countdown_hours", left);
        main.append(make("div", "countdown", text));
      }
    }
    const meta = make("div", "ms-meta");
    if (milestone.time_assumed) {
      // Only a mark on the time, its meaning in its label.
      const mark = make("span", "ms-assumed", "≈");
      mark.title = t("detail.time_assumed");
      mark.setAttribute("aria-label", t("detail.time_assumed"));
      mark.setAttribute("role", "img");
      head.append(mark);
    }
    for (const source of milestone.sources || []) {
      const name = sourceLabel(source);
      if (name) meta.append(link(source.url, t("detail.source", { name })));
    }
    if (meta.childNodes.length) row.append(meta);
    return row;
  }

  function deadlinesSection(edition) {
    const element = section(t("detail.deadlines"));
    const labels = typeLabels();
    const tracks = tracksOf(edition);
    let any = false;
    for (const track of tracks) {
      const milestones = track.milestones.slice().sort((a, b) => String(a.at).localeCompare(String(b.at)));
      if (!milestones.length) continue;
      any = true;
      if (tracks.length > 1 || track.id !== "main") element.append(make("p", "track-title", t("detail.track", { name: track.id })));
      const list = make("ul", "ms-list");
      for (const milestone of milestones) list.append(milestoneRow(milestone, labels));
      element.append(list);
    }
    if (!any) element.append(make("p", "note", t("detail.no_info")));
    return element;
  }

  function addSection(edition) {
    const element = section(t("detail.add"));
    const labels = typeLabels();
    // Every dated milestone of every track, plus the event days once.
    const all = [];
    if (edition.start) all.push({ type: "conference", track: "main" });
    for (const track of tracksOf(edition)) {
      for (const milestone of track.milestones) {
        if (!milestone.at || milestone.status === "tbd" || milestoneType(milestone.type) === "conference") continue;
        all.push({ ...milestone, track: milestone.track || track.id });
      }
    }
    const options = { labels, siteUrl: window.location.href, countryName, locale: "en" };
    const items = calendarItems(edition, all, options);
    const name = shortName(edition);
    const download = () => downloadText(buildIcs(items, { name }), `${edition.id}.ics`);
    // The series calendar holds every date of this edition and follows
    // later extensions, so one click adds them all.
    const feed = isSafeSeriesId(edition.series_id)
      ? subscribeLinks(new URL(`ics/${encodeURIComponent(edition.series_id)}.ics`, document.baseURI).href, name)
      : null;
    const list = make("div", "add-cal");
    const choice = (key, href, onClick) => {
      const label = t(`detail.cal_${key}`);
      let control;
      if (href) {
        control = make("a", "btn add-choice");
        control.href = href;
        if (/^https:/i.test(href)) {
          control.target = "_blank";
          control.rel = "noopener noreferrer";
        }
      } else {
        control = make("button", "btn add-choice");
        control.type = "button";
        control.addEventListener("click", onClick);
      }
      control.dataset.calendar = key;
      control.innerHTML = CALENDAR_ICONS[key];
      control.append(make("span", "", label));
      list.append(control);
    };
    if (!items.length) {
      element.append(make("p", "note", t("detail.no_info")));
      return element;
    }
    choice("apple", feed && feed.apple, download);
    if (feed) {
      choice("google", feed.google);
      choice("outlook", feed.outlook);
    }
    choice("ics", null, download);
    element.append(list);
    return element;
  }

  /**
   * Rank of an edition in every loaded table.
   *
   * Returns
   * -------
   * A list of ``{ source, rank, match }`` in the order of the tables.
   */
  function ranksOf(edition) {
    const detail = edition.rankings || {};
    return context.rankSources.map((source) => {
      const entry = detail[source.id];
      const rank = entry ? entry.rank : rankIn(edition, source.id, context.rankings);
      const match = entry ? entry.match : (edition.rank_latest && edition.rank_latest.source === source.id ? edition.rank_latest.match : null);
      return { source, rank: rank && (!match || match !== "none") ? rank : null, match };
    });
  }

  function ranksSection(edition) {
    const element = section(t("detail.ranks"));
    // Only the tables that list this conference, in the order of the
    // tables, so a new table shows here without code changes.
    const listed = context.rankSources.length ? ranksOf(edition).filter((entry) => entry.rank) : [];
    if (!listed.length) {
      element.append(make("p", "note", t("detail.rank_none")));
      return element;
    }
    const grid = make("ul", "rank-grid");
    // One block per family: the newest rank large, the other years below.
    for (const { family, latest, runs } of groupRanks(listed)) {
      const { source, rank, match } = latest;
      const label = source.label || source.id;
      const tile = make("li", "rank-tile");
      tile.append(make("span", "rank-src", family));
      const line = make("span", "rank-line");
      const rating = isRatingFamily(family);
      const shown = rating ? t("detail.field_rating", { rating: rank }) : rank;
      const value = make("span", rating ? "rank-val rating" : "rank-val", shown);
      line.append(value, make("span", "rank-year", label));
      tile.append(line);
      let note = "";
      if (match && match !== "none" && match !== "ambiguous" && match !== "exact_acronym") {
        note = t(`detail.rank_match.${match}`);
        if (match === "fuzzy_title") value.append(make("span", "rank-approx", "≈"));
      }
      if (note) tile.title = note;
      let spoken = t("detail.rank_aria", { family, rank: shown, table: label }) + (note ? `, ${note}` : "");
      if (runs.length) {
        const text = runsText(runs);
        tile.append(make("span", "rank-history", text));
        spoken += `. ${t("detail.rank_earlier", { history: text })}`;
      }
      tile.setAttribute("aria-label", spoken);
      grid.append(tile);
    }
    element.append(grid);
    return element;
  }

  function historySection(edition) {
    const entries = [];
    for (const track of tracksOf(edition)) {
      for (const milestone of track.milestones) {
        for (const change of milestone.history || []) if (change) entries.push({ milestone, change });
      }
    }
    if (!Array.isArray(edition.tracks)) return null;
    const element = section(t("detail.history"));
    if (!entries.length) {
      element.append(make("p", "note", t("detail.history_empty")));
      return element;
    }
    entries.sort((a, b) => String(b.change.detected_at).localeCompare(String(a.change.detected_at)));
    const labels = typeLabels();
    const list = make("ul", "history");
    for (const { milestone, change } of entries) {
      const item = make("li");
      const kind = t(`detail.history.${change.kind}`);
      const name = labels[milestoneType(milestone.type)];
      item.append(make("strong", "", `${name}: ${kind}`));
      item.append(document.createElement("br"));
      item.append(document.createTextNode(t("detail.history_line", {
        from: formatOriginal(change.old) || change.old || "?",
        to: formatOriginal(change.new) || change.new || "?",
        seen: formatDay(String(change.detected_at || "").slice(0, 10)) || "?",
      })));
      list.append(item);
    }
    element.append(list);
    return element;
  }

  function extraSection(edition) {
    const proceedings = Array.isArray(edition.proceedings) ? edition.proceedings.filter((entry) => entry && entry.url) : [];
    // One tile per source, the same source listed twice only once.
    const seen = new Set();
    const sources = (Array.isArray(edition.sources) ? edition.sources : []).filter((source) => {
      const name = sourceLabel(source);
      const key = `${name}|${source && source.url}`;
      if (!name || seen.has(key)) return false;
      seen.add(key);
      return true;
    });
    if (!proceedings.length && !sources.length) return null;
    const element = make("section", "detail-section");
    if (proceedings.length) {
      element.append(make("h3", "", t("detail.proceedings")));
      const list = make("ul", "link-grid");
      for (const entry of proceedings.slice().sort((a, b) => (b.year || 0) - (a.year || 0))) {
        list.append(linkTile(entry.url, String(entry.year || hostOf(entry.url) || entry.url), hostOf(entry.url)));
      }
      element.append(list);
    }
    if (sources.length) {
      const title = make("h3", "", t("detail.sources"));
      if (proceedings.length) title.style.marginTop = "14px";
      element.append(title);
      const list = make("ul", "link-grid");
      for (const source of sources) list.append(linkTile(source.url, sourceLabel(source), hostOf(source.url)));
      element.append(list);
    }
    return element;
  }

  return {
    open,
    close,
    isOpen: () => Boolean(currentId),
    currentId: () => currentId,
  };
}
