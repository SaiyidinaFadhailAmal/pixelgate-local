import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootEvidence = path.resolve(__dirname, '..', '..', 'evidence');
const webPublicEvidence = path.resolve(__dirname, '..', 'public', 'evidence');

if (fs.existsSync(rootEvidence)) {
  fs.rmSync(webPublicEvidence, { recursive: true, force: true });
  fs.cpSync(rootEvidence, webPublicEvidence, { recursive: true });
}
