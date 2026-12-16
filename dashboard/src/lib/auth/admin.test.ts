import assert from "node:assert/strict";
import { test } from "node:test";
import { checkAdminMembership } from "./admin-check.ts";

const ownerId = "b590fddd-e4b3-4f50-84ed-90485851cf09";

function clientFor({
  userId,
  authError = null,
  membershipId,
  membershipError = null,
}: {
  userId: string | null;
  authError?: unknown;
  membershipId?: string;
  membershipError?: unknown;
}) {
  return {
    auth: {
      getUser: async () => ({
        data: { user: userId ? { id: userId } : null },
        error: authError,
      }),
    },
    from: (table: string) => {
      assert.equal(table, "cricket_fixture_admins");
      return {
        select: (columns: string) => {
          assert.equal(columns, "user_id");
          return {
            eq: (column: string, value: string) => {
              assert.equal(column, "user_id");
              assert.equal(value, userId);
              return {
                maybeSingle: async () => ({
                  data: membershipId ? { user_id: membershipId } : null,
                  error: membershipError,
                }),
              };
            },
          };
        },
      };
    },
  } as Parameters<typeof checkAdminMembership>[0];
}

test("authorizes the configured owner UUID when its allowlist row is readable", async () => {
  assert.deepEqual(
    await checkAdminMembership(clientFor({ userId: ownerId, membershipId: ownerId })),
    { status: "authorized", userId: ownerId },
  );
});

test("denies an ordinary authenticated user without an allowlist row", async () => {
  assert.deepEqual(
    await checkAdminMembership(clientFor({ userId: "ordinary-user-id" })),
    { status: "denied" },
  );
});

test("denies signed-out visitors and authentication failures", async () => {
  assert.deepEqual(await checkAdminMembership(clientFor({ userId: null })), { status: "unauthenticated" });
  assert.deepEqual(
    await checkAdminMembership(clientFor({ userId: ownerId, authError: new Error("auth failed") })),
    { status: "unauthenticated" },
  );
});

test("fails closed when Supabase or the membership query is unavailable", async () => {
  assert.deepEqual(await checkAdminMembership(null), { status: "unavailable" });
  assert.deepEqual(
    await checkAdminMembership(clientFor({ userId: ownerId, membershipError: new Error("database failed") })),
    { status: "unavailable" },
  );
});
