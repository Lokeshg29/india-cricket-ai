export type AdminCheckClient = {
  auth: {
    getUser: () => Promise<{
      data: { user: { id: string } | null };
      error: unknown;
    }>;
  };
  from: (table: string) => {
    select: (columns: string) => {
      eq: (column: string, value: string) => {
        maybeSingle: () => Promise<{
          data: { user_id?: unknown } | null;
          error: unknown;
        }>;
      };
    };
  };
};

export type AdminMembershipResult =
  | { status: "authorized"; userId: string }
  | { status: "unauthenticated" }
  | { status: "denied" }
  | { status: "unavailable" };

/** Check identity and membership through the cookie-backed server client. */
export async function checkAdminMembership(
  client: AdminCheckClient | null,
): Promise<AdminMembershipResult> {
  if (!client) return { status: "unavailable" };

  try {
    const { data: authData, error: authError } = await client.auth.getUser();
    const user = authData?.user;
    if (authError || !user || typeof user.id !== "string" || !user.id) {
      return { status: "unauthenticated" };
    }

    const { data: membership, error: membershipError } = await client
      .from("cricket_fixture_admins")
      .select("user_id")
      .eq("user_id", user.id)
      .maybeSingle();

    if (membershipError) return { status: "unavailable" };
    if (membership?.user_id !== user.id) return { status: "denied" };
    return { status: "authorized", userId: user.id };
  } catch {
    return { status: "unavailable" };
  }
}
