// Conner Ward via Claude Code 2026
import { useState } from "react";
import { CONTROL_SOUNDS_ENABLED, controlSoundsOn, setControlSounds } from "./controlSound";

/** The one switch for the control sounds; className puts it in the look of the bar it sits in. */
export function ControlSoundSwitch({ className, label }: { className: string; label?: string }) {
  const [on, setOn] = useState(controlSoundsOn);
  if (!CONTROL_SOUNDS_ENABLED) return null;
  return (
    <button className={`${className} ${on ? "on" : ""}`} role="switch" aria-checked={on} aria-label="Control sounds"
      title={`Control sounds: ${on ? "on" : "off"}`}
      onClick={() => { setControlSounds(!on); setOn(!on); }}>
      <svg className="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
        strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5Z" />
        {on ? <path d="M15.5 9a4.2 4.2 0 0 1 0 6M18 6.5a7.8 7.8 0 0 1 0 11" /> : <path d="m16 9.5 5 5m0-5-5 5" />}
      </svg>
      {label}
    </button>
  );
}
