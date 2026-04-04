import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { test, expect } from '@playwright/test';

const CURRENT_DIR = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = path.resolve(CURRENT_DIR, '..', '..');
const FIXTURES_DIR = path.join(PROJECT_ROOT, 'tests', 'fixtures');
const RUN_CHAT_E2E = process.env.PRIVATRACE_RUN_CHAT_E2E === '1';

const ENGLISH_TEXT = [
  'Name: John Carter',
  'Email: john.carter@example.com',
  'Phone: 4155550199',
  'Address: 221B Baker Street, London',
].join('\n');

const HINDI_TEXT = [
  'नाम: अमित शर्मा',
  'ईमेल: amit.sharma@example.in',
  'फोन: 9876543210',
  'पता: लखनऊ, उत्तर प्रदेश',
].join('\n');

function readFixtureBase64(fileName) {
  return fs.readFileSync(path.join(FIXTURES_DIR, fileName), 'utf-8').trim();
}

function fixtureBuffer(fileName) {
  return Buffer.from(readFixtureBase64(fileName), 'base64');
}

async function ensureBackendAvailable(request) {
  const response = await request.get('http://127.0.0.1:8001/api/s3/queue', { timeout: 15_000 });
  expect(response.ok()).toBeTruthy();
}

async function analyzeDirectText(page, content) {
  await page.getByRole('button', { name: 'Text Protocol' }).click();
  await page.getByPlaceholder('Paste sensitive data...').fill(content);
  await page.getByRole('button', { name: 'Secure Analyze' }).click();
}

async function finalizeRedaction(page) {
  await page.getByRole('button', { name: 'Finalize Redaction' }).click();
  await expect(page.getByRole('button', { name: 'Copy' })).toBeVisible({ timeout: 60_000 });
  await expect(page.getByRole('link', { name: /DOWNLOAD RESULT/i })).toBeVisible();
}

async function downloadRedactedArtifact(page) {
  const downloadPromise = page.waitForEvent('download');
  await page.getByRole('link', { name: /DOWNLOAD RESULT/i }).click();
  const download = await downloadPromise;
  const downloadPath = await download.path();
  expect(downloadPath).toBeTruthy();
  return {
    suggestedFilename: download.suggestedFilename(),
    downloadPath,
    size: fs.statSync(downloadPath).size,
  };
}

test.describe('PrivaTrace live UI flows', () => {
  test.beforeEach(async ({ page, request }) => {
    await ensureBackendAvailable(request);
    await page.goto('/');
    await expect(page.getByText('PrivaTrace | Secure PII Redaction Platform')).toBeVisible();
  });

  test('navigates between vault, chat, and settings screens', async ({ page }) => {
    await page.getByText('Secure Chat').click();
    await expect(page.getByText('Redaction Trace')).toBeVisible();

    await page.getByText('Settings').click();
    await expect(page.getByText('AWS S3 Configuration')).toBeVisible();

    await page.getByText('Local Vault').click();
    await expect(page.getByText('Security Finalization')).toBeVisible();
  });

  test('analyzes and redacts English text through the real backend', async ({ page }) => {
    await analyzeDirectText(page, ENGLISH_TEXT);

    await expect(page.getByText('Identity Inventory')).toBeVisible();
    await expect(page.locator('body')).toContainText('John Carter');
    await expect(page.locator('body')).toContainText('john.carter@example.com');

    await finalizeRedaction(page);

    await expect(page.locator('body')).toContainText('{PERSON}');
    await expect(page.locator('body')).toContainText('{EMAIL');
    await expect(page.locator('body')).toContainText('{PHONE');
  });

  test('analyzes and redacts Hindi text through the real backend', async ({ page }) => {
    await analyzeDirectText(page, HINDI_TEXT);

    await expect(page.getByText('Identity Inventory')).toBeVisible();
    await expect(page.locator('body')).toContainText('अमित शर्मा');
    await expect(page.locator('body')).toContainText('amit.sharma@example.in');

    await finalizeRedaction(page);

    await expect(page.locator('body')).toContainText('{PERSON}');
    await expect(page.locator('body')).toContainText('{EMAIL');
    await expect(page.locator('body')).toContainText('{PHONE');
  });

  test('uploads a text file and redacts it through the real backend', async ({ page }) => {
    const fileInput = page.locator('#fileInput');
    await fileInput.setInputFiles({
      name: 'profile_en.txt',
      mimeType: 'text/plain',
      buffer: Buffer.from(ENGLISH_TEXT, 'utf-8'),
    });

    await expect(page.getByText('Identity Inventory')).toBeVisible();
    await expect(page.locator('body')).toContainText('John Carter');

    await finalizeRedaction(page);
    await expect(page.locator('body')).toContainText('{PERSON}');
  });

  test('uploads an OCR image and exposes a downloadable redacted artifact', async ({ page }) => {
    const fileInput = page.locator('#fileInput');
    await fileInput.setInputFiles({
      name: 'profile_en.png',
      mimeType: 'image/png',
      buffer: fixtureBuffer('profile_en.png.b64'),
    });

    await expect(page.getByText('Identity Inventory')).toBeVisible();
    await expect(page.locator('body')).toContainText('John Carter');
    await expect(page.locator('body')).toContainText('john.carter@example.com');

    await finalizeRedaction(page);

    const artifact = await downloadRedactedArtifact(page);
    expect(artifact.suggestedFilename).toContain('redacted_');
    expect(artifact.suggestedFilename).toMatch(/\.png$/i);
    expect(artifact.size).toBeGreaterThan(1000); // text fallback would be tiny

    // Verify the file is a genuine PNG image (magic bytes: 89 50 4E 47)
    const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47]);
    const buf = fs.readFileSync(artifact.downloadPath);
    expect(buf.slice(0, 4)).toEqual(PNG_MAGIC);
  });

  test('runs the secure chat flow when Ollama-backed chat is enabled', async ({ page }) => {
    test.skip(!RUN_CHAT_E2E, 'Set PRIVATRACE_RUN_CHAT_E2E=1 when Ollama is running and chat should be validated.');

    await page.getByText('Secure Chat').click();
    const prompt = 'Summarize the contacts we analyzed for John Carter at john.carter@example.com.';
    await page.getByPlaceholder('Ask anything about the redacted contents...').fill(prompt);
    await page.getByRole('button', { name: 'Send' }).click();

    await expect(page.getByText('Redaction Trace')).toBeVisible();
    await expect(page.locator('body')).toContainText('Client-Side Input');
    await expect(page.locator('body')).toContainText('Redacted for Server');
    await expect(page.locator('body')).toContainText('Ollama Raw Response');
    await expect(page.locator('body')).toContainText('Re-Identified Result');
  });
});