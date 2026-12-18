import type { Metadata } from "next";
import { LoginForm } from "@/components/auth/LoginForm";

export const metadata: Metadata = { title: "Recruiter sign in" };

export default function LoginPage() {
  return <LoginForm />;
}
