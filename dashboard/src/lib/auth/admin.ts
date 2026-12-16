import { notFound, redirect } from "next/navigation";
import { createClient } from "../supabase/server";
import { checkAdminMembership, type AdminCheckClient } from "./admin-check";

/** Require the allowlisted administrator; all failures deny access. */
export async function requireAdmin(): Promise<string> {
  let client: Awaited<ReturnType<typeof createClient>>;
  try {
    client = await createClient();
  } catch {
    notFound();
  }

  if (!client) notFound();
  const result = await checkAdminMembership(client as unknown as AdminCheckClient);
  if (result.status === "unauthenticated") redirect("/sign-in");
  if (result.status !== "authorized") notFound();
  return result.userId;
}
