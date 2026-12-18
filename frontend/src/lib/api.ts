/** Calls the API through the same origin, so the session cookie stays first-party. */
export async function postJson<T = void>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  }).catch(() => null);

  if (response?.ok) return response.status === 204 ? (undefined as T) : response.json();
  const detail: unknown = (await response?.json().catch(() => null))?.detail;
  if (typeof detail === "string") throw new Error(detail);
  throw new Error(
    response?.status === 422
      ? "Check the email address and use at least 8 characters for the password."
      : "The server could not be reached. Try again in a moment.",
  );
}
