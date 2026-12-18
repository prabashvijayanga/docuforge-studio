"use client";
import React, { useState } from "react";
import { Scissors } from "lucide-react";
import { PDFPageItem } from "@/types/document";
import { PageThumbnailGrid } from "@/components/workspace/page-thumbnail-grid";

interface OrganizeWorkspaceProps {
  pages: PDFPageItem[];
  canUndo: boolean;
  onReorder: (activeId: string, overId: string) => void;
  onRotatePage: (id: string) => void;
  onRotateAll: () => void;
  onDeletePage: (id: string) => void;
  onUndoDelete: () => void;
  onInsertNoteAfter: (index: number) => void;
  onEditNote: (page: PDFPageItem) => void;
  onBulkRangeAction: (rangeInput: string, action: "remove" | "keep") => boolean;
}

export function OrganizeWorkspace({
  pages,
  canUndo,
  onReorder,
  onRotatePage,
  onRotateAll,
  onDeletePage,
  onUndoDelete,
  onInsertNoteAfter,
  onEditNote,
  onBulkRangeAction,
}: OrganizeWorkspaceProps) {
  const [rangeInput, setRangeInput] = useState("");

  const handleAction = (action: "remove" | "keep") => {
    if (onBulkRangeAction(rangeInput, action)) {
      setRangeInput("");
    }
  };

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      <div className="bg-white border-b border-zinc-200 px-3 sm:px-6 py-2.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2.5">
        <div className="flex items-center gap-2 text-xs text-zinc-600">
          <Scissors className="w-3.5 h-3.5 text-zinc-400 shrink-0" />
          <span className="font-medium text-zinc-800">Quick Range Selector:</span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="text"
            placeholder="e.g. 1-5, 12, 20-45"
            value={rangeInput}
            onChange={(e) => setRangeInput(e.target.value)}
            className="px-3 py-1.5 sm:py-1 text-xs font-mono bg-zinc-50 border border-zinc-300 rounded-md flex-1 sm:w-44 focus:outline-none focus:border-zinc-900"
          />
          <button
            type="button"
            onClick={() => handleAction("remove")}
            className="px-2.5 py-1.5 sm:py-1 text-xs font-medium bg-zinc-100 hover:bg-red-50 hover:text-red-600 text-zinc-700 rounded border border-zinc-200 transition-colors"
          >
            Remove
          </button>
          <button
            type="button"
            onClick={() => handleAction("keep")}
            className="px-2.5 py-1.5 sm:py-1 text-xs font-medium bg-zinc-900 hover:bg-zinc-800 text-white rounded transition-colors"
          >
            Keep Only
          </button>
        </div>
      </div>

      <PageThumbnailGrid
        pages={pages}
        canUndo={canUndo}
        onReorder={onReorder}
        onRotatePage={onRotatePage}
        onRotateAll={onRotateAll}
        onDeletePage={onDeletePage}
        onUndoDelete={onUndoDelete}
        onInsertNoteAfter={onInsertNoteAfter}
        onEditNote={onEditNote}
      />
    </div>
  );
}
