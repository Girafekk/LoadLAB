import type { Metadata } from "next";
import Link from "next/link";

import { CourseProgress } from "@/components/learn/course-progress";
import { course } from "@/content/curriculum";
import { learnContent } from "@/content/learn";

export const metadata: Metadata = {
  title: learnContent.program,
  description: learnContent.description,
};

export default function LearnPage() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6 sm:py-16">
      <p className="mb-2 text-sm font-semibold tracking-wide text-brand uppercase">
        {learnContent.program}
      </p>
      <h1 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
        {course.title}
      </h1>
      <p className="mt-4 max-w-2xl text-base leading-relaxed text-muted-foreground">
        {learnContent.planIntro}
      </p>

      <p className="mt-6 rounded-lg border bg-surface px-4 py-3 text-sm leading-relaxed text-muted-foreground">
        {learnContent.publicationNote}
      </p>

      <CourseProgress />

      <p className="mt-10 text-sm">
        <Link href="/" className="font-medium text-brand underline-offset-4 hover:underline">
          {learnContent.home}
        </Link>
      </p>
    </div>
  );
}
