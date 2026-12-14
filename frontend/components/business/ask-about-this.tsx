"use client";

import Link from "next/link";
import { MessageSquareText } from "lucide-react";
import { Button } from "@/components/ui/button";

/** Deep-link into Workstream D context chat with page context prefilled. */
export function AskAboutThis({
  prompt,
  useCaseId,
  contextId,
  className,
}: {
  prompt: string;
  useCaseId?: string;
  contextId?: string;
  className?: string;
}) {
  const params = new URLSearchParams();
  params.set("q", prompt);
  if (useCaseId) params.set("use_case", useCaseId);
  if (contextId) params.set("context", contextId);
  params.set("from", "bi");

  return (
    <Button
      variant="outline"
      size="sm"
      className={className}
      render={<Link href={`/b/ask?${params.toString()}`} />}
    >
      <MessageSquareText className="size-3.5" />
      Ask about this
    </Button>
  );
}
