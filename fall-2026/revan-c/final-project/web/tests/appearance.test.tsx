import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { AppearancePicker } from "@/components/AppearancePicker";

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.removeItem("reminx.palette");
  localStorage.removeItem("reminx.font");
  delete document.documentElement.dataset.font;
  delete document.documentElement.dataset.palette;
});

it("restores the palette and checked option on a fresh page", () => {
  const first = render(<AppearancePicker setting="palette" />);
  fireEvent.click(screen.getByLabelText("Linen"));
  first.unmount();
  delete document.documentElement.dataset.palette;
  render(<AppearancePicker setting="palette" />);
  expect(document.documentElement.dataset.palette).toBe("linen");
  expect(screen.getByLabelText("Linen")).toBeChecked();
  fireEvent.click(screen.getByLabelText("Graphite"));
  expect(localStorage.getItem("reminx.palette")).toBe("graphite");
});

it("falls back to Graphite for an unknown palette", () => {
  localStorage.setItem("reminx.palette", "removed");
  render(<AppearancePicker setting="palette" />);
  expect(screen.getByLabelText("Graphite")).toBeChecked();
  expect(document.documentElement.dataset.palette).toBe("graphite");
});

it("allows switching even when storage is unavailable", () => {
  const blocked = () => { throw new Error("Storage blocked"); };
  vi.spyOn(Storage.prototype, "getItem").mockImplementation(blocked);
  vi.spyOn(Storage.prototype, "setItem").mockImplementation(blocked);
  render(<AppearancePicker setting="palette" />);
  fireEvent.click(screen.getByLabelText("Plum"));
  expect(document.documentElement.dataset.palette).toBe("plum");
});

it("restores the font independently of the palette and can return to System", () => {
  const pickers = <><AppearancePicker setting="palette"/><AppearancePicker setting="font"/></>;
  const first = render(pickers);
  fireEvent.click(screen.getByLabelText("Linen"));
  fireEvent.click(screen.getByLabelText("Avenir Next"));
  first.unmount();
  delete document.documentElement.dataset.font;
  delete document.documentElement.dataset.palette;
  render(pickers);
  expect(document.documentElement.dataset.font).toBe("avenir next");
  expect(screen.getByLabelText("Avenir Next")).toBeChecked();
  fireEvent.click(screen.getByLabelText("System"));
  expect(localStorage.getItem("reminx.font")).toBe("system");
  expect(screen.getByLabelText("Linen")).toBeChecked();
  expect(document.documentElement.dataset.palette).toBe("linen");
});
