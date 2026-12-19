"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { postJson } from "@/lib/api";
import type { QuestionDraft } from "@/lib/types";
import styles from "./recruiter.module.css";

const MAX_QUESTIONS = 8;
const EMPTY: QuestionDraft = { criterion: "", text: "", expectation: "" };

export function NewRoleForm() {
  const router = useRouter();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [minutes, setMinutes] = useState(15);
  const [questions, setQuestions] = useState<QuestionDraft[]>([EMPTY]);
  const [writing, setWriting] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function update(index: number, field: keyof QuestionDraft, value: string) {
    setQuestions(questions.map((question, i) => (i === index ? { ...question, [field]: value } : question)));
  }

  async function write() {
    setWriting(true);
    setError("");
    try {
      const body = { title, description, duration_minutes: minutes };
      setQuestions(await postJson<QuestionDraft[]>("/api/roles/questions", body));
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setWriting(false);
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await postJson("/api/roles", { title, duration_minutes: minutes, questions });
      router.replace("/recruiter");
      router.refresh();
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className={styles.form} onSubmit={submit}>
      <h2>Role details</h2>
      <p className={styles.note}>
        Describe the role to get a first draft of questions, edit them, then create a candidate link.
      </p>
      <div className={styles.row}>
        <label>
          Role
          <input value={title} onChange={(event) => setTitle(event.target.value)} required maxLength={120} />
        </label>
        <label>
          Length in minutes
          <input
            type="number"
            min={5}
            max={30}
            value={minutes}
            onChange={(event) => setMinutes(Number(event.target.value))}
            required
          />
        </label>
      </div>

      <label>
        Job description (optional)
        <textarea
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          maxLength={4000}
          rows={4}
          placeholder="Paste what this person will work on and the skills that matter."
        />
      </label>
      <button type="button" onClick={write} disabled={!title.trim() || writing}>
        {writing ? "Writing questions…" : "Write questions for this role"}
      </button>

      {questions.map((question, index) => (
        <fieldset key={index}>
          <legend>Question {index + 1}</legend>
          <label>
            Skill assessed
            <input
              value={question.criterion}
              onChange={(event) => update(index, "criterion", event.target.value)}
              required
              maxLength={80}
            />
          </label>
          <label>
            Question, spoken word for word
            <textarea value={question.text} onChange={(event) => update(index, "text", event.target.value)} required maxLength={500} rows={3} />
          </label>
          <label>
            What should a strong answer demonstrate? One observable point per line.
            <textarea
              value={question.expectation}
              onChange={(event) => update(index, "expectation", event.target.value)}
              required
              maxLength={600}
              rows={4}
            />
          </label>
          {questions.length > 1 && (
            <button type="button" onClick={() => setQuestions(questions.filter((_, i) => i !== index))}>
              Remove question
            </button>
          )}
        </fieldset>
      ))}

      {questions.length < MAX_QUESTIONS && (
        <button type="button" onClick={() => setQuestions([...questions, EMPTY])}>
          Add question
        </button>
      )}
      <p className={styles.error} role="alert">
        {error}
      </p>
      <button className={styles.primary} disabled={busy || writing}>
        Create interview link
      </button>
    </form>
  );
}
