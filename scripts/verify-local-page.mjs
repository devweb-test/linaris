#!/usr/bin/env node

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const input = process.argv[2];
if (!input) {
  console.error('Usage: node verify-local-page.mjs <package-directory> [--windows-root-length N]');
  process.exit(2);
}

const root = path.resolve(input);
if (!fs.existsSync(root) || !fs.statSync(root).isDirectory()) {
  console.error(`Not a directory: ${root}`);
  process.exit(2);
}

const errors = new Set();
const warnings = new Set();
const option = process.argv.indexOf('--windows-root-length');
const windowsRootLength = option < 0 ? 100 : Number(process.argv[option + 1]);
if (!Number.isInteger(windowsRootLength) || windowsRootLength < 0) {
  console.error('--windows-root-length must be a non-negative integer');
  process.exit(2);
}
let checks = 0;
let textFiles = 0;

function decodeEntities(value) {
  return value
    .replaceAll('&amp;', '&')
    .replaceAll('&quot;', '"')
    .replaceAll('&#39;', "'");
}

function visit(directory) {
  const names = new Map();
  for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
    const file = path.join(directory, entry.name);
    checkName(file);
    const folded = entry.name.toLowerCase();
    if (names.has(folded)) errors.add(`Case-insensitive name collision: ${path.relative(root, file)} and ${names.get(folded)}`);
    names.set(folded, path.relative(root, file));
    if (entry.isDirectory()) {
      visit(file);
    } else {
      if (/\.(?:html?|css)$/i.test(entry.name)) inspectText(file);
    }
  }
}

function checkName(file) {
  const name = path.basename(file);
  if (/[<>:"\\|?*\x00-\x1f]/.test(name) || /[. ]$/.test(name) || /^(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\.|$)/i.test(name)) {
    errors.add(`Windows-incompatible filename: ${path.relative(root, file)}`);
  }
  if (name.length > 255) errors.add(`Overlong path segment: ${path.relative(root, file)}`);
  const relative = path.relative(root, file);
  if (windowsRootLength + 1 + relative.length >= 260) {
    warnings.add(`Windows long-path risk (${windowsRootLength + 1 + relative.length} characters with destination prefix): ${relative}`);
  }
}

function inspectText(file) {
  textFiles += 1;
  const text = fs.readFileSync(file, 'utf8');
  if (/\.html?$/i.test(file)) {
    for (const match of text.matchAll(/\b(?:src|href|poster|data-src|data-lazy-src|data-rocket-src)\s*=\s*(['"])(.*?)\1/gi)) checkReference(match[2], file);
    for (const match of text.matchAll(/\b(?:srcset|data-srcset|data-lazy-srcset)\s*=\s*(['"])(.*?)\1/gi)) {
      if (match[2].trim().startsWith('data:')) continue;
      for (const item of match[2].split(',')) checkReference(item.trim().split(/\s+/)[0], file);
    }
    for (const match of text.matchAll(/<style\b[^>]*>([\s\S]*?)<\/style>/gi)) inspectCss(match[1], file);
    for (const match of text.matchAll(/\bstyle\s*=\s*(['"])(.*?)\1/gi)) inspectCss(decodeEntities(match[2]), file);
  }
  if (/\.css$/i.test(file)) inspectCss(text, file);
}

function inspectCss(text, file) {
    for (const match of text.matchAll(/url\(\s*(['"]?)(.*?)\1\s*\)/gi)) checkReference(match[2], file);
    for (const match of text.matchAll(/@import\s+(?:url\()?\s*(['"])(.*?)\1/gi)) checkReference(match[2], file);
}

function checkReference(raw, source) {
  const value = decodeEntities(raw.trim());
  if (!value || value.startsWith('#') || value.startsWith('data:')) return;
  if (/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(value)) return;

  checks += 1;
  if (value.startsWith('/')) {
    errors.add(`Root-relative resource: ${path.relative(root, source)} -> ${value}`);
    return;
  }

  let target;
  try {
    target = fileURLToPath(new URL(value, pathToFileURL(source)));
  } catch {
    errors.add(`Unreadable resource URL: ${path.relative(root, source)} -> ${value}`);
    return;
  }

  if (!target.startsWith(`${root}${path.sep}`) && target !== root) {
    errors.add(`Resource escapes package: ${path.relative(root, source)} -> ${value}`);
  } else if (!fs.existsSync(target)) {
    errors.add(`Missing resource: ${path.relative(root, source)} -> ${value}`);
  }
}

visit(root);
if (!fs.existsSync(path.join(root, 'index.html'))) errors.add('Missing entry point: index.html');
if (warnings.size) console.warn([...warnings].sort().join('\n'));
if (errors.size) {
  console.error([...errors].sort().join('\n'));
  process.exit(1);
}

console.log(`PASS: ${checks} local references resolved across ${textFiles} HTML/CSS files.${warnings.size ? ` Portability warnings: ${warnings.size}; review before delivery.` : ''}`);
