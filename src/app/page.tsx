"use client";
import React, { useCallback, useEffect, useState } from "react";
import { arrayMove } from "@dnd-kit/sortable";
import { ArrowLeft } from "lucide-react";
import {
  ConvertDirection,
  ConvertTargetFormat,
  InspectorSettings,
  PDFPageItem,
  StudyPackResponse,
  ToolMode,
} from "@/types/document";
import { renderPdfPagesToThumbnails } from "@/lib/pdf-client-renderer";
import { docuforgeApi } from "@/lib/api-client";
import {
  compileImagesToPdfClient,
  exportOrganizedPdfClient,
  mergePdfsClient,
  parsePageRange,
  triggerBlobDownload,
} from "@/lib/pdf-client-ops";
import { ErrorBoundary } from "@/components/common/error-boundary";
import { ToastBanner, ToastMessage, ToastType } from "@/components/common/toast-banner";
import { StudioHeader } from "@/components/layout/studio-header";
import { LandingHero } from "@/components/layout/landing-hero";
import { InspectorSidebar } from "@/components/layout/inspector-sidebar";
import { FileDropzone } from "@/components/workspace/file-dropzone";
import { OrganizeWorkspace } from "@/components/workspace/organize-workspace";
import { QueuedFilesList } from "@/components/workspace/queued-files-list";
import { SmartNoteModal } from "@/components/workspace/smart-note-modal";
import { StudyPackView } from "@/components/workspace/study-pack-view";

const PDF_CONVERT_ROUTES: Record<ConvertTargetFormat, { endpoint: string; ext: string }> = {
  docx: { endpoint: "/api/py/pdf-to-word", ext: ".docx" },
  pptx: { endpoint: "/api/py/pdf-to-pptx", ext: ".pptx" },
  xlsx: { endpoint: "/api/py/pdf-to-excel", ext: ".xlsx" },
  md: { endpoint: "/api/py/pdf-to-md", ext: ".md" },
  html: { endpoint: "/api/py/pdf-to-html", ext: ".html" },
  txt: { endpoint: "/api/py/pdf-to-txt", ext: ".txt" },
  png_zip: { endpoint: "/api/py/pdf-to-images", ext: "_images.zip" },
};

export default function DocuForgeStudioPage() {
  const [showLanding, setShowLanding] = useState(true);
  const [activeTool, setActiveTool] = useState<ToolMode>("organize");
  const [engineOnline, setEngineOnline] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const [pages, setPages] = useState<PDFPageItem[]>([]);
  const [deletedHistory, setDeletedHistory] = useState<PDFPageItem[][]>([]);
  const [loadingThumbnails, setLoadingThumbnails] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [studyPackData, setStudyPackData] = useState<StudyPackResponse | null>(null);
  const [toast, setToast] = useState<ToastMessage | null>(null);

  const [noteModalOpen, setNoteModalOpen] = useState(false);
  const [insertAfterIdx, setInsertAfterIdx] = useState<number>(0);
  const [editingNotePageId, setEditingNotePageId] = useState<string | null>(null);

  const [settings, setSettings] = useState<InspectorSettings>({
    watermarkText: "",
    compressLevel: "recommended",
    pageSize: "A4",
    pageMargin: 24,
    convertDirection: "pdf_to_other",
    convertFormat: "docx",
    imageDpi: 150,
  });

  const notify = useCallback((type: ToastType, title: string, description?: string) => {
    setToast({ id: String(Date.now()), type, title, description });
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 5000);
    return () => clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    docuforgeApi
      .checkHealth()
      .then(() => setEngineOnline(true))
      .catch(() => setEngineOnline(false));
  }, []);

  const handleReset = () => {
    setFiles([]);
    setPages([]);
    setDeletedHistory([]);
    setStudyPackData(null);
  };

  const handleSelectTool = (tool: ToolMode) => {
    setActiveTool(tool);
    setShowLanding(false);
    handleReset();
  };

  const handleLaunchFromLanding = (
    tool: ToolMode,
    convertDir?: ConvertDirection,
    convertFmt?: ConvertTargetFormat
  ) => {
    setActiveTool(tool);
    if (convertDir || convertFmt) {
      setSettings((prev) => ({
        ...prev,
        ...(convertDir ? { convertDirection: convertDir } : {}),
        ...(convertFmt ? { convertFormat: convertFmt } : {}),
      }));
    }
    setShowLanding(false);
    handleReset();
  };

  const handleFilesSelected = async (selected: File[]) => {
    setFiles(selected);
    if (activeTool === "organize" && selected[0]?.type === "application/pdf") {
      setLoadingThumbnails(true);
      try {
        setPages(await renderPdfPagesToThumbnails(selected[0]));
      } catch {
        notify(
          "error",
          "Failed to render PDF preview",
          "Ensure the file is a valid, unencrypted PDF document."
        );
        setFiles([]);
      } finally {
        setLoadingThumbnails(false);
      }
    } else if (activeTool === "study" && selected[0]) {
      setIsProcessing(true);
      try {
        const formData = new FormData();
        formData.append("file", selected[0]);
        formData.append("question_count", "10");
        const { data, processTimeMs } =
          await docuforgeApi.generateStudyPack<StudyPackResponse>(formData);
        setStudyPackData(data);
        notify(
          "success",
          "Study Pack Ready",
          processTimeMs ? `Analyzed in ${Math.round(Number(processTimeMs))}ms` : undefined
        );
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : "Failed to analyze document";
        notify("error", "Study Pack Generation Failed", msg);
        setFiles([]);
      } finally {
        setIsProcessing(false);
      }
    }
  };

  const handleReorder = (activeId: string, overId: string) => {
    setPages((items) =>
      arrayMove(
        items,
        items.findIndex((i) => i.id === activeId),
        items.findIndex((i) => i.id === overId)
      )
    );
  };

  const handleRotatePage = (id: string) => {
    setPages((items) =>
      items.map((p) => (p.id === id ? { ...p, rotation: (p.rotation + 90) % 360 } : p))
    );
  };

  const handleRotateAll = () => {
    setPages((items) => items.map((p) => ({ ...p, rotation: (p.rotation + 90) % 360 })));
  };

  const handleDeletePage = (id: string) => {
    if (pages.length <= 1) {
      notify("warning", "Cannot Delete Last Page", "A PDF document must keep at least one page.");
      return;
    }
    setDeletedHistory((prev) => [...prev, pages]);
    setPages((items) => items.filter((p) => p.id !== id));
  };

  const handleUndoDelete = () => {
    if (deletedHistory.length === 0) return;
    setPages(deletedHistory[deletedHistory.length - 1]);
    setDeletedHistory((prev) => prev.slice(0, -1));
  };

  const handleSaveNotePage = (title: string, typedText: string, previewDataUrl: string) => {
    if (editingNotePageId) {
      setPages((prev) =>
        prev.map((p) =>
          p.id === editingNotePageId
            ? { ...p, noteTitle: title, noteText: typedText, thumbnailDataUrl: previewDataUrl }
            : p
        )
      );
      setEditingNotePageId(null);
      notify("success", "Smart Note Updated");
      return;
    }

    const newPage: PDFPageItem = {
      id: `custom-note-${Date.now()}`,
      originalIndex: -1,
      pageNumber: pages.length + 1,
      rotation: 0,
      thumbnailDataUrl: previewDataUrl,
      width: 595,
      height: 842,
      isCustomNote: true,
      noteTitle: title,
      noteText: typedText,
    };

    setDeletedHistory((prev) => [...prev, pages]);
    setPages((prev) => {
      const copy = [...prev];
      copy.splice(insertAfterIdx + 1, 0, newPage);
      return copy;
    });
    notify("success", "Smart Note Page Inserted", `Added after page ${insertAfterIdx + 1}.`);
  };

  const handleBulkRangeAction = (rangeInput: string, action: "remove" | "keep"): boolean => {
    if (!rangeInput.trim()) return false;
    const targetSet = parsePageRange(rangeInput, pages.length);
    if (targetSet.size === 0) {
      notify("warning", "Invalid Page Range", "Use formats like 1-5, 8, 12-20.");
      return false;
    }

    const filtered = pages.filter((_, idx) =>
      action === "remove" ? !targetSet.has(idx + 1) : targetSet.has(idx + 1)
    );
    if (filtered.length === 0) {
      notify("warning", "Operation Blocked", "Cannot remove all pages from the document.");
      return false;
    }

    setDeletedHistory((prev) => [...prev, pages]);
    setPages(filtered);
    notify(
      "success",
      action === "remove" ? "Pages Removed" : "Pages Filtered",
      `${filtered.length} page(s) remaining in workspace.`
    );
    return true;
  };

  const handleExport = async () => {
    if (files.length === 0) return;
    setIsProcessing(true);

    try {
      if (activeTool === "organize") {
        const blob = await exportOrganizedPdfClient(files[0], pages, settings.watermarkText);
        triggerBlobDownload(blob, `edited_${files[0].name}`);
        notify("success", "PDF Exported", "Compiled locally in browser memory.");
        return;
      }

      if (activeTool === "img2pdf") {
        const blob = await compileImagesToPdfClient(files, settings.pageSize, settings.pageMargin);
        triggerBlobDownload(blob, "compiled_images.pdf");
        notify("success", "Images Compiled to PDF", `${files.length} image(s) merged.`);
        return;
      }

      if (activeTool === "merge") {
        const blob = await mergePdfsClient(files);
        triggerBlobDownload(blob, "merged_document.pdf");
        notify("success", "PDFs Merged", `${files.length} documents combined.`);
        return;
      }

      const formData = new FormData();
      formData.append("file", files[0]);
      const baseName = files[0].name.replace(/\.[^/.]+$/, "");

      if (activeTool === "compress") {
        formData.append("level", settings.compressLevel);
        const { data, processTimeMs } = await docuforgeApi.compressPdf(formData);
        triggerBlobDownload(data, `compressed_${files[0].name}`);
        notify(
          "success",
          "PDF Compressed",
          processTimeMs ? `Processed in ${Math.round(Number(processTimeMs))}ms` : undefined
        );
      } else if (activeTool === "convert") {
        if (settings.convertDirection === "other_to_pdf") {
          const { data, processTimeMs } = await docuforgeApi.officeToPdf(formData);
          triggerBlobDownload(data, `${baseName}.pdf`);
          notify(
            "success",
            "Converted to PDF",
            processTimeMs ? `Processed in ${Math.round(Number(processTimeMs))}ms` : undefined
          );
        } else {
          const route = PDF_CONVERT_ROUTES[settings.convertFormat];
          if (settings.convertFormat === "png_zip") {
            formData.append("dpi", String(settings.imageDpi));
          }
          const { data, processTimeMs } = await docuforgeApi.convertFromPdf(
            route.endpoint,
            formData
          );
          triggerBlobDownload(data, `${baseName}${route.ext}`);
          notify(
            "success",
            "Conversion Complete",
            processTimeMs ? `Processed in ${Math.round(Number(processTimeMs))}ms` : undefined
          );
        }
      }
    } catch (err: unknown) {
      console.error("Export Error:", err);
      const msg = err instanceof Error ? err.message : "Ensure FastAPI engine is reachable";
      notify("error", "Document Processing Failed", msg);
    } finally {
      setIsProcessing(false);
    }
  };

  const editingPageObj = pages.find((p) => p.id === editingNotePageId);

  return (
    <ErrorBoundary>
      <div className="min-h-screen flex flex-col bg-[#F8F9FA] text-zinc-900">
        <StudioHeader
          activeTool={activeTool}
          showLanding={showLanding}
          onGoHome={() => setShowLanding(true)}
          onSelectTool={handleSelectTool}
          engineOnline={engineOnline}
          hasFiles={files.length > 0}
          isProcessing={isProcessing}
          onReset={handleReset}
          onExport={handleExport}
        />

        {showLanding ? (
          <LandingHero engineOnline={engineOnline} onLaunchTool={handleLaunchFromLanding} />
        ) : activeTool === "study" && studyPackData ? (
          <StudyPackView data={studyPackData} onReset={handleReset} />
        ) : (
          <div className="flex-1 flex flex-col lg:flex-row overflow-x-hidden">
            {files.length === 0 ? (
              <div className="flex-1 flex flex-col">
                <div className="px-4 sm:px-8 pt-4 flex items-center justify-between">
                  <button
                    type="button"
                    onClick={() => setShowLanding(true)}
                    className="inline-flex items-center gap-1.5 text-xs font-medium text-zinc-500 hover:text-zinc-900"
                  >
                    <ArrowLeft className="w-3.5 h-3.5" />
                    <span>Back to All Tools Overview</span>
                  </button>
                </div>

                <FileDropzone
                  mode={activeTool}
                  convertDirection={settings.convertDirection}
                  onToggleConvertDirection={(dir) => {
                    setSettings((prev) => ({ ...prev, convertDirection: dir }));
                    handleReset();
                  }}
                  onFilesSelected={handleFilesSelected}
                />
              </div>
            ) : activeTool === "study" && isProcessing ? (
              <div className="flex-1 py-20 flex flex-col items-center justify-center gap-2 font-mono text-xs text-zinc-600">
                <div className="w-6 h-6 border-2 border-zinc-900 border-t-transparent rounded-full animate-spin" />
                <span>ANALYZING DOCUMENT & GENERATING SHORT NOTES + QUIZ...</span>
              </div>
            ) : activeTool === "organize" ? (
              loadingThumbnails ? (
                <div className="flex-1 py-20 flex items-center justify-center font-mono text-xs text-zinc-500">
                  RENDERING PDF SHEETS IN MEMORY...
                </div>
              ) : (
                <OrganizeWorkspace
                  pages={pages}
                  canUndo={deletedHistory.length > 0}
                  onReorder={handleReorder}
                  onRotatePage={handleRotatePage}
                  onRotateAll={handleRotateAll}
                  onDeletePage={handleDeletePage}
                  onUndoDelete={handleUndoDelete}
                  onInsertNoteAfter={(idx) => {
                    setEditingNotePageId(null);
                    setInsertAfterIdx(idx);
                    setNoteModalOpen(true);
                  }}
                  onEditNote={(page) => {
                    setEditingNotePageId(page.id);
                    setNoteModalOpen(true);
                  }}
                  onBulkRangeAction={handleBulkRangeAction}
                />
              )
            ) : (
              <QueuedFilesList
                files={files}
                onRemoveFile={(idx) => setFiles((prev) => prev.filter((_, i) => i !== idx))}
              />
            )}

            {activeTool !== "study" && (
              <InspectorSidebar
                mode={activeTool}
                files={files}
                pageCount={pages.length}
                settings={settings}
                onUpdateSettings={(partial) => setSettings((prev) => ({ ...prev, ...partial }))}
                onExport={handleExport}
                isProcessing={isProcessing}
                onResetFiles={handleReset}
              />
            )}
          </div>
        )}

        <SmartNoteModal
          isOpen={noteModalOpen}
          insertAfterPage={insertAfterIdx + 1}
          initialTitle={editingPageObj?.noteTitle || ""}
          initialText={editingPageObj?.noteText || ""}
          onClose={() => {
            setNoteModalOpen(false);
            setEditingNotePageId(null);
          }}
          onSaveNotePage={handleSaveNotePage}
        />

        <ToastBanner toast={toast} onDismiss={() => setToast(null)} />
      </div>
    </ErrorBoundary>
  );
}
