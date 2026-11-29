/**
 * Voice lines (pre-rendered mp3, e.g. 天枢 system voice under /assets/voice/tianshu/).
 * One line at a time: a new line or leaving the node stops the previous one. Music is ducked while speaking.
 * Respects the global sound mute and its own toggle (localStorage 'tianshu_voice_enabled', default on).
 */
import { setBgmDuck } from './bgm';
import { isSoundMuted } from './sound';

const KEY = 'tianshu_voice_enabled';

let enabled = (() => {
  try {
    return localStorage.getItem(KEY) !== '0';
  } catch {
    return true;
  }
})();

let current: HTMLAudioElement | null = null;

export function isVoiceEnabled(): boolean {
  return enabled;
}

export function toggleVoice(): boolean {
  enabled = !enabled;
  try {
    localStorage.setItem(KEY, enabled ? '1' : '0');
  } catch {
    /* storage unavailable */
  }
  if (!enabled) stopVoice();
  return enabled;
}

export function stopVoice(): void {
  if (!current) return;
  current.pause();
  current.onended = null;
  current = null;
  setBgmDuck(false);
}

export function playVoice(url: string | undefined, delayMs = 0): void {
  stopVoice();
  if (!url || !enabled || isSoundMuted() || typeof Audio === 'undefined') return;
  const a = new Audio(url);
  a.volume = 0.95;
  current = a;
  a.onended = () => {
    if (current === a) {
      current = null;
      setBgmDuck(false);
    }
  };
  const start = () => {
    if (current !== a) return;
    setBgmDuck(true);
    // autoplay can be refused before the first tap; the line is simply skipped then
    a.play().catch(() => {
      if (current === a) stopVoice();
    });
  };
  if (delayMs > 0) setTimeout(start, delayMs);
  else start();
}

/** warm the HTTP cache for an upcoming line */
const prefetched = new Set<string>();
export function prefetchVoice(url: string | undefined): void {
  if (!url || !enabled || prefetched.has(url) || typeof fetch === 'undefined') return;
  prefetched.add(url);
  fetch(url).catch(() => prefetched.delete(url));
}
