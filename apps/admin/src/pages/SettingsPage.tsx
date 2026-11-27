import { Gauge, Search, Shield } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";

import { fetchSpeechSpeeds, updateSpeechSpeeds } from "@/api/settings";
import { fetchUsers } from "@/api/users";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { InviteUserDialog } from "@/components/users/InviteUserDialog";
import { UserTable } from "@/components/users/UserTable";
import { REFERENCE_LANGUAGES, formatReferenceLanguage } from "@/constants/languages";
import { useApi } from "@/hooks/useApi";
import { formatUserName } from "@/lib/user";
import type { SpeechSpeedRow, UserRow } from "@/types/api";

const SPEED_MIN = 0.5;
const SPEED_MAX = 1.5;
const SPEED_STEP = 0.05;

const PRIMARY_LANGUAGES = new Set<string>(REFERENCE_LANGUAGES.map((item) => item.value));

export function SettingsPage() {
  const { request } = useApi();
  const [admins, setAdmins] = useState<UserRow[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [speeds, setSpeeds] = useState<SpeechSpeedRow[]>([]);
  const [speedsLoading, setSpeedsLoading] = useState(true);
  const [speedsSaving, setSpeedsSaving] = useState(false);
  const [speedsError, setSpeedsError] = useState<string | null>(null);
  const [speedsSaved, setSpeedsSaved] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setAdmins(await fetchUsers(request, "admin"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load admins");
    } finally {
      setLoading(false);
    }
  }, [request]);

  const loadSpeeds = useCallback(async () => {
    setSpeedsLoading(true);
    setSpeedsError(null);
    try {
      const response = await fetchSpeechSpeeds(request);
      setSpeeds(response.items.filter((item) => PRIMARY_LANGUAGES.has(String(item.language))));
    } catch (err) {
      setSpeedsError(err instanceof Error ? err.message : "Failed to load speech speeds");
    } finally {
      setSpeedsLoading(false);
    }
  }, [request]);

  useEffect(() => {
    void load();
    void loadSpeeds();
  }, [load, loadSpeeds]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return admins;
    return admins.filter(
      (u) =>
        u.email.toLowerCase().includes(q) ||
        formatUserName(u.name).toLowerCase().includes(q),
    );
  }, [admins, query]);

  function setLanguageSpeed(language: string, speed: number) {
    setSpeedsSaved(false);
    setSpeeds((prev) =>
      prev.map((item) => (item.language === language ? { ...item, speed } : item)),
    );
  }

  async function handleSaveSpeeds() {
    setSpeedsSaving(true);
    setSpeedsError(null);
    setSpeedsSaved(false);
    try {
      const response = await updateSpeechSpeeds(request, speeds);
      setSpeeds(response.items.filter((item) => PRIMARY_LANGUAGES.has(String(item.language))));
      setSpeedsSaved(true);
    } catch (err) {
      setSpeedsError(err instanceof Error ? err.message : "Failed to save speech speeds");
    } finally {
      setSpeedsSaving(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="Settings"
        subtitle="Admin access, platform operators, and generation defaults"
        action={<InviteUserDialog role="admin" label="Add admin" onSuccess={load} />}
      />

      <div className="mb-6 rounded-xl border border-border bg-card p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <Gauge className="h-5 w-5 text-muted-foreground" />
          <h2 className="font-semibold">Speech generation speed</h2>
        </div>
        <p className="mb-4 text-sm text-muted-foreground">
          Speaking rate used for every audiobook generation in that language (mobile and admin).
          Values below 1.00× are slower. Already-generated files keep their original pace until
          regenerated.
        </p>

        {speedsLoading ? (
          <p className="text-sm text-muted-foreground">Loading speech speeds…</p>
        ) : (
          <div className="space-y-5">
            {speeds.map((item) => (
              <label key={item.language} className="block text-sm">
                <span className="mb-1 flex items-center justify-between text-muted-foreground">
                  <span>{formatReferenceLanguage(String(item.language))}</span>
                  <span className="font-medium text-foreground">{item.speed.toFixed(2)}×</span>
                </span>
                <input
                  type="range"
                  className="w-full accent-primary"
                  min={SPEED_MIN}
                  max={SPEED_MAX}
                  step={SPEED_STEP}
                  value={item.speed}
                  onChange={(e) => setLanguageSpeed(item.language, Number(e.target.value))}
                />
              </label>
            ))}
            <div className="flex flex-wrap items-center gap-3">
              <Button type="button" disabled={speedsSaving || speeds.length === 0} onClick={() => void handleSaveSpeeds()}>
                {speedsSaving ? "Saving…" : "Save speech speeds"}
              </Button>
              {speedsSaved ? (
                <p className="text-sm text-muted-foreground">Saved. New generations will use these rates.</p>
              ) : null}
            </div>
          </div>
        )}

        {speedsError ? (
          <p className="mt-4 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
            {speedsError}
          </p>
        ) : null}
      </div>

      <div className="rounded-xl border border-border bg-card p-6 shadow-sm">
        <div className="mb-4 flex items-center gap-2">
          <Shield className="h-5 w-5 text-muted-foreground" />
          <h2 className="font-semibold">Admin users</h2>
        </div>
        <p className="mb-4 text-sm text-muted-foreground">
          Only admins can access this console. New admins receive Clerk credentials with the
          admin role in public metadata.
        </p>

        <div className="relative mb-4 max-w-xl">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            className="h-10 bg-card pl-10"
            placeholder="Search admins by name or email…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>

        {error ? (
          <p className="mb-4 rounded-lg border border-destructive/30 bg-destructive/10 px-4 py-3 text-sm text-destructive">
            {error}
          </p>
        ) : null}

        <UserTable
          users={filtered}
          loading={loading}
          emptyMessage="No admin users yet."
          onRefresh={load}
        />
      </div>
    </div>
  );
}
