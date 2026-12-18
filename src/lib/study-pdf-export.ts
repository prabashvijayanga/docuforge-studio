import { PDFDocument, StandardFonts, rgb } from "pdf-lib";
import { StudyPackResponse } from "@/types/document";
import { triggerBlobDownload } from "@/lib/pdf-client-ops";

function wrapLine(text: string, maxChars = 82): string[] {
  const words = text.split(/\s+/);
  const lines: string[] = [];
  let current = "";
  for (const w of words) {
    if ((current + " " + w).trim().length <= maxChars) {
      current = (current + " " + w).trim();
    } else {
      if (current) lines.push(current);
      current = w;
    }
  }
  if (current) lines.push(current);
  return lines.length > 0 ? lines : [""];
}

export async function exportStudyPackPdf(
  data: StudyPackResponse,
  mode: "short_note" | "quiz_sheet"
): Promise<void> {
  const pdfDoc = await PDFDocument.create();
  const fontReg = await pdfDoc.embedFont(StandardFonts.Helvetica);
  const fontBold = await pdfDoc.embedFont(StandardFonts.HelveticaBold);

  const pw = 595.28;
  const ph = 841.89;
  let page = pdfDoc.addPage([pw, ph]);
  let y = ph - 50;

  const ensureSpace = (needed: number) => {
    if (y - needed < 50) {
      page = pdfDoc.addPage([pw, ph]);
      y = ph - 50;
    }
  };

  const drawWrapped = (
    text: string,
    size: number,
    bold = false,
    indent = 45,
    color = rgb(0.12, 0.12, 0.15)
  ) => {
    const clean = text.replace(/[^\x20-\x7E\n]/g, "");
    const lines = wrapLine(clean, bold ? 72 : 82);
    for (const ln of lines) {
      ensureSpace(size + 8);
      page.drawText(ln, {
        x: indent,
        y,
        size,
        font: bold ? fontBold : fontReg,
        color,
      });
      y -= size + 6;
    }
  };

  if (mode === "short_note") {
    drawWrapped(
      `SHORT NOTE: ${data.documentTitle.toUpperCase()}`,
      16,
      true,
      45,
      rgb(0.05, 0.05, 0.08)
    );
    drawWrapped(
      `Pages: ${data.pageCount}  |  Words: ${data.wordCount}  |  Est. Revision Time: ${data.readingTimeMinutes} min`,
      9.5,
      false,
      45,
      rgb(0.45, 0.45, 0.5)
    );
    y -= 10;

    if (data.keyTopics.length > 0) {
      drawWrapped("KEY CONCEPTS & TOPICS", 12, true);
      drawWrapped(data.keyTopics.join("  •  "), 10, false, 45);
      y -= 10;
    }

    if (data.definitions.length > 0) {
      drawWrapped("IMPORTANT DEFINITIONS & FORMULAS", 12, true);
      for (const d of data.definitions) {
        drawWrapped(`• ${d.term} (P.${d.page}): ${d.meaning}`, 10, false, 52);
      }
      y -= 10;
    }

    drawWrapped("HIGH-YIELD REVISION NOTES BY SECTION", 12, true);
    for (const sec of data.sections) {
      y -= 4;
      drawWrapped(`${sec.heading} (Page ${sec.page})`, 11, true, 45);
      for (const b of sec.bullets) {
        drawWrapped(`- ${b}`, 10, false, 55);
      }
    }
  } else {
    drawWrapped(`PRACTICE QUIZ: ${data.documentTitle.toUpperCase()}`, 16, true);
    drawWrapped(`Total Questions: ${data.quiz.length} Multiple-Choice Questions`, 10, false);
    y -= 12;

    data.quiz.forEach((q, idx) => {
      ensureSpace(90);
      drawWrapped(`Q${idx + 1}. ${q.question.replace(/\n/g, " ")}`, 10.5, true, 45);
      q.options.forEach((opt, oIdx) => {
        const letter = String.fromCharCode(65 + oIdx);
        drawWrapped(`${letter}) ${opt}`, 10, false, 60);
      });
      y -= 8;
    });

    ensureSpace(120);
    y -= 12;
    drawWrapped("ANSWER KEY & EXPLANATIONS", 13, true);
    data.quiz.forEach((q, idx) => {
      const correctLetter = String.fromCharCode(65 + q.correctIndex);
      drawWrapped(
        `Q${idx + 1}: ${correctLetter} (${q.options[q.correctIndex]}) — ${q.explanation}`,
        9.5,
        false,
        45
      );
    });
  }

  const pdfBytes = await pdfDoc.save();
  const blob = new Blob([pdfBytes as unknown as BlobPart], { type: "application/pdf" });
  triggerBlobDownload(
    blob,
    mode === "short_note"
      ? `${data.documentTitle}_Short_Note.pdf`
      : `${data.documentTitle}_Practice_Quiz.pdf`
  );
}

export function exportStudyPackMarkdown(data: StudyPackResponse): void {
  const lines: string[] = [
    `# ${data.documentTitle} — Study Notes`,
    ``,
    `- **Pages Analyzed:** ${data.pageCount}`,
    `- **Word Count:** ${data.wordCount}`,
    `- **Estimated Revision Time:** ~${data.readingTimeMinutes} min`,
    ``,
  ];

  if (data.keyTopics.length > 0) {
    lines.push(`## Core Concepts`, data.keyTopics.map((t) => `\`#${t}\``).join(" "), ``);
  }

  if (data.definitions.length > 0) {
    lines.push(`## Key Definitions & Formulas`);
    for (const d of data.definitions) {
      lines.push(`- **${d.term}** *(Page ${d.page})*: ${d.meaning}`);
    }
    lines.push(``);
  }

  lines.push(`## Section Summaries`);
  for (const sec of data.sections) {
    lines.push(`### ${sec.heading} *(Page ${sec.page})*`);
    for (const b of sec.bullets) {
      lines.push(`- ${b}`);
    }
    lines.push(``);
  }

  const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
  triggerBlobDownload(blob, `${data.documentTitle}_Short_Note.md`);
}
