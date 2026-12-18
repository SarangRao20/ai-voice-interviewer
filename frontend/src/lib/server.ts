import "server-only";
import { cookies } from "next/headers";
import { redirect, notFound } from "next/navigation";
import { API_URL } from "./config";

/** Fetches from the API on the server, forwarding the visitor's session cookie. */
export async function apiGet(path: string): Promise<Response> {
  const session = (await cookies()).get("session");
  return fetch(`${API_URL}${path}`, {
    headers: session ? { cookie: `session=${encodeURIComponent(session.value)}` } : {},
    cache: "no-store",
  });
}

/** Reads a recruiter-only resource, sending anyone without a live session to the sign-in page. */
export async function getForRecruiter<T>(path: string): Promise<T> {
  const response = await apiGet(path);
  if (response.status === 401) redirect("/login");
  if (response.status === 404) notFound();
  if (!response.ok) throw new Error(`${path} failed with ${response.status}`);
  return response.json();
}
