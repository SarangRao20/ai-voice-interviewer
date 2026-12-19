import type { Metadata } from "next";
import { Suspense } from "react";
import { redirect } from "next/navigation";
import { LoginForm } from "@/components/auth/LoginForm";
import styles from "@/components/auth/login.module.css";
import { apiGet } from "@/lib/server";

export const metadata: Metadata = { title: "Recruiter sign in" };

export default function LoginPage() {
  return (
    <Suspense fallback={<main className={styles.page} />}>
      <AuthedOrForm />
    </Suspense>
  );
}

async function AuthedOrForm() {
  const response = await apiGet("/api/auth/me");
  if (response.ok) redirect("/recruiter");
  return <LoginForm />;
}
