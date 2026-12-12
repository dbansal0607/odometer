import { notFound } from "next/navigation";
import Console from "../../components/Console";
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
  return <Console section={slug} />;
}
