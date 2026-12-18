"use client";
import React from "react";
import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";

export type ToastType = "success" | "error" | "warning";

export interface ToastMessage {
  id: string;
  type: ToastType;
  title: string;
  description?: string;
}

interface ToastBannerProps {
  toast: ToastMessage | null;
  onDismiss: () => void;
}

export function ToastBanner({ toast, onDismiss }: ToastBannerProps) {
  if (!toast) return null;

  const styles: Record<ToastType, { wrapper: string; icon: React.ReactNode }> = {
    success: {
      wrapper: "bg-white border-emerald-200 text-zinc-900 shadow-lg",
      icon: <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />,
    },
    warning: {
      wrapper: "bg-white border-amber-200 text-zinc-900 shadow-lg",
      icon: <Info className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />,
    },
    error: {
      wrapper: "bg-white border-red-200 text-zinc-900 shadow-lg",
      icon: <AlertCircle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />,
    },
  };

  const active = styles[toast.type];

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed bottom-5 right-5 z-50 max-w-sm w-[calc(100vw-2.5rem)] animate-in fade-in slide-in-from-bottom-3 duration-200"
    >
      <div className={`border rounded-xl p-3.5 flex items-start gap-3 ${active.wrapper}`}>
        {active.icon}
        <div className="flex-1 min-w-0">
          <div className="text-xs font-semibold text-zinc-900">{toast.title}</div>
          {toast.description && (
            <p className="text-[11px] text-zinc-500 mt-0.5 leading-relaxed break-words">
              {toast.description}
            </p>
          )}
        </div>
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss notification"
          className="p-1 text-zinc-400 hover:text-zinc-700 rounded-md shrink-0"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
}
