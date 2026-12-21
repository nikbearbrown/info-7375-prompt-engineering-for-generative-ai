import { useLayoutEffect, useState, useSyncExternalStore } from "react";
import styles from "./AppearancePicker.module.css";

const settings = {
  palette: {
    label: "Color palette",
    options: ["Graphite", "Midnight", "Plum", "Ember", "Porcelain", "Linen"],
  },
  font: {
    label: "Font",
    options: ["System", "Avenir Next", "Helvetica Neue", "Optima", "Georgia", "Menlo"],
  },
};

type Setting = keyof typeof settings;

function Swatches() {
  return <span aria-hidden="true" className={styles.colors}><i/><i/><i/></span>;
}

function readChoice(setting: Setting) {
  const { options } = settings[setting];
  let saved = document.documentElement.dataset[setting];
  try {
    saved = localStorage.getItem(`reminx.${setting}`) ?? saved;
  } catch {
    // Keep the current appearance if browser storage is blocked.
  }
  return options.find(name => name.toLowerCase() === saved) ?? options[0]!;
}

function subscribe(onChange: () => void) {
  window.addEventListener("storage", onChange);
  return () => window.removeEventListener("storage", onChange);
}

export function AppearancePicker({ setting }: { setting: Setting }) {
  const { label, options } = settings[setting];
  const saved = useSyncExternalStore(subscribe, () => readChoice(setting), () => options[0]!);
  const [choice, setChoice] = useState<string>();
  const current = choice ?? saved;
  const menuId = `${setting}-options`;

  useLayoutEffect(() => {
    document.documentElement.dataset[setting] = current.toLowerCase();
  }, [setting, current]);

  function select(name: string) {
    setChoice(name);
    try {
      localStorage.setItem(`reminx.${setting}`, name.toLowerCase());
    } catch {
      // The picker still works for this page.
    }
  }

  return (
    <>
      <button type="button" popoverTarget={menuId} className={styles.trigger} aria-label={label}>
        {setting === "palette" ? <Swatches/> : <b aria-hidden="true">Aa</b>}
        <span>{setting === "palette" ? "Palette" : "Font"}</span>
      </button>
      <div id={menuId} popover="auto" className={styles.menu}>
        <fieldset>
          <legend>{label}</legend>
          {options.map(name => (
            <label key={name}>
              {setting === "palette" ? (
                <><span data-palette={name.toLowerCase()}><Swatches/></span>{name}</>
              ) : (
                <span data-font={name.toLowerCase()}>{name}<small aria-hidden="true">1,976.76</small></span>
              )}
              <input type="radio" name={setting} checked={name === current}
                aria-label={name} value={name.toLowerCase()} onChange={() => select(name)}
              />
            </label>
          ))}
        </fieldset>
      </div>
    </>
  );
}
