"use strict";
/**
 * doc_common.js
 * =============
 * Shared helpers for the BAH2026 document-builder scripts.
 * Wraps the `docx` npm package into project-specific primitives.
 *
 * Exports:
 *   titleBlock(title)            → [...Paragraph]  cover block
 *   H1(text, num)               → Paragraph        numbered heading
 *   P(text)                     → Paragraph        body paragraph
 *   Caption(text)               → Paragraph        figure caption
 *   imgP(imagePath, w, h)       → Paragraph        inline image  (skipped if file missing)
 *   tbl(colWidths, headers, rows) → Table           bordered table
 *   basisNote(text)             → Paragraph        grey italic basis note
 *   buildDoc(body, title)       → Document         full docx document
 *   Packer, fs                  → re-exported for use in calling scripts
 */

const {
  Document,
  Packer,
  Paragraph,
  TextRun,
  HeadingLevel,
  Table,
  TableRow,
  TableCell,
  WidthType,
  AlignmentType,
  BorderStyle,
  ImageRun,
  ShadingType,
} = require("docx");

const fs = require("fs");

// ── Colour palette ────────────────────────────────────────────────────────────
const BRAND_BLUE   = "1A3A6B";   // deep navy  — headings / header cells
const BRAND_ACCENT = "2E86DE";   // mid blue   — title accent
const LIGHT_BLUE   = "D6E4F7";   // pale blue  — table header row background
const GREY_TEXT    = "555555";   // medium grey — captions / basis note
const WHITE        = "FFFFFF";

// ── Border helper ─────────────────────────────────────────────────────────────
const solidBorder = { style: BorderStyle.SINGLE, size: 6, color: "AAAAAA" };
const cellBorders  = { top: solidBorder, bottom: solidBorder, left: solidBorder, right: solidBorder };

// ── Font & size constants ─────────────────────────────────────────────────────
const BODY_FONT   = "Calibri";
const HEAD_FONT   = "Calibri";
const BODY_SIZE   = 22;   // half-points  → 11 pt
const HEAD1_SIZE  = 28;   // → 14 pt
const TITLE_SIZE  = 40;   // → 20 pt
const CAPTION_SIZE = 18;  // → 9 pt

// =============================================================================
// Title block — cover section
// =============================================================================
function titleBlock(docTitle) {
  return [
    new Paragraph({
      children: [
        new TextRun({
          text: "Route Resilience Intelligence Platform",
          bold: true,
          size: TITLE_SIZE,
          color: BRAND_BLUE,
          font: HEAD_FONT,
        }),
      ],
      alignment: AlignmentType.CENTER,
      spacing: { before: 400, after: 120 },
    }),
    new Paragraph({
      children: [
        new TextRun({
          text: docTitle,
          bold: true,
          size: 32,
          color: BRAND_ACCENT,
          font: HEAD_FONT,
        }),
      ],
      alignment: AlignmentType.CENTER,
      spacing: { before: 0, after: 120 },
    }),
    new Paragraph({
      children: [
        new TextRun({ text: "Team JungliCode  ·  ISRO Bharatiya Antariksha Hackathon (BAH) 2026", size: BODY_SIZE, color: GREY_TEXT, font: BODY_FONT, italics: true }),
      ],
      alignment: AlignmentType.CENTER,
      spacing: { before: 0, after: 600 },
    }),
  ];
}

// =============================================================================
// Numbered heading  H1("Section title", 3)  →  "3. Section title"
// =============================================================================
function H1(text, num) {
  return new Paragraph({
    children: [
      new TextRun({
        text: `${num}.  ${text}`,
        bold: true,
        size: HEAD1_SIZE,
        color: BRAND_BLUE,
        font: HEAD_FONT,
      }),
    ],
    heading: HeadingLevel.HEADING_1,
    spacing: { before: 320, after: 160 },
  });
}

// =============================================================================
// Body paragraph
// =============================================================================
function P(text) {
  return new Paragraph({
    children: [
      new TextRun({ text, size: BODY_SIZE, font: BODY_FONT }),
    ],
    alignment: AlignmentType.JUSTIFIED,
    spacing: { before: 80, after: 160 },
  });
}

// =============================================================================
// Figure caption  (centred, grey, italic, smaller)
// =============================================================================
function Caption(text) {
  return new Paragraph({
    children: [
      new TextRun({ text, italics: true, size: CAPTION_SIZE, color: GREY_TEXT, font: BODY_FONT }),
    ],
    alignment: AlignmentType.CENTER,
    spacing: { before: 60, after: 240 },
  });
}

// =============================================================================
// Inline image paragraph  (gracefully skipped if the file does not exist)
// =============================================================================
function imgP(imagePath, widthEmu, heightEmu) {
  if (!fs.existsSync(imagePath)) {
    console.warn(`[doc_common] Image not found, skipping: ${imagePath}`);
    return new Paragraph({
      children: [
        new TextRun({
          text: `[Image not found: ${imagePath}]`,
          italics: true,
          color: "CC0000",
          size: BODY_SIZE,
          font: BODY_FONT,
        }),
      ],
      alignment: AlignmentType.CENTER,
      spacing: { before: 120, after: 120 },
    });
  }
  const imgData = fs.readFileSync(imagePath);
  return new Paragraph({
    children: [
      new ImageRun({
        data: imgData,
        transformation: { width: widthEmu, height: heightEmu },
      }),
    ],
    alignment: AlignmentType.CENTER,
    spacing: { before: 120, after: 120 },
  });
}

// =============================================================================
// Bordered table
//   colWidths : number[]   (DXA units, 1440 DXA = 1 inch)
//   headers   : string[]
//   rows      : string[][]
// =============================================================================
function tbl(colWidths, headers, rows) {
  // Header row
  const headerCells = headers.map((h, i) =>
    new TableCell({
      children: [
        new Paragraph({
          children: [
            new TextRun({ text: h, bold: true, color: WHITE, font: HEAD_FONT, size: BODY_SIZE }),
          ],
          alignment: AlignmentType.CENTER,
        }),
      ],
      width: { size: colWidths[i], type: WidthType.DXA },
      shading: { fill: BRAND_BLUE, type: ShadingType.CLEAR, color: "auto" },
      borders: cellBorders,
    })
  );

  const tableRows = [new TableRow({ children: headerCells, tableHeader: true })];

  // Data rows  (alternate light blue / white)
  rows.forEach((row, ri) => {
    const shade = ri % 2 === 0 ? WHITE : LIGHT_BLUE;
    const cells = row.map((cell, ci) =>
      new TableCell({
        children: [
          new Paragraph({
            children: [new TextRun({ text: String(cell), size: BODY_SIZE, font: BODY_FONT })],
            spacing: { before: 60, after: 60 },
          }),
        ],
        width: { size: colWidths[ci], type: WidthType.DXA },
        shading: { fill: shade, type: ShadingType.CLEAR, color: "auto" },
        borders: cellBorders,
      })
    );
    tableRows.push(new TableRow({ children: cells }));
  });

  return new Table({ rows: tableRows, width: { size: 100, type: WidthType.PERCENTAGE } });
}

// =============================================================================
// Basis note — italic grey paragraph at end of each document section
// =============================================================================
function basisNote(text) {
  return new Paragraph({
    children: [
      new TextRun({
        text: "Basis note: ",
        bold: true,
        italics: true,
        size: CAPTION_SIZE,
        color: GREY_TEXT,
        font: BODY_FONT,
      }),
      new TextRun({
        text,
        italics: true,
        size: CAPTION_SIZE,
        color: GREY_TEXT,
        font: BODY_FONT,
      }),
    ],
    spacing: { before: 240, after: 120 },
    border: {
      top: { style: BorderStyle.SINGLE, size: 4, color: BRAND_ACCENT },
    },
  });
}

// =============================================================================
// Build the full Document wrapper
// =============================================================================
function buildDoc(body, title) {
  return new Document({
    title,
    creator: "JungliCode — BAH2026",
    description: "Route Resilience Intelligence Platform — ISRO BAH 2026",
    sections: [
      {
        properties: {
          page: {
            margin: { top: 720, bottom: 720, left: 900, right: 900 },
          },
        },
        children: body,
      },
    ],
  });
}

// =============================================================================
// Exports
// =============================================================================
module.exports = { titleBlock, basisNote, H1, P, Caption, imgP, tbl, buildDoc, Packer, fs };
