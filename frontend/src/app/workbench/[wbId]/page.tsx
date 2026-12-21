import React from "react";
import { notFound } from "next/navigation";
import { ALL_WORKBOOK_IDS, type WorkbookId } from "@/types/suite";
import ExcelWorkbenchShell from "@/components/ExcelWorkbenchShell";

export function generateStaticParams() {
  return ALL_WORKBOOK_IDS.map((wbId) => ({ wbId }));
}

export default async function WorkbenchPage({
  params,
}: {
  params: Promise<{ wbId: string }>;
}) {
  const { wbId } = await params;
  const upper = wbId.toUpperCase() as WorkbookId;
  if (!ALL_WORKBOOK_IDS.includes(upper)) {
    notFound();
  }
  return <ExcelWorkbenchShell wbId={upper} />;
}
