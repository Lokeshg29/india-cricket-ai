import Link from "next/link";
import SectionHeading from "@/components/SectionHeading";
import DataBadge from "@/components/cricket/DataBadge";
import { allFormats, dataQuality, drift, metricOrPending, modelRegistry, pct, systemHealth, training } from "@/lib/cricket";
import Nav from "@/components/Nav";
import Footer from "@/components/Footer";
import { PRODUCT_NAME } from "@/lib/site";
import { getFixtureFeed } from "@/lib/server-fixtures";
import { getAdminDataQuality, getAdminFixtureRows, statusGeneratedAt } from "@/lib/admin-status";
import { formatIstDateTime } from "@/lib/datetime";

export const dynamic = "force-dynamic";

const Card = ({ title, children }: { title: string; children: React.ReactNode }) => (
  <div className="glass-card rounded-lg p-4">
    <div className="font-mono mb-3 text-[11px] uppercase tracking-[0.14em] text-foreground/45">{title}</div>
    {children}
  </div>
);

export default async function AdminPage() {
  const formats = allFormats();
  const fixtureFeed = await getFixtureFeed();
  const fixtureRows = getAdminFixtureRows(fixtureFeed);
  const currentDataQuality = getAdminDataQuality(dataQuality, fixtureFeed);
  const generatedAt = statusGeneratedAt();
  return (
    <main className="relative">
      <Nav />
      <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div className="mb-10 flex flex-wrap items-center justify-between gap-3 border-b border-card-border pb-6">
        <div>
          <div className="font-mono text-xs uppercase tracking-[0.14em] text-accent">Internal · read-only</div>
          <h1 className="mt-2 text-2xl font-semibold text-foreground">{PRODUCT_NAME} admin</h1>
          <p className="mt-2 max-w-xl text-sm text-foreground/55">
            Read-only status view. No write endpoints are exposed. Cricsheet history and walk-forward metrics are labelled separately from unavailable feeds.
          </p>
        </div>
        <Link href="/" className="font-mono text-xs text-accent hover:underline">&larr; back to the public site</Link>
      </div>

      <section className="py-8">
        <SectionHeading eyebrow="1 · System" title="Health & Data Quality" />
        <div className="grid gap-4 md:grid-cols-2">
          <Card title="System health">
            <ul className="font-mono space-y-1 text-sm text-foreground/75">
              {Object.entries(systemHealth).filter(([k]) => k !== "generated_at" && k !== "data_label").map(([k, v]) => (
                <li key={k} className="flex justify-between"><span>{k}</span><span>{v}</span></li>
              ))}
              <li className="flex justify-between"><span>generated_at</span><span>{generatedAt}</span></li>
            </ul>
          </Card>
          <Card title="Data quality">
            <ul className="font-mono space-y-1 text-sm text-foreground/75">
              {currentDataQuality.checks.map((c) => (
                <li key={c.name} className="flex justify-between">
                  <span>{c.name}</span>
                  <span className={c.status === "pass" ? "text-accent" : "text-saffron"}>{c.status}</span>
                </li>
              ))}
            </ul>
            <div className="mt-3"><DataBadge label={currentDataQuality.data_label} /></div>
          </Card>
        </div>
      </section>

      <section className="py-8">
        <SectionHeading eyebrow="2 · Fixtures" title="Upcoming Fixture Verification" />
        <Card title={`Verified fixture records · ${fixtureRows.length}`}>
          <p className="mb-4 text-xs text-foreground/55">
            Source: {fixtureFeed.source ?? "Unavailable"}. Only future fixtures that pass verification and freshness checks appear here.
          </p>
          {fixtureRows.length === 0 ? (
            <p role="status" className="text-sm text-foreground/65">
              {fixtureFeed.reason ?? "No eligible verified upcoming fixtures are available."}
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[760px] border-collapse text-left text-sm">
                <thead className="border-b border-card-border font-mono text-[10px] uppercase tracking-[0.12em] text-foreground/45">
                  <tr>
                    <th className="px-3 py-2">Fixture</th>
                    <th className="px-3 py-2">Format</th>
                    <th className="px-3 py-2">Start · IST</th>
                    <th className="px-3 py-2">Venue</th>
                    <th className="px-3 py-2">Status</th>
                    <th className="px-3 py-2">Verified at · IST</th>
                    <th className="px-3 py-2">Source</th>
                  </tr>
                </thead>
                <tbody>
                  {fixtureRows.map((fixture) => (
                    <tr key={fixture.match_id} className="border-b border-card-border/60 text-foreground/75">
                      <td className="px-3 py-3 font-medium">India vs {fixture.opponent}</td>
                      <td className="px-3 py-3 font-mono">{fixture.format}</td>
                      <td className="px-3 py-3">{formatIstDateTime(fixture.start_time ?? fixture.date)}</td>
                      <td className="px-3 py-3">{fixture.venue}</td>
                      <td className="px-3 py-3">
                        {fixture.status ?? "scheduled"} · {fixture.verification_status ?? "verified"}
                      </td>
                      <td className="px-3 py-3">{formatIstDateTime(fixture.verified_at)}</td>
                      <td className="px-3 py-3">
                        {fixture.source_url ? (
                          <a href={fixture.source_url} target="_blank" rel="noreferrer" className="text-accent underline-offset-2 hover:underline">
                            Official source
                          </a>
                        ) : "Unavailable"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </section>

      <section className="py-8">
        <SectionHeading eyebrow="3 · Models" title="Model & Prediction Status by Format" />
        <div className="grid gap-4 md:grid-cols-3">
          {formats.map((f) => {
            const reg = modelRegistry.find((m) => m.format === f.format.toUpperCase());
            const latest = f.ledger[f.ledger.length - 1];
            return (
              <Card key={f.slug} title={`Monitoring: ${f.format}`}>
                <dl className="font-mono space-y-1 text-sm text-foreground/75">
                  <div className="flex justify-between"><dt>model version</dt><dd>{f.model_version}</dd></div>
                  <div className="flex justify-between"><dt>stage</dt><dd>{reg?.stage}</dd></div>
                  <div className="flex justify-between"><dt>backend</dt><dd className="text-right text-xs">{reg?.backend}</dd></div>
                  <div className="flex justify-between"><dt>accuracy</dt><dd>{metricOrPending(f.validation?.accuracy, (n) => pct(n))}</dd></div>
                  <div className="flex justify-between"><dt>predictions</dt><dd>{f.summary.predictions_generated}</dd></div>
                  <div className="flex justify-between"><dt>latest prediction</dt><dd>{latest?.prediction_timestamp ? formatIstDateTime(latest.prediction_timestamp) : "Unavailable (date-only source)"}</dd></div>
                </dl>
                <div className="mt-3"><DataBadge label={f.data_label} /></div>
              </Card>
            );
          })}
        </div>
      </section>

      <section className="py-8">
        <SectionHeading eyebrow="4 · Training & Drift" title="Training Status and Data Drift" />
        <div className="grid gap-4 md:grid-cols-2">
          <Card title="Training">
            <div className="font-mono text-sm text-foreground/75">
              status: {training.status}<br />last trained: {training.last_trained?.slice(0, 19) ?? "Unavailable"}
            </div>
          </Card>
          <Card title="Data drift">
            <div className="font-mono text-sm text-foreground/75">{drift.status}</div>
            <p className="mt-2 text-xs text-foreground/45">
              Drift reporting (inherited from the base project) needs a live data feed; it is not active on demo data.
            </p>
          </Card>
        </div>
      </section>
      </div>
      <Footer />
    </main>
  );
}
