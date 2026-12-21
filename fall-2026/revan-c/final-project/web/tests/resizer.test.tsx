import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { AppShell } from "@/components/AppShell";

vi.mock("@/components/Dashboard", () => ({Dashboard: () => null}));
vi.mock("@/components/Chat", () => ({Chat: () => null}));

it("resizes chat by dragging its edge or using the keyboard, with reset and bounds", () => {
  const {container} = render(<AppShell/>);
  expect(screen.queryByText("Chat width")).toBeNull();
  const divider = screen.getByRole("separator", {name:"Resize chat"});
  const shell = container.firstElementChild as HTMLElement;
  Object.defineProperty(shell,"clientWidth",{value:1200});
  shell.getBoundingClientRect = () => new DOMRect(0,0,1200,800);
  divider.parentElement!.getBoundingClientRect = () => new DOMRect(804,0,396,800);
  divider.setPointerCapture = vi.fn();
  divider.hasPointerCapture = () => true;
  fireEvent.pointerDown(divider,{button:0,isPrimary:true,pointerId:1,clientX:804});
  fireEvent.pointerMove(divider,{pointerId:1,clientX:600});
  expect(divider).toHaveAttribute("aria-valuenow","50");
  fireEvent.pointerMove(divider,{pointerId:1,clientX:20});
  expect(divider).toHaveAttribute("aria-valuenow","63");
  fireEvent.doubleClick(divider);
  expect(divider).toHaveAttribute("aria-valuenow","33");
  fireEvent.keyDown(divider,{key:"ArrowLeft"});
  expect(divider).toHaveAttribute("aria-valuenow","35");
  fireEvent.keyDown(divider,{key:"ArrowRight"});
  expect(divider).toHaveAttribute("aria-valuenow","31");
});
