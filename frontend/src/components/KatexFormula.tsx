"use client";

import React, { useMemo } from "react";
import katex from "katex";

export default function KatexFormula({
  latex,
  displayMode = false,
  className = "",
}: {
  latex: string;
  displayMode?: boolean;
  className?: string;
}) {
  const html = useMemo(() => {
    try {
      return katex.renderToString(latex, { displayMode, throwOnError: false, strict: false });
    } catch {
      return latex;
    }
  }, [latex, displayMode]);

  return <span className={className} dangerouslySetInnerHTML={{ __html: html }} />;
}
