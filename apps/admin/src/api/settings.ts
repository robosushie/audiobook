import type { ReferenceLanguage, SpeechSpeedList } from "@/types/api";

export function fetchSpeechSpeeds(
  request: <T>(path: string, init?: RequestInit) => Promise<T>,
) {
  return request<SpeechSpeedList>("/api/settings/speech-speeds");
}

export function updateSpeechSpeeds(
  request: <T>(path: string, init?: RequestInit) => Promise<T>,
  items: { language: ReferenceLanguage | string; speed: number }[],
) {
  return request<SpeechSpeedList>("/api/settings/speech-speeds", {
    method: "PUT",
    body: JSON.stringify({ items }),
  });
}
