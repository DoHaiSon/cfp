/**
 * The detail panel of one edition: facts, deadlines with their history,
 * rankings and the buttons to add dates to a calendar. It shows the summary
 * at once and fills in the full record when it has loaded.
 */
import { calendarItems } from "./calendar_items.js";
import { googleLink, outlookLink } from "./calendar_links.js";
import { loadEdition } from "./data.js";
import { countryKey, rankIn } from "./filters.js";
import { buildIcs } from "./ics.js";
import { countryName, t, typeLabels } from "./i18n.js";
import { extraLabel, isWorkshop, milestoneType, milestonesOf, shortName, sourceName, statusOf, valueOf } from "./model.js";
import { countdown, formatLocal, formatOriginal, formatRange, formatDay } from "./timefmt.js";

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
 * A short message at the bottom of the screen.
 *
 * Parameters
 * ----------
 * text
 *     Message.
 */
export function toast(text) {
  const element = make("div", "toast", text);
  element.setAttribute("role", "status");
  document.body.append(element);
  setTimeout(() => element.remove(), 2200);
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
    render(summary, "loading", true);
    loadEdition(id).then(
      (full) => mine === token && render({ ...summary, ...full }, null),
      () => mine === token && render(summary, "error"),
    );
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
    if (!edition.missing && context.rankSources.length) {
      const best = ranksOf(edition).find((entry) => entry.rank);
      if (best) {
        const badge = make("p", "head-rank");
        badge.append(make("span", "rank-pill", best.rank), document.createTextNode(` ${best.source.label || best.source.id}`));
        titles.append(badge);
      }
    }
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

    if (state === "loading") body.append(make("p", "note", t("detail.loading")));
    if (state === "error") body.append(make("p", "note", t("detail.load_error")));

    body.append(factsSection(edition));
    body.append(deadlinesSection(edition));
    body.append(addSection(edition));
    body.append(ranksSection(edition));
    const history = historySection(edition);
    if (history) body.append(history);
    const extra = extraSection(edition);
    if (extra) body.append(extra);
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
    fact(t("detail.dates"), formatRange(edition.start, edition.end) || t("detail.no_info"));
    const country = countryKey(edition);
    const place = [edition.city, country === "unknown" ? null : countryName(country)].filter(Boolean).join(", ");
    const status = statusOf(edition.country);
    let placeText = place || t("detail.unknown_country");
    if (place && status === "ambiguous") placeText += ` (${t("detail.ambiguous_country").toLowerCase()})`;
    fact(t("detail.place"), placeText);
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
    row.append(head);
    if (milestone.at && status !== "tbd") {
      const original = formatOriginal(milestone.at);
      const local = formatLocal(milestone.at);
      const time = make("div", "ms-time", original || local || "");
      if (local && local !== original) {
        time.append(document.createTextNode(" "));
        time.append(make("span", "ms-local", t("detail.local_time", { time: local })));
      }
      row.append(time);
      const left = countdown(milestone.at, new Date());
      if (left) {
        const text = left.days > 0 ? t("detail.countdown", left) : t("detail.countdown_hours", left);
        row.append(make("div", "countdown", text));
      }
    }
    const meta = make("div", "ms-meta");
    if (milestone.time_assumed) meta.append(make("span", "", t("detail.time_assumed")));
    for (const source of milestone.sources || []) {
      const name = sourceName(source);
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
    element.append(make("p", "note", t("detail.add_hint")));
    const labels = typeLabels();
    const choices = [];
    if (edition.start) choices.push({ type: "conference", track: "main", checked: true });
    for (const track of tracksOf(edition)) {
      for (const milestone of track.milestones) {
        // The event days are offered once above, from the start and end.
        if (!milestone.at || milestone.status === "tbd" || milestoneType(milestone.type) === "conference") continue;
        choices.push({ ...milestone, track: milestone.track || track.id, checked: milestoneType(milestone.type) === "submission" });
      }
    }
    const options = { labels, siteUrl: window.location.href, countryName, locale: "en" };
    const list = make("div", "add-list");
    for (const choice of choices) {
      const [item] = calendarItems(edition, [choice], options);
      if (!item) continue;
      const row = make("div", "add-row");
      const label = make("label", "check");
      const box = make("input");
      box.type = "checkbox";
      box.checked = choice.checked;
      box.addEventListener("change", () => {
        choice.checked = box.checked;
      });
      const when = item.allDay ? formatRange(item.start, edition.end || item.start) : formatLocal(choice.at);
      label.append(box, make("span", "", `${item.title.split(" · ").slice(1).join(" · ")} · ${when}`));
      row.append(label);
      const buttons = make("div", "button-row add-links");
      buttons.append(
        link(googleLink(item), t("detail.google"), "btn"),
        link(outlookLink(item, "personal"), t("detail.outlook_personal"), "btn"),
        link(outlookLink(item, "work"), t("detail.outlook_work"), "btn"),
      );
      row.append(buttons);
      list.append(row);
    }
    element.append(list);
    const actions = make("div", "button-row");
    const ics = make("button", "btn primary", t("detail.ics"));
    ics.type = "button";
    ics.addEventListener("click", () => {
      const items = calendarItems(edition, choices.filter((choice) => choice.checked), options);
      if (!items.length) return;
      downloadText(buildIcs(items, { name: shortName(edition) }), `${edition.id}.ics`);
    });
    actions.append(ics);
    if (edition.series_id) actions.append(link(new URL(`ics/${encodeURIComponent(edition.series_id)}.ics`, document.baseURI).href, t("detail.ics_series"), "btn"));
    const copy = make("button", "btn", t("detail.copy_link"));
    copy.type = "button";
    copy.addEventListener("click", async () => {
      const url = `${window.location.href.replace(/#.*$/, "")}#edition=${encodeURIComponent(edition.id)}`;
      try {
        await navigator.clipboard.writeText(url);
        toast(t("detail.copied"));
      } catch {
        window.prompt(t("detail.copy_link"), url);
      }
    });
    actions.append(copy);
    if (edition.homepage) actions.append(link(edition.homepage, t("detail.open_homepage"), "btn"));
    element.append(actions);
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
    if (!context.rankSources.length) {
      element.append(make("p", "note", t("detail.no_info")));
      return element;
    }
    const grid = make("ul", "rank-grid");
    let fuzzy = false;
    for (const { source, rank, match } of ranksOf(edition)) {
      const label = source.label || source.id;
      const tile = make("li", rank ? "rank-tile" : "rank-tile none");
      tile.append(make("span", "rank-src", label));
      const value = make("span", "rank-val", rank || "–");
      tile.append(value);
      let note = rank ? "" : t("detail.rank_not_in");
      if (rank && match && match !== "none" && match !== "ambiguous" && match !== "exact_acronym") {
        note = t(`detail.rank_match.${match}`);
        if (match === "fuzzy_title") {
          fuzzy = true;
          value.append(make("span", "rank-approx", "≈"));
        }
      }
      if (note) tile.title = note;
      tile.setAttribute("aria-label", `${label}: ${rank || "–"}${note ? `, ${note}` : ""}`);
      grid.append(tile);
    }
    element.append(grid);
    if (fuzzy) element.append(make("p", "note", `≈ ${t("detail.rank_match.fuzzy_title")}`));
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
    const sources = Array.isArray(edition.sources) ? edition.sources.filter((source) => sourceName(source)) : [];
    if (!proceedings.length && !sources.length) return null;
    const element = make("section", "detail-section");
    if (proceedings.length) {
      element.append(make("h3", "", t("detail.proceedings")));
      const list = make("ul", "tag-list");
      for (const entry of proceedings.slice().sort((a, b) => (b.year || 0) - (a.year || 0))) {
        const item = make("li");
        item.append(link(entry.url, String(entry.year || entry.url), "tag"));
        list.append(item);
      }
      element.append(list);
    }
    if (sources.length) {
      const title = make("h3", "", t("detail.sources"));
      if (proceedings.length) title.style.marginTop = "14px";
      element.append(title);
      const list = make("ul", "tag-list");
      for (const source of sources) {
        const item = make("li");
        item.append(link(source.url, sourceName(source), "tag"));
        list.append(item);
      }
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
