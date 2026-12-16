import type { Metadata } from "next";
import { requireAdmin } from "@/lib/auth/admin";

export const metadata: Metadata = {
  title: "INDIA CRICKET ANALYTICS — Admin",
  description:
    "Read-only internal view: system health, data quality, model status, training, drift and prediction status per cricket format.",
};

export default async function AdminLayout({ children }: { children: React.ReactNode }) {
  await requireAdmin();
  return <>{children}</>;
}
