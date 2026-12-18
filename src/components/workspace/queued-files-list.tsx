"use client";
import React from "react";
import { FileText, Trash2 } from "lucide-react";
import { formatBytes } from "@/lib/utils";

interface QueuedFilesListProps {
  files: File[];
  onRemoveFile: (index: number) => void;
}

export function QueuedFilesList({ files, onRemoveFile }: QueuedFilesListProps) {
  return (
    <div className="flex-1 p-4 sm:p-8 overflow-y-auto">
      <div className="max-w-2xl mx-auto bg-white border border-zinc-200 rounded-lg p-4 sm:p-6">
        <h3 className="text-sm font-semibold text-zinc-900 mb-4">Queued Files ({files.length})</h3>
        <div className="divide-y divide-zinc-100">
          {files.map((file, idx) => (
            <div key={idx} className="py-3 flex items-center justify-between gap-2">
              <div className="flex items-center gap-3 min-w-0">
                <FileText className="w-4 h-4 text-zinc-400 shrink-0" />
                <div className="min-w-0">
                  <div className="text-xs font-medium text-zinc-800 truncate">{file.name}</div>
                  <div className="font-mono text-[10px] text-zinc-400">
                    {formatBytes(file.size)}
                  </div>
                </div>
              </div>
              <button
                type="button"
                onClick={() => onRemoveFile(idx)}
                className="p-1.5 text-zinc-400 hover:text-red-600 rounded shrink-0"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
