import { describe, expect, it } from "vitest";
import { calendarItems } from "../../web/src/calendar_items.js";
import { googleLink, outlookLink, subscribeLinks } from "../../web/src/calendar_links.js";
import { edition } from "./helpers.js";

const labels = { submission: "Submission", conference: "Conference", deadline: "Deadline" };
const options = { labels, siteUrl: "https://dohaison.github.io/cfp/", countryName: (code) => ({ VN: "Vietnam" })[code] || code };
const vietnamese = edition({ name: "Hội nghị Khoa học & Công nghệ, lần 1", city: "Đà Nẵng" });

describe("calendar items", () => {
  it("makes a 30 minute deadline event and an all day event span", () => {
    const [deadline, days] = calendarItems(vietnamese, [{ type: "submission", track: "main", at: "2027-02-01T23:59:00-12:00" }, { type: "conference" }], options);
    expect(deadline.start).toBe("2027-02-02T11:29:00.000Z");
    expect(deadline.end).toBe("2027-02-02T11:59:00.000Z");
    expect(deadline.uid).toBe("test-2027-main-submission@cfp-tracker");
    expect(deadline.details).toContain("Deadline: ");
    expect(deadline.details).toContain("AoE");
    expect(deadline.details).toContain("https://dohaison.github.io/cfp/#edition=test-2027");
    expect(days).toMatchObject({ allDay: true, start: "2027-06-01", end: "2027-06-04", location: "Đà Nẵng, Vietnam" });
  });
});

describe("Google link", () => {
  it("uses compact UTC times and keeps Vietnamese text", () => {
    const [item] = calendarItems(vietnamese, [{ type: "submission", track: "main", at: "2027-02-01T23:59:00-12:00" }], options);
    const url = new URL(googleLink(item));
    expect(url.origin + url.pathname).toBe("https://calendar.google.com/calendar/render");
    expect(url.searchParams.get("action")).toBe("TEMPLATE");
    expect(url.searchParams.get("dates")).toBe("20270202T112900Z/20270202T115900Z");
    expect(url.searchParams.get("text")).toBe("TEST 2027 · Submission");
    expect(url.searchParams.get("details")).toContain("Hội nghị Khoa học & Công nghệ, lần 1");
    expect(url.searchParams.get("location")).toBe("Đà Nẵng, Vietnam");
  });

  it("gives all day events an end day that is not included", () => {
    const [item] = calendarItems(vietnamese, [{ type: "conference" }], options);
    expect(new URL(googleLink(item)).searchParams.get("dates")).toBe("20270601/20270604");
  });
});

describe("Outlook link", () => {
  it("fills the outlook.com compose page", () => {
    const [item] = calendarItems(vietnamese, [{ type: "submission", track: "main", at: "2027-02-01T23:59:00-12:00" }], options);
    const url = new URL(outlookLink(item));
    expect(url.host).toBe("outlook.live.com");
    expect(url.pathname).toBe("/calendar/0/action/compose");
    expect(url.searchParams.get("rru")).toBe("addevent");
    expect(url.searchParams.get("startdt")).toBe("2027-02-02T11:29:00Z");
    expect(url.searchParams.get("enddt")).toBe("2027-02-02T11:59:00Z");
    expect(url.searchParams.get("subject")).toBe("TEST 2027 · Submission");
    expect(url.searchParams.get("location")).toBe("Đà Nẵng, Vietnam");
    expect(url.searchParams.has("allday")).toBe(false);
  });

  it("marks all day events", () => {
    const [item] = calendarItems(vietnamese, [{ type: "conference" }], options);
    const url = new URL(outlookLink(item));
    expect(url.searchParams.get("allday")).toBe("true");
    expect(url.searchParams.get("startdt")).toBe("2027-06-01");
    expect(url.searchParams.get("enddt")).toBe("2027-06-04");
  });
});

describe("subscribe links", () => {
  const ics = "https://dohaison.github.io/cfp/ics/test.ics";
  const links = subscribeLinks(ics, "TEST 2027");

  it("gives Apple Calendar a webcal address", () => {
    expect(links.apple).toBe("webcal://dohaison.github.io/cfp/ics/test.ics");
  });

  it("gives Google the webcal address in cid", () => {
    const url = new URL(links.google);
    expect(url.origin + url.pathname).toBe("https://calendar.google.com/calendar/r");
    expect(url.searchParams.get("cid")).toBe("webcal://dohaison.github.io/cfp/ics/test.ics");
  });

  it("gives Outlook the https address and a name", () => {
    const url = new URL(links.outlook);
    expect(url.origin + url.pathname).toBe("https://outlook.live.com/calendar/0/addfromweb");
    expect(url.searchParams.get("url")).toBe(ics);
    expect(url.searchParams.get("name")).toBe("TEST 2027");
  });

  it("has no work or school Outlook template", async () => {
    const config = (await import("../../web/src/calendar_links.json")).default;
    expect(config.outlook_work).toBeUndefined();
  });
});
