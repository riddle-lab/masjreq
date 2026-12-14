"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/page-header";
import {
  ACCENT_OPTIONS,
  DENSITY_OPTIONS,
  PrefsProvider,
  RADIUS_OPTIONS,
  TEAM_LENS_OPTIONS,
  usePrefs,
  type Accent,
  type Density,
  type Radius,
  type TeamLens,
} from "@/lib/prefs";

function SettingsForm() {
  const { prefs, setPrefs, resetPrefs } = usePrefs();

  return (
    <div className="space-y-5">
      <PageHeader
        title="Settings"
        description="Business persona preferences for the Mashreq demo console. Stored locally in this browser."
      />

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Display</CardTitle>
            <CardDescription>Density, accent and corner radius for BI pages.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-1.5">
              <Label>Density</Label>
              <Select
                value={prefs.density}
                onValueChange={(v) => setPrefs({ density: (v as Density) ?? prefs.density })}
              >
                <SelectTrigger className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {DENSITY_OPTIONS.map((o) => (
                    <SelectItem key={o.value} value={o.value}>
                      {o.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Accent</Label>
              <Select
                value={prefs.accent}
                onValueChange={(v) => setPrefs({ accent: (v as Accent) ?? prefs.accent })}
              >
                <SelectTrigger className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {ACCENT_OPTIONS.map((o) => (
                    <SelectItem key={o.value} value={o.value}>
                      {o.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Radius</Label>
              <Select
                value={prefs.radius}
                onValueChange={(v) => setPrefs({ radius: (v as Radius) ?? prefs.radius })}
              >
                <SelectTrigger className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {RADIUS_OPTIONS.map((o) => (
                    <SelectItem key={o.value} value={o.value}>
                      {o.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Persona lens</CardTitle>
            <CardDescription>
              Optional team lens for demo narration (does not change RBAC).
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-1.5">
              <Label>Team lens</Label>
              <Select
                value={prefs.team}
                onValueChange={(v) => setPrefs({ team: (v as TeamLens) ?? prefs.team })}
              >
                <SelectTrigger className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {TEAM_LENS_OPTIONS.map((o) => (
                    <SelectItem key={o.value} value={o.value}>
                      {o.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex items-center justify-between gap-3 rounded-lg border border-border/70 px-3 py-2">
              <div>
                <div className="text-sm font-medium">Reduced motion</div>
                <div className="text-[11px] text-muted-foreground">Tone down chart animations.</div>
              </div>
              <Switch
                checked={prefs.reducedMotion}
                onCheckedChange={(checked) => setPrefs({ reducedMotion: Boolean(checked) })}
              />
            </div>
            <div className="flex items-center justify-between gap-3 rounded-lg border border-border/70 px-3 py-2">
              <div>
                <div className="text-sm font-medium">Compact navigation</div>
                <div className="text-[11px] text-muted-foreground">
                  Preference only — shared nav shell owned by foundation/integrator.
                </div>
              </div>
              <Switch
                checked={prefs.compactNav}
                onCheckedChange={(checked) => setPrefs({ compactNav: Boolean(checked) })}
              />
            </div>
            <Button variant="outline" size="sm" onClick={resetPrefs}>
              Reset preferences
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default function BusinessSettingsPage() {
  return (
    <PrefsProvider>
      <SettingsForm />
    </PrefsProvider>
  );
}
