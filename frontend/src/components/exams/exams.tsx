"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { useAuth } from "@/components/auth/auth-provider";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { examsContent as t } from "@/content/exams";
import {
  ApiError,
  fetchExamHistory,
  fetchExamModules,
  startExam,
  submitExam,
} from "@/lib/api";
import type { ExamHistoryItem } from "@/lib/api";
import type { ExamModule, ExamQuestion, ExamResult } from "@/lib/exam-types";
import { cn } from "@/lib/utils";

type Answers = Record<number, number[]>;

export function Exams() {
  const { status: authStatus } = useAuth();
  const [modules, setModules] = useState<ExamModule[]>([]);
  const [questions, setQuestions] = useState<ExamQuestion[]>([]);
  const [answers, setAnswers] = useState<Answers>({});
  const [attemptId, setAttemptId] = useState<number | null>(null);
  const [result, setResult] = useState<ExamResult | null>(null);
  const [loadStatus, setLoadStatus] = useState<"idle" | "loading" | "error" | "ready">("loading");
  const [error, setError] = useState<string | null>(null);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [active, setActive] = useState<number | "final" | null>(null);
  const [remoteHistory, setRemoteHistory] = useState<ExamHistoryItem[]>([]);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    fetchExamModules()
      .then((data) => {
        setModules(data);
        setLoadStatus("idle");
      })
      .catch(() => setLoadStatus("error"));
  }, []);

  useEffect(() => {
    if (authStatus !== "authenticated") {
      return;
    }
    fetchExamHistory()
      .then((data) => {
        setRemoteHistory(data);
        setHistoryError(null);
      })
      .catch(() => setHistoryError("Не удалось загрузить историю экзаменов."));
  }, [authStatus]);

  async function start(moduleId: number | "final") {
    setActive(moduleId);
    setLoadStatus("loading");
    setError(null);
    setResult(null);
    setAnswers({});
    setAttemptId(null);
    try {
      const data = await startExam(moduleId === "final" ? null : moduleId);
      setQuestions(data.questions);
      setAttemptId(data.attempt_id);
      setLoadStatus(data.questions.length ? "ready" : "error");
    } catch (err) {
      setError(err instanceof ApiError && err.status === 401 ? t.loginRequired : t.error);
      setLoadStatus("error");
    }
  }

  function toggle(questionId: number, optionId: number) {
    setAnswers((current) => {
      const selected = current[questionId] ?? [];
      return {
        ...current,
        [questionId]: selected.includes(optionId)
          ? selected.filter((id) => id !== optionId)
          : [...selected, optionId],
      };
    });
  }

  async function check() {
    if (!attemptId || submitting) return;
    if (questions.some((question) => !(answers[question.id]?.length))) {
      setError(t.answerAll);
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      const payload = questions.map((question) => ({
        question_id: question.id,
        option_ids: answers[question.id] ?? [],
      }));
      const data = await submitExam(attemptId, payload);
      setResult(data);
      fetchExamHistory()
        .then((history) => {
          setRemoteHistory(history);
          setHistoryError(null);
        })
        .catch(() => setHistoryError("Не удалось загрузить историю экзаменов."));
    } catch (err) {
      setError(err instanceof ApiError && err.status === 401 ? t.loginRequired : t.error);
    } finally {
      setSubmitting(false);
    }
  }

  if (authStatus === "loading") {
    return <p className="text-sm text-muted-foreground">{t.loginChecking}</p>;
  }

  if (authStatus !== "authenticated") {
    return (
      <section className="rounded-xl border bg-card p-5">
        <p className="text-sm text-muted-foreground">{t.loginRequired}</p>
        <Link href="/login?next=%2Fexams" className={cn(buttonVariants({ size: "lg" }), "mt-4 px-4")}>
          {t.login}
        </Link>
      </section>
    );
  }

  return (
    <div>
      <section className="rounded-xl border bg-card p-5">
        <h2 className="text-lg font-semibold">{t.modules}</h2>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          {modules.map((module) => (
            <button
              key={module.id}
              type="button"
              onClick={() => void start(module.id)}
              className="rounded-lg border border-input bg-background p-4 text-left transition-colors hover:bg-muted"
            >
              <span className="text-sm font-medium">{module.position}. {module.title}</span>
              <span className="mt-1 block text-xs text-muted-foreground">{module.questions} вопросов</span>
            </button>
          ))}
        </div>
        <div className="mt-4 rounded-lg border border-brand/40 bg-surface p-4">
          <p className="font-medium">{t.final}</p>
          <p className="mt-1 text-sm text-muted-foreground">{t.finalHint}</p>
          <Button className="mt-3" onClick={() => void start("final")}>{t.start}</Button>
        </div>
      </section>

      {loadStatus === "loading" ? <p className="mt-6 text-sm text-muted-foreground">{t.loading}</p> : null}
      {loadStatus === "error" && !error ? (
        <p className="mt-6 text-sm text-destructive">{t.error}</p>
      ) : null}
      {error ? <p role="alert" className="mt-4 text-sm text-destructive">{error}</p> : null}

      {loadStatus === "ready" && !result ? (
        <section className="mt-6 space-y-4">
          <p className="text-sm text-muted-foreground">{t.choose}</p>
          {questions.map((question, index) => (
            <fieldset key={question.id} disabled={submitting} className="rounded-xl border bg-card p-4">
              <legend className="px-1 text-sm font-medium">{index + 1}. {question.text}</legend>
              <div className="mt-3 space-y-2">
                {question.options.map((option) => (
                  <label key={option.id} className="flex cursor-pointer items-start gap-2 text-sm">
                    <input
                      type="checkbox"
                      className="mt-1"
                      checked={(answers[question.id] ?? []).includes(option.id)}
                      onChange={() => toggle(question.id, option.id)}
                    />
                    <span>{option.text}</span>
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
          <Button disabled={submitting} onClick={() => void check()}>
            {submitting ? "Проверяем…" : t.submit}
          </Button>
        </section>
      ) : null}

      {result ? (
        <section className="mt-6 rounded-xl border bg-card p-5">
          <p className="text-lg font-semibold">{t.result(result.correct, result.total, result.percent)}</p>
          <div className="mt-4 space-y-2">
            {result.details.map((detail, index) => (
              <div key={detail.question_id} className="rounded-lg border p-3 text-sm">
                <Badge variant={detail.correct ? "secondary" : "destructive"}>
                  {detail.correct ? "Верно" : "Ошибка"} · вопрос {index + 1}
                </Badge>
                {detail.option_feedback && Object.keys(detail.option_feedback).length > 0 ? (
                  questions.find((q) => q.id === detail.question_id)?.options.map((option) => {
                    const correct = detail.correct_option_ids.includes(option.id);
                    const selected = detail.selected_option_ids ?? answers[detail.question_id];
                    const chosen = selected?.includes(option.id);
                    if (!correct && !chosen) return null;
                    return (
                      <div key={option.id} className="mt-2">
                        <p className="font-medium">
                          {correct ? (chosen ? "Верно" : "Пропущено") : "Ошибка"} · {option.text}
                        </p>
                        <p className="text-muted-foreground">{detail.option_feedback?.[option.id]}</p>
                      </div>
                    );
                  })
                ) : (
                  <p className="mt-2 whitespace-pre-line text-muted-foreground">{detail.explanation}</p>
                )}
              </div>
            ))}
          </div>
          {active ? (
            <Button className="mt-4" variant="outline" onClick={() => void start(active)}>
              {t.again}
            </Button>
          ) : null}
        </section>
      ) : null}

      {historyError ? <p className="mt-4 text-sm text-destructive">{historyError}</p> : null}
      {remoteHistory.length ? (
        <section className="mt-6 rounded-xl border bg-card p-5">
          <h2 className="text-sm font-semibold">{t.history}</h2>
          <ul className="mt-2 space-y-1 text-sm text-muted-foreground">
            {remoteHistory.map((item) => (
              <li key={item.id}>
                {item.module_title ?? t.final}: {item.correct}/{item.total} · {item.percent} %
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}
