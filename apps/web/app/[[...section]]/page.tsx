import { notFound } from "next/navigation";
import Console, { type Dashboard } from "../../components/Console";

export const dynamic = "force-dynamic";

async function initialDashboard(): Promise<Dashboard | undefined> {
  try {
    const res = await fetch(
      (process.env.INTERNAL_API_URL || "http://api:8000") + "/api/dashboard",
      { cache: "no-store", signal: AbortSignal.timeout(3000) },
    );
    if (!res.ok) return undefined;
    return (await res.json()) as Dashboard;
  } catch {
    return undefined;
  }
}

export default async function Page({
  params,
}: {
  params: Promise<{ section?: string[] }>;
}) {
  const slug = (await params).section?.join("/") || "overview";
  if (
    !["overview", "machine", "plans", "contract", "trust", "billing", "buyer"].includes(
      slug,
    )
  )
    notFound();
  const initial = await initialDashboard();
  return <Console section={slug} initial={initial} />;
}
