import { PDFDocument, StandardFonts, rgb, degrees } from "pdf-lib";
import { PDFPageItem } from "@/types/document";

export function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  window.URL.revokeObjectURL(url);
}

export function parsePageRange(input: string, maxPages: number): Set<number> {
  const result = new Set<number>();
  for (const part of input.split(",")) {
    const trimmed = part.trim();
    if (!trimmed) continue;
    if (trimmed.includes("-")) {
      const [startStr, endStr] = trimmed.split("-");
      const start = parseInt(startStr, 10);
      const end = parseInt(endStr, 10);
      if (!isNaN(start) && !isNaN(end)) {
        for (let i = Math.min(start, end); i <= Math.max(start, end); i++) {
          if (i >= 1 && i <= maxPages) result.add(i);
        }
      }
    } else {
      const num = parseInt(trimmed, 10);
      if (!isNaN(num) && num >= 1 && num <= maxPages) result.add(num);
    }
  }
  return result;
}

function wrapTextLines(text: string, maxCharsPerLine = 80): string[] {
  const result: string[] = [];
  for (const para of text.split("\n")) {
    if (!para.trim()) {
      result.push("");
      continue;
    }
    let currentLine = "";
    for (const word of para.split(" ")) {
      if ((currentLine + " " + word).trim().length <= maxCharsPerLine) {
        currentLine = (currentLine + " " + word).trim();
      } else {
        if (currentLine) result.push(currentLine);
        currentLine = word;
      }
    }
    if (currentLine) result.push(currentLine);
  }
  return result;
}

async function imageFileToNormalizedJpegBytes(
  file: File,
  maxDimension = 2600,
  quality = 0.88
): Promise<{ bytes: Uint8Array; width: number; height: number }> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    const objectUrl = URL.createObjectURL(file);

    img.onload = () => {
      URL.revokeObjectURL(objectUrl);
      let { width, height } = img;
      if (width > maxDimension || height > maxDimension) {
        const scale = maxDimension / Math.max(width, height);
        width = Math.round(width * scale);
        height = Math.round(height * scale);
      }

      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext("2d");
      if (!ctx) {
        reject(new Error("Canvas context unavailable"));
        return;
      }

      ctx.fillStyle = "#FFFFFF";
      ctx.fillRect(0, 0, width, height);
      ctx.drawImage(img, 0, 0, width, height);

      canvas.toBlob(
        async (blob) => {
          if (!blob) {
            reject(new Error("Failed to encode image"));
            return;
          }
          resolve({ bytes: new Uint8Array(await blob.arrayBuffer()), width, height });
        },
        "image/jpeg",
        quality
      );
    };

    img.onerror = () => {
      URL.revokeObjectURL(objectUrl);
      reject(new Error(`Could not load image: ${file.name}`));
    };

    img.src = objectUrl;
  });
}

export async function exportOrganizedPdfClient(
  sourceFile: File,
  pages: PDFPageItem[],
  watermarkText: string
): Promise<Blob> {
  const srcDoc = await PDFDocument.load(await sourceFile.arrayBuffer());
  const outDoc = await PDFDocument.create();
  const fontRegular = await outDoc.embedFont(StandardFonts.Helvetica);
  const fontBold = await outDoc.embedFont(StandardFonts.HelveticaBold);

  for (const p of pages) {
    let targetPage;

    if (p.isCustomNote) {
      targetPage = outDoc.addPage([595.28, 841.89]);
      const { width, height } = targetPage.getSize();
      let cursorY = height - 56;

      if (p.noteTitle) {
        targetPage.drawText(p.noteTitle, {
          x: 48,
          y: cursorY,
          size: 16,
          font: fontBold,
          color: rgb(0.09, 0.09, 0.11),
        });
        cursorY -= 14;
        targetPage.drawLine({
          start: { x: 48, y: cursorY },
          end: { x: width - 48, y: cursorY },
          thickness: 0.75,
          color: rgb(0.85, 0.85, 0.88),
        });
        cursorY -= 24;
      }

      for (const line of wrapTextLines(p.noteText || "", 80)) {
        if (cursorY < 56) {
          targetPage = outDoc.addPage([595.28, 841.89]);
          cursorY = height - 56;
        }
        targetPage.drawText(line, {
          x: 48,
          y: cursorY,
          size: 11.5,
          font: fontRegular,
          color: rgb(0.18, 0.18, 0.21),
        });
        cursorY -= 18;
      }

      if (p.rotation !== 0) {
        targetPage.setRotation(degrees(p.rotation));
      }
    } else {
      const [copied] = await outDoc.copyPages(srcDoc, [p.originalIndex]);
      copied.setRotation(degrees((copied.getRotation().angle + p.rotation) % 360));
      targetPage = outDoc.addPage(copied);
    }

    if (watermarkText.trim()) {
      const { width, height } = targetPage.getSize();
      targetPage.drawText(watermarkText.trim(), {
        x: width * 0.22,
        y: height * 0.45,
        size: 42,
        font: fontBold,
        color: rgb(0.6, 0.6, 0.6),
        opacity: 0.28,
        rotate: degrees(45),
      });
    }
  }

  const outBytes = await outDoc.save();
  return new Blob([outBytes as unknown as BlobPart], { type: "application/pdf" });
}

export async function compileImagesToPdfClient(
  files: File[],
  pageSize: "A4" | "FIT",
  margin: number
): Promise<Blob> {
  const pdfDoc = await PDFDocument.create();
  const a4Width = 595.28;
  const a4Height = 841.89;

  for (const imgFile of files) {
    const { bytes, width: imgW, height: imgH } = await imageFileToNormalizedJpegBytes(imgFile);
    const embeddedJpg = await pdfDoc.embedJpg(bytes);

    if (pageSize === "FIT") {
      const page = pdfDoc.addPage([imgW, imgH]);
      page.drawImage(embeddedJpg, { x: 0, y: 0, width: imgW, height: imgH });
    } else {
      const isLandscape = imgW > imgH;
      const pw = isLandscape ? a4Height : a4Width;
      const ph = isLandscape ? a4Width : a4Height;
      const page = pdfDoc.addPage([pw, ph]);

      const availW = Math.max(50, pw - margin * 2);
      const availH = Math.max(50, ph - margin * 2);
      const scale = Math.min(availW / imgW, availH / imgH);
      const drawW = imgW * scale;
      const drawH = imgH * scale;

      page.drawImage(embeddedJpg, {
        x: (pw - drawW) / 2,
        y: (ph - drawH) / 2,
        width: drawW,
        height: drawH,
      });
    }
  }

  const pdfBytes = await pdfDoc.save();
  return new Blob([pdfBytes as unknown as BlobPart], { type: "application/pdf" });
}

export async function mergePdfsClient(files: File[]): Promise<Blob> {
  const mergedPdf = await PDFDocument.create();
  for (const pdfFile of files) {
    const srcDoc = await PDFDocument.load(await pdfFile.arrayBuffer());
    const copiedPages = await mergedPdf.copyPages(srcDoc, srcDoc.getPageIndices());
    copiedPages.forEach((p) => mergedPdf.addPage(p));
  }
  const mergedBytes = await mergedPdf.save();
  return new Blob([mergedBytes as unknown as BlobPart], { type: "application/pdf" });
}
